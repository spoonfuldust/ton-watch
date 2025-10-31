from typing import List
from sqlalchemy import delete
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from db.repositories.base import SQLAlchemyRepository
from indexer.models.event import BlockchainEvent


class EventRepository(SQLAlchemyRepository[BlockchainEvent]):
    _model_cls = BlockchainEvent

    async def batch_insert_events(
        self,
        events: List[BlockchainEvent],
        ignore_conflicts: bool = True
    ) -> int:
        """
        Batch insert events with ON CONFLICT DO NOTHING for idempotency.
        
        :param events: List of BlockchainEvent objects to insert
        :param ignore_conflicts: If True, use ON CONFLICT DO NOTHING
        :return: Number of inserted events
        """
        if not events:
            return 0

        values = [
            {
                'chain': event.chain,
                'block_number': event.block_number,
                'tx_hash': event.tx_hash,
                'event_type': event.event_type,
                'payload': event.payload,
                'ts': event.ts
            }
            for event in events
        ]

        if ignore_conflicts:
            from sqlalchemy.dialects.postgresql import insert as pg_insert
            stmt = pg_insert(BlockchainEvent).values(values)
            stmt = stmt.on_conflict_do_nothing(
                index_elements=['chain', 'block_number', 'tx_hash', 'event_type']
            )
        else:
            stmt = insert(BlockchainEvent).values(values)

        result = await self.session.execute(stmt)
        await self.session.flush()
        
        return len(events)

    async def delete_events_by_block_range(
        self,
        chain: str,
        from_block: int,
        to_block: int
    ) -> int:
        """
        Delete events in the specified block range for a chain.
        Used for reorg handling.
        
        :param chain: Chain identifier
        :param from_block: Starting block number (inclusive)
        :param to_block: Ending block number (inclusive)
        :return: Number of deleted events
        """
        stmt = delete(BlockchainEvent).where(
            BlockchainEvent.chain == chain,
            BlockchainEvent.block_number >= from_block,
            BlockchainEvent.block_number <= to_block
        )
        
        result = await self.session.execute(stmt)
        await self.session.flush()
        
        return result.rowcount if hasattr(result, 'rowcount') else 0

    async def get_events_count_by_chain(self, chain: str) -> int:
        """
        Get total count of events for a specific chain.
        
        :param chain: Chain identifier
        :return: Count of events
        """
        from sqlalchemy import select, func
        
        stmt = select(func.count(BlockchainEvent.chain)).where(
            BlockchainEvent.chain == chain
        )
        
        result = await self.session.execute(stmt)
        return result.scalar() or 0
