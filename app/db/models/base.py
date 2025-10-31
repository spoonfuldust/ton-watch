from datetime import datetime, timezone
from typing import Type

from pydantic import create_model, BaseModel
from pydantic_core import PydanticUndefined

from sqlalchemy import func, TIMESTAMP, BigInteger

from sqlmodel import SQLModel, Field
from sqlmodel.main import FieldInfo

from db.schemas.types import SerializableDatetime


class DefaultModel(SQLModel):
    __abstract__ = True

    id: int | None = Field(sa_type=BigInteger, default=None, primary_key=True)

    @classmethod
    def custom_model(cls, exclude: list = None) -> Type[BaseModel]:
        if exclude is None:
            exclude = list()
        fields = {name: (field.annotation,
                         FieldInfo(
                             annotation=field.annotation,
                             default=field.default if field.default is not PydanticUndefined else None,
                             description=field.description)
                         ) for name, field in cls.model_fields.items() if name not in exclude}
        return create_model(cls.__name__, __base__=BaseModel, **fields)

    @classmethod
    def model_for_create(cls, exclude: list = None) -> Type[BaseModel]:
        if exclude is None:
            exclude = ['id']
        return cls.custom_model(exclude)

    @classmethod
    def model_for_update(cls, exclude: list = None) -> Type[BaseModel]:
        if exclude is None:
            exclude = list()
        return cls.custom_model(exclude)


class TimeBasedModel(DefaultModel):
    __abstract__ = True

    created_at: SerializableDatetime = Field(
        sa_type=TIMESTAMP(timezone=True),  # noqa
        nullable=False,
        sa_column_kwargs={
            'server_default': func.now()
        }
    )

    updated_at: SerializableDatetime = Field(
        sa_type=TIMESTAMP(timezone=True),  # noqa
        nullable=False,
        sa_column_kwargs={
            'server_default': func.now(),
            'onupdate': func.current_timestamp()
        }
    )

    @classmethod
    def model_for_create(cls, exclude: list = None) -> Type[BaseModel]:
        if exclude is None:
            exclude = ['id', 'created_at', 'updated_at']
        return super().model_for_create(exclude)

    @classmethod
    def model_for_update(cls, exclude: list = None) -> Type[BaseModel]:
        if exclude is None:
            exclude = ['created_at', 'updated_at']
        return super().model_for_update(exclude)


class TimeValidationModel(TimeBasedModel):
    __abstract__ = True

    valid_from: SerializableDatetime | None = Field(
        sa_type=TIMESTAMP(timezone=True),  # noqa
        nullable=False,
        sa_column_kwargs={
            'server_default': func.now()
        }
    )

    valid_to: SerializableDatetime | None = Field(
        sa_type=TIMESTAMP(timezone=True),  # noqa
        nullable=False,
        sa_column_kwargs={
            'server_default': func.now()
        }
    )

    def is_valid(self, time: datetime = datetime.now(tz=timezone.utc)) -> bool:
        if not self.valid_from or not self.valid_to:
            return False
        return self.valid_from <= time <= self.valid_to


class NullableTimeValidationModel(TimeValidationModel):
    __abstract__ = True

    valid_from: SerializableDatetime | None = Field(
        sa_type=TIMESTAMP(timezone=True),  # noqa
        nullable=True,
        sa_column_kwargs={}
    )

    valid_to: SerializableDatetime | None = Field(
        sa_type=TIMESTAMP(timezone=True),  # noqa
        nullable=True,
        sa_column_kwargs={}
    )