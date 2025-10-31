from typing import Literal

from pydantic import BaseModel

from schemas.user import User


class UserData(BaseModel):
    user: User

    is_super_admin: bool = False

    language_code: Literal['ru', 'en'] = 'ru'