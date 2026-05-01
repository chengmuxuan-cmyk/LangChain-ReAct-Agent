"""Chat routes backed by the current ReactAgent implementation."""
from typing import AsyncGenerator

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from api.schemas import ChatRequest, ChatResponse, SessionClearResponse, SessionInfo, SessionMessagesResponse, StreamChunk
from api.services.chat_service import chat_service
from api.services.session_store import append_exchange, clear_session, delete_session, list_sessions, load_messages


router = APIRouter(prefix="/chat", tags=["chat"], responses={404: {"description": "Not found"}})


async def generate_stream_response(request: ChatRequest) -> AsyncGenerator[str, None]:
    answer_parts: list[str] = []
    try:
        context_metadata = chat_service.build_context_metadata(request.message)
        meta_chunk = StreamChunk(
            type="meta",
            content="",
            session_id=request.session_id,
            metadata=context_metadata,
        )
        yield f"data: {meta_chunk.model_dump_json()}\n\n"

        previous_chunk = ""
        for token in chat_service.stream_answer(request.message, request.session_id):
            if previous_chunk and token.startswith(previous_chunk):
                delta = token[len(previous_chunk):]
            else:
                delta = token
            previous_chunk = token
            if not delta:
                continue

            answer_parts.append(delta)
            token_chunk = StreamChunk(type="token", content=delta, session_id=request.session_id)
            yield f"data: {token_chunk.model_dump_json()}\n\n"

        append_exchange(request.session_id, request.message, "".join(answer_parts).strip(), context_metadata["references"])
        done_chunk = StreamChunk(type="done", content="", session_id=request.session_id)
        yield f"data: {done_chunk.model_dump_json()}\n\n"
    except Exception as exc:
        error_chunk = StreamChunk(type="error", content=str(exc), session_id=request.session_id)
        yield f"data: {error_chunk.model_dump_json()}\n\n"


@router.post("/chat", response_model=ChatResponse, summary="非流式聊天")
async def chat(request: ChatRequest):
    try:
        result = chat_service.query(request.message, request.session_id)
        return ChatResponse(
            success=True,
            message=result["answer"],
            session_id=request.session_id,
            references=result["references"],
            source_snapshot=result["source_snapshot"],
            latency_ms=result["latency_ms"],
            metadata={
                "model": "ReactAgent",
                "threshold": request.score_threshold,
                "retrieved_count": len(result["references"]),
            },
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"聊天处理失败: {exc}") from exc


@router.post("/chat/stream", summary="流式聊天 (SSE)")
async def chat_stream(request: ChatRequest):
    return StreamingResponse(
        generate_stream_response(request),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/sessions", response_model=list[SessionInfo], summary="会话列表")
async def sessions():
    return [SessionInfo(**item) for item in list_sessions()]


@router.get("/sessions/{session_id}/messages", response_model=SessionMessagesResponse, summary="会话历史")
async def session_messages(session_id: str):
    messages = chat_service.hydrate_history_references(load_messages(session_id))
    return SessionMessagesResponse(session_id=session_id, messages=messages)


@router.delete("/sessions/{session_id}", response_model=SessionClearResponse, summary="删除会话")
async def delete_session_route(session_id: str):
    removed = delete_session(session_id)
    if not removed:
        raise HTTPException(status_code=404, detail=f"会话不存在: {session_id}")
    return SessionClearResponse(success=True, message=f"会话 {session_id} 已删除", session_id=session_id)


@router.delete("/session/{session_id}", response_model=SessionClearResponse, summary="清空会话")
async def clear_session_route(session_id: str):
    try:
        clear_session(session_id)
        return SessionClearResponse(success=True, message=f"会话 {session_id} 已清空", session_id=session_id)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"清空会话失败: {exc}") from exc
