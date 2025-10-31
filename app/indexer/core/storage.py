from datetime import datetime, timedelta, timezone
from typing import Optional
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from indexer.repositories.event import EventRepository
from indexer.repositories.watermark import WatermarkRepository
from indexer.models.event import BlockchainEvent
from indexer.models.watermark import Watermark


class StorageLayer:
    """Storage layer for events and watermark management with partition support"""
    
    def __init__(self, session: AsyncSession, batch_size: int = 100):
        self.session = session
        self.batch_size = batch_size
        self.event_repo = EventRepository(session)
        self.watermark_repo = WatermarkRepository(session)
    
    async def batch_insert_events(
        self,
        events: list[BlockchainEvent],
        ignore_conflicts: bool = True
    ) -> int:
        """
        Batch insert events with idempotency.
        
        :param events: List of BlockchainEvent objects
        :param ignore_conflicts: If True, use ON CONFLICT DO NOTHING
        :return: Number of events processed
        """
        if not events:
            return 0
        
        inserted = 0
        
        for i in range(0, len(events), self.batch_size):
            batch = events[i:i + self.batch_size]
            
            await self._ensure_partition_exists(batch)
            
            inserted += await self.event_repo.batch_insert_events(
                batch,
                ignore_conflicts=ignore_conflicts
            )
        
        return inserted
    
    async def _ensure_partition_exists(self, events: list[BlockchainEvent]) -> None:
        """
        Ensure partition exists for events' timestamps.
        Creates monthly partitions automatically.
        
        :param events: List of events to check partitions for
        """
        if not events:
            return
        
        timestamps = [event.ts for event in events if event.ts]
        if not timestamps:
            return
        
        min_ts = min(timestamps)
        max_ts = max(timestamps)
        
        current_month = min_ts.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        
        while current_month <= max_ts:
            next_month = (current_month.replace(day=28) + timedelta(days=4)).replace(day=1)
            partition_name = f"events_{current_month.strftime('%Y_%m')}"
            
            await self._create_partition_if_not_exists(partition_name, current_month, next_month)
            
            current_month = next_month
    
    async def _create_partition_if_not_exists(
        self,
        partition_name: str,
        start_date: datetime,
        end_date: datetime
    ) -> None:
        """
        Create a partition for events table if it doesn't exist.
        
        :param partition_name: Name of the partition
        :param start_date: Start date for partition range
        :param end_date: End date for partition range
        """
        check_query = text("""
            SELECT EXISTS (
                SELECT FROM pg_tables 
                WHERE schemaname = 'public' 
                AND tablename = :partition_name
            )
        """)
        
        result = await self.session.execute(check_query, {"partition_name": partition_name})
        exists = result.scalar()
        
        if not exists:
            create_query = text(f"""
                CREATE TABLE IF NOT EXISTS {partition_name} 
                PARTITION OF events
                FOR VALUES FROM (:start_date) TO (:end_date)
            """)
            
            await self.session.execute(
                create_query,
                {
                    "start_date": start_date,
                    "end_date": end_date
                }
            )
            await self.session.flush()
    
    async def delete_events_by_block_range(
        self,
        chain: str,
        from_block: int,
        to_block: int
    ) -> int:
        """
        Delete events in block range (for reorg handling).
        
        :param chain: Chain identifier
        :param from_block: Starting block number (inclusive)
        :param to_block: Ending block number (inclusive)
        :return: Number of deleted events
        """
        return await self.event_repo.delete_events_by_block_range(
            chain=chain,
            from_block=from_block,
            to_block=to_block
        )
    
    async def get_watermark(self, chain: str) -> Watermark:
        """
        Get or create watermark for chain.
        
        :param chain: Chain identifier
        :return: Watermark object
        """
        return await self.watermark_repo.get_or_create(chain)
    
    async def update_watermark(
        self,
        chain: str,
        last_processed: Optional[int] = None,
        last_finalized: Optional[int] = None
    ) -> Watermark:
        """
        Update watermark for chain.
        
        :param chain: Chain identifier
        :param last_processed: New last_processed value
        :param last_finalized: New last_finalized value
        :return: Updated Watermark
        """
        return await self.watermark_repo.upsert_watermark(
            chain=chain,
            last_processed=last_processed,
            last_finalized=last_finalized
        )
