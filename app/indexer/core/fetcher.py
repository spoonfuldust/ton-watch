import asyncio
from typing import Optional, Deque
from collections import deque

from indexer.chains.base import ChainInterface, Block


class BlockFetcher:
    """Asynchronous block fetcher with finality lag support"""
    
    def __init__(
        self,
        chain_client: ChainInterface,
        finality_lag: int = 2
    ):
        self.chain_client = chain_client
        self.finality_lag = finality_lag
        self._block_queue: asyncio.Queue = asyncio.Queue()
        self._latest_blocks: Deque[int] = deque(maxlen=finality_lag + 1)
        self._running = False
    
    async def start(self) -> None:
        """Start the fetcher"""
        if not await self.chain_client.is_connected():
            await self.chain_client.connect()
        self._running = True
    
    async def stop(self) -> None:
        """Stop the fetcher"""
        self._running = False
        await self.chain_client.disconnect()
    
    async def get_next_block(self, from_block: Optional[int] = None) -> Optional[Block]:
        """
        Get the next block to process with finality lag applied.
        
        :param from_block: Starting block number (if None, uses watermark)
        :return: Block object or None if no blocks available
        """
        if from_block is not None:
            current_block = from_block
        else:
            latest = await self.chain_client.get_latest_block_number()
            finalized = max(0, latest - self.finality_lag)
            current_block = finalized
        
        block = await self.chain_client.get_block(current_block)
        self._latest_blocks.append(current_block)
        
        return block
    
    async def fetch_block(self, block_number: int) -> Optional[Block]:
        """
        Fetch a specific block by number.
        
        :param block_number: Block number to fetch
        :return: Block object or None if not found
        """
        try:
            return await self.chain_client.get_block(block_number)
        except Exception:
            return None
    
    async def fetch_blocks_range(
        self,
        start_block: int,
        end_block: int
    ) -> list[Block]:
        """
        Fetch a range of blocks.
        
        :param start_block: Starting block number
        :param end_block: Ending block number (inclusive)
        :return: List of Block objects
        """
        blocks = []
        
        for block_num in range(start_block, end_block + 1):
            block = await self.fetch_block(block_num)
            if block:
                blocks.append(block)
            await asyncio.sleep(0.01)
        
        return blocks
    
    def get_finalized_block_number(self, latest_block: int) -> int:
        """
        Calculate finalized block number based on finality lag.
        
        :param latest_block: Latest block number
        :return: Finalized block number
        """
        return max(0, latest_block - self.finality_lag)
