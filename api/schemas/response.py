"""
API response models.
"""
from datetime import datetime
from pydantic import BaseModel, Field


class ReferenceItem(BaseModel):
    rank: int
    source: str
    chunk_preview: str
    metadata: dict = Field(default_factory=dict)


class ChatResponse(BaseModel):
    success: bool = True
    message: str
    session_id: str
    references: list[ReferenceItem] = Field(default_factory=list)
    source_snapshot: dict = Field(default_factory=dict)
    latency_ms: int = 0
    timestamp: datetime = Field(default_factory=datetime.now)
    metadata: dict = Field(default_factory=dict)


class StreamChunk(BaseModel):
    type: str = Field(..., description="token | meta | error | done")
    content: str = ""
    session_id: str
    metadata: dict = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=datetime.now)


class DocumentUploadResponse(BaseModel):
    success: bool = True
    message: str
    filename: str
    timestamp: datetime = Field(default_factory=datetime.now)


class SessionInfo(BaseModel):
    session_id: str
    title: str | None = None
    message_count: int
    updated_at: str


class ChatHistoryMessage(BaseModel):
    role: str
    content: str
    references: list[ReferenceItem] = Field(default_factory=list)


class SessionMessagesResponse(BaseModel):
    success: bool = True
    session_id: str
    messages: list[ChatHistoryMessage] = Field(default_factory=list)


class SessionClearResponse(BaseModel):
    success: bool = True
    message: str
    session_id: str
    timestamp: datetime = Field(default_factory=datetime.now)


class DocumentInfo(BaseModel):
    filename: str
    chunk_count: int
    preview: str
    updated_at: str


class DocumentListResponse(BaseModel):
    success: bool = True
    documents: list[DocumentInfo] = Field(default_factory=list)


class AppSettingsResponse(BaseModel):
    success: bool = True
    settings: dict = Field(default_factory=dict)


class HealthResponse(BaseModel):
    status: str = "healthy"
    version: str = "1.0.0"
    timestamp: datetime = Field(default_factory=datetime.now)


class ErrorResponse(BaseModel):
    success: bool = False
    error_code: str
    error_message: str
    timestamp: datetime = Field(default_factory=datetime.now)
