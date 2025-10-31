from typing import Optional
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from db.repositories.base import SQLAlchemyRepository
from indexer.models.watermark import Watermark


class WatermarkRepository(SQLAlchemyRepository[Watermark]):
    _model_cls = Watermark

    async def get_or_create(
        self,
        chain: str,
        default_last_processed: int = 0,
        default_last_finalized: int = 0
    ) -> Watermark:
        """
        Get existing watermark or create a new one if it doesn't exist.
        
        :param chain: Chain identifier
        :param default_last_processed: Default value for last_processed if creating
        :param default_last_finalized: Default value for last_finalized if creating
        :return: Watermark object
        """
        watermark = await self.find_one_first(chain=chain)
        
        if watermark is None:
            watermark = await self.add_one(
                chain=chain,
                last_processed=default_last_processed,
                last_finalized=default_last_finalized
            )
        
        return watermark

    async def upsert_watermark(
        self,
        chain: str,
        last_processed: Optional[int] = None,
        last_finalized: Optional[int] = None
    ) -> Watermark:
        """
        Update or insert watermark for a chain.
        Only updates provided fields.
        
        :param chain: Chain identifier
        :param last_processed: New last_processed value (optional)
        :param last_finalized: New last_finalized value (optional)
        :return: Updated or created Watermark
        """
        from datetime import datetime, timezone
        
        watermark = await self.find_one_first(chain=chain)
        
        if watermark is None:
            watermark = await self.add_one(
                chain=chain,
                last_processed=last_processed or 0,
                last_finalized=last_finalized or 0
            )
        else:
            update_data = {}
            if last_processed is not None:
                update_data['last_processed'] = last_processed
            if last_finalized is not None:
                update_data['last_finalized'] = last_finalized
            
            if update_data:
                from sqlalchemy import update
                stmt = update(Watermark).where(
                    Watermark.chain == chain
                ).values(**update_data).returning(Watermark)
                result = await self.session.execute(stmt)
                watermark = result.scalar_one()
        
        return watermark
