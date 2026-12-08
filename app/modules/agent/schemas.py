from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=10000)
    conversation_id: UUID | None = None

    @field_validator("conversation_id", mode="before")
    @classmethod
    def blank_conversation_id_is_none(cls, value):
        # Swagger UI and some clients send "" for an unset optional field.
        return None if value == "" else value


class ChatResponse(BaseModel):
    conversation_id: UUID
    response: str


class ConversationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    created_at: datetime
    updated_at: datetime


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    role: str
    content: str
    created_at: datetime
