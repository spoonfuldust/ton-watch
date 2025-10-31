from datetime import datetime, timezone

from sqlalchemy import func, TIMESTAMP, String, BigInteger
from sqlmodel import Field, SQLModel

from db.schemas.types import SerializableDatetime


class Watermark(SQLModel, table=True):
    __tablename__ = 'watermark'

    chain: str = Field(
        sa_type=String(10),
        primary_key=True,
        description='Blockchain network identifier (ton, eth, sol)'
    )
    last_processed: int = Field(
        sa_type=BigInteger,
        nullable=False,
        description='Last processed block number/seqno'
    )
    last_finalized: int = Field(
        sa_type=BigInteger,
        nullable=False,
        description='Last finalized block number/seqno (with finality lag)'
    )
    updated_at: SerializableDatetime = Field(
        sa_type=TIMESTAMP(timezone=True),
        nullable=False,
        default_factory=lambda: datetime.now(tz=timezone.utc),
        sa_column_kwargs={
            'server_default': func.now(),
            'onupdate': func.current_timestamp()
        },
        description='Timestamp of last update'
    )
