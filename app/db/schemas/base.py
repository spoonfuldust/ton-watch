from enum import IntEnum


class BaseDocEnum(IntEnum):
    def __str__(self):
        return f"{self.name} - {self.value}"

    @classmethod
    def description(cls) -> str:
        return "\n".join([f"- **{member.name}**: {member.value}" for member in cls])