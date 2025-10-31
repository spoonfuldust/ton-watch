import asyncio
import logging
from typing import Optional
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from indexer.chains.base import Block, ChainInterface
from indexer.core.fetcher import BlockFetcher
from indexer.core.parser import EventParser
from indexer.core.storage import StorageLayer
from indexer.core.reorg_handler import ReorgHandler
from indexer.metrics.collector import MetricsCollector


logger = logging.getLogger(__name__)


class IndexerEngine:
    """Main indexing engine that orchestrates all components"""
    
    def __init__(
        self,
        session: AsyncSession,
        chain_client: ChainInterface,
        chain: str,
        finality_lag: int = 2,
        batch_size: int = 100,
        max_parallel_blocks: int = 10
    ):
        self.session = session
        self.chain_client = chain_client
        self.chain = chain
        self.finality_lag = finality_lag
        self.batch_size = batch_size
        self.max_parallel_blocks = max_parallel_blocks
        
        self.fetcher = BlockFetcher(chain_client, finality_lag)
        self.parser = EventParser(chain_client)
        self.storage = StorageLayer(session, batch_size)
        self.reorg_handler = ReorgHandler(self.storage, chain_client)
        self.metrics = MetricsCollector()
        
        self._running = False
        self._stop_event = asyncio.Event()
    
    async def start(self) -> None:
        """Start the indexing engine"""
        await self.chain_client.connect()
        await self.fetcher.start()
        self._running = True
        self._stop_event.clear()
        logger.info(f"Indexer engine started for chain: {self.chain}")
    
    async def stop(self) -> None:
        """Stop the indexing engine gracefully"""
        self._running = False
        self._stop_event.set()
        await self.fetcher.stop()
        await self.chain_client.disconnect()
        logger.info(f"Indexer engine stopped for chain: {self.chain}")
    
    async def index_from_block(
        self,
        start_block: Optional[int] = None,
        end_block: Optional[int] = None,
        dry_run: bool = False
    ) -> None:
        """
        Start indexing from a specific block.
        
        :param start_block: Starting block number (None = from watermark)
        :param end_block: Ending block number (None = continuous)
        :param dry_run: If True, don't write to database
        """
        await self.start()
        
        try:
            if start_block is None:
                watermark = await self.storage.get_watermark(self.chain)
                start_block = watermark.last_finalized + 1
                logger.info(f"Starting from watermark: {start_block}")
            
            current_block = start_block
            
            while self._running and (end_block is None or current_block <= end_block):
                if self._stop_event.is_set():
                    break
                
                try:
                    await self._process_block(current_block, dry_run)
                    current_block += 1
                    
                    if end_block is None:
                        latest = await self.chain_client.get_latest_block_number()
                        finalized = self.fetcher.get_finalized_block_number(latest)
                        
                        if current_block > finalized:
                            await asyncio.sleep(1)
                except Exception as e:
                    logger.error(f"Error processing block {current_block}: {e}")
                    await asyncio.sleep(1)
                    
        finally:
            await self.stop()
    
    async def _process_block(self, block_number: int, dry_run: bool = False) -> None:
        """
        Process a single block.
        
        :param block_number: Block number to process
        :param dry_run: If True, don't write to database
        """
        start_time = datetime.now()
        
        block = await self.fetcher.fetch_block(block_number)
        if not block:
            logger.warning(f"Block {block_number} not found")
            return
        
        reorg_detected, blocks_to_reindex = await self.reorg_handler.check_and_handle_reorg(
            block,
            self.chain
        )
        
        if reorg_detected:
            logger.warning(f"Reorg detected at block {block_number}, reindexing {len(blocks_to_reindex)} blocks")
            self.metrics.increment_reorg_count(self.chain)
            
            for reindex_block in blocks_to_reindex:
                await self._index_block(reindex_block, dry_run)
        
        await self._index_block(block, dry_run)
        
        processing_time = (datetime.now() - start_time).total_seconds() * 1000
        self.metrics.record_block_processing_time(processing_time)
        self.metrics.record_event_count(len(await self.parser.parse_block_to_events(block, self.chain)))
        
        logger.debug(f"Processed block {block_number} in {processing_time:.2f}ms")
    
    async def _index_block(self, block: Block, dry_run: bool = False) -> None:
        """
        Index a single block (parse and store).
        
        :param block: Block to index
        :param dry_run: If True, don't write to database
        """
        db_start_time = datetime.now()
        
        events = await self.parser.parse_and_normalize(block, self.chain)
        
        if not dry_run and events:
            await self.storage.batch_insert_events(events, ignore_conflicts=True)
            
            await self.storage.update_watermark(
                chain=self.chain,
                last_processed=block.block_number,
                last_finalized=self.fetcher.get_finalized_block_number(block.block_number)
            )
            
            await self.session.commit()
        
        db_time = (datetime.now() - db_start_time).total_seconds() * 1000
        self.metrics.record_db_latency(db_time)
        
        self.reorg_handler.add_block_to_history(block)
    
    def get_metrics(self) -> dict:
        """Get current metrics"""
        return self.metrics.get_metrics(self.chain)
