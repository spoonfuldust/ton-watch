from datetime import datetime as dt, timezone
from decimal import Decimal
from typing import Annotated, Type, Any

from pydantic import BeforeValidator, PlainSerializer, condecimal
from sqlmodel import Field

from db.schemas.base import BaseDocEnum

SerializableDatetime = Annotated[
    dt,
    BeforeValidator(lambda x: dt.fromisoformat(x).astimezone(tz=timezone.utc)),
    PlainSerializer(lambda x: x.isoformat() if type(x) is dt else None),
]


def validate_decimal(value: Any) -> Decimal:
    if isinstance(value, (float, int, str)):
        return Decimal(value)
    elif isinstance(value, Decimal):
        return value
    raise ValueError(f"Value must be a valid decimal, got {value}")


CustomDec = Annotated[
    Decimal,
    BeforeValidator(validate_decimal),
    PlainSerializer(lambda x: str(x)),
    condecimal(decimal_places=2),
    Field(default=Decimal("0.00"))
]

DecStep = Annotated[
    Decimal,
    BeforeValidator(validate_decimal),
    PlainSerializer(lambda x: str(x)),
    condecimal(decimal_places=2),
    Field(default=Decimal("0.00"))
]

DecCoordinates = Annotated[
    Decimal,
    BeforeValidator(validate_decimal),
    PlainSerializer(lambda x: str(x)),
    condecimal(decimal_places=7),
    Field(default=Decimal("0.0000000"))
]


class EnumField:
    def __init__(self, enum: Type[BaseDocEnum], *args, **kwargs):
        """ Helper class to create a Field with Enum description. """
        self.enum = enum
        self.args = args
        self.kwargs = kwargs

    def __call__(self) -> Any:
        description = self.kwargs.get('description', self.enum.description())
        return Field(*self.args, description=description, **self.kwargs)