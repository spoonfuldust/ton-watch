from pydantic import BaseModel


class User(BaseModel):
    id: int
    # Add other user fields as needed