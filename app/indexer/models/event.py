from datetime import datetime, timezone

from sqlalchemy import func, TIMESTAMP, String, BigInteger, Text, Index
from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import Field, SQLModel

from db.schemas.types import SerializableDatetime


class BlockchainEvent(SQLModel, table=True):
    __tablename__ = 'events'

    chain: str = Field(
        sa_type=String(10),
        primary_key=True,
        description='Blockchain network identifier (ton, eth, sol)'
    )
    block_number: int = Field(
        sa_type=BigInteger,
        primary_key=True,
        nullable=False,
        description='Block number or sequence number'
    )
    tx_hash: str = Field(
        sa_type=Text,
        primary_key=True,
        nullable=False,
        description='Transaction hash'
    )
    event_type: str = Field(
        sa_type=Text,
        primary_key=True,
        nullable=False,
        description='Event type identifier'
    )
    payload: dict = Field(
        sa_type=JSONB,
        nullable=False,
        default_factory=dict,
        description='Event payload as JSONB'
    )
    ts: SerializableDatetime = Field(
        sa_type=TIMESTAMP(timezone=True),
        nullable=False,
        description='Block timestamp'
    )

    __table_args__ = (
        Index('idx_events_chain_block', 'chain', 'block_number'),
        Index('idx_events_chain_ts', 'chain', 'ts'),
    )

    @classmethod
    def model_for_create(cls):
        from pydantic import create_model, BaseModel
        from sqlmodel.main import FieldInfo
        from pydantic_core import PydanticUndefined

        fields = {
            name: (
                field.annotation,
                FieldInfo(
                    annotation=field.annotation,
                    default=field.default if field.default is not PydanticUndefined else None,
                    description=field.description
                )
            )
            for name, field in cls.model_fields.items()
            if name != 'id'
        }
        return create_model(f'{cls.__name__}Create', __base__=BaseModel, **fields)
