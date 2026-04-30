"""
API request models.
"""
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(..., description="用户消息内容", min_length=1, max_length=5000)
    session_id: str = Field(default="default", description="会话ID", max_length=100)
    score_threshold: float = Field(default=0.5, description="检索阈值(0-1)", ge=0.0, le=1.0)


class DocumentUploadRequest(BaseModel):
    content: str = Field(..., description="文档内容", min_length=1)
    filename: str = Field(..., description="文档文件名", max_length=200)


class AppSettingsUpdateRequest(BaseModel):
    api_base_url: str | None = Field(default=None, max_length=500)
    default_score_threshold: float | None = Field(default=None, ge=0.0, le=1.0)
    show_references: bool | None = None
    show_debug: bool | None = None
