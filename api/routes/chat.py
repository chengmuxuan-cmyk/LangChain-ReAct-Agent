"""
聊天路由模块

📌 功能说明：
提供与 RAG 聊天相关的所有 API 端点，包括：
1. 普通聊天（非流式）- POST /chat/chat
2. 流式聊天 - POST /chat/chat/stream
3. 会话管理 - GET /chat/sessions, DELETE /chat/sessions/{session_id}

🔄 数据流转过程：
用户请求 → FastAPI 路由 → RAGChainBuilder → 向量检索 → LLM 生成 → 返回结果
"""
from typing import AsyncGenerator
import time
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from api.schemas import ChatRequest, ChatResponse, SessionClearResponse, SessionInfo, StreamChunk
from rag.message_history import FileChatMessageHistory, delete_session, list_sessions
from rag.rag_chain import RAGChainBuilder

# 创建路由器实例
# 📌 prefix="/chat": 所有路由都以 /chat 为前缀
# 📌 tags=["chat"]: 在 API 文档中归类为 "chat" 组
router = APIRouter(prefix="/chat", tags=["chat"], responses={404: {"description": "Not found"}})

# 全局 RAG 服务实例（单例模式）
_rag_service = None


def get_rag_service(score_threshold: float = 0.5) -> RAGChainBuilder:
    """
    获取或创建 RAG 服务实例（单例模式）
    
    📌 为什么使用单例？
    - 避免每次请求都重新加载模型和向量数据库（耗时操作）
    - 节省内存资源
    
    Args:
        score_threshold: 相似度分数阈值 (0-1)，低于此值的文档会被过滤
        
    Returns:
        RAGChainBuilder: RAG 链构建器实例
    """
    global _rag_service
    
    # 如果服务未初始化或向量服务为空，则创建新实例
    if _rag_service is None or _rag_service.vector_service is None:
        _rag_service = RAGChainBuilder(score_threshold=score_threshold)
    
    return _rag_service


async def generate_stream_response(
    message: str,
    session_id: str,
    score_threshold: float,
) -> AsyncGenerator[str, None]:
    """
    生成流式响应的异步生成器
    
    📌 SSE (Server-Sent Events) 格式：
    data: {JSON数据}\n\n
    
    🔄 流式输出流程：
    1. 发送元数据（引用文档、来源快照）
    2. 逐字发送回答内容
    3. 发送完成信号（包含延迟信息）
    
    Args:
        message: 用户消息
        session_id: 会话 ID
        score_threshold: 检索阈值
        
    Yields:
        str: SSE 格式的 JSON 字符串
    """
    try:
        # 获取 RAG 服务实例
        rag_service = get_rag_service(score_threshold)
        started = time.time()  # 记录开始时间
        
        # 第一步：执行向量检索，获取上下文
        context_data = rag_service.stream_context(message)

        # 第二步：发送元数据包（包含引用文档信息）
        meta_chunk = StreamChunk(
            type="meta",
            content="",
            session_id=session_id,
            metadata={
                "references": context_data["references"],      # 引用文档列表
                "source_snapshot": context_data["source_snapshot"],  # 检索快照
            },
        )
        yield f"data: {meta_chunk.model_dump_json()}\n\n"

        # 第三步：流式生成回答内容
        previous_chunk = ""
        async for token in rag_service.stream_with_sources(message, session_id, context_data=context_data):
            # 处理累积文本 vs 增量文本的差异
            # 某些模型会返回累积文本，需要计算差值作为增量
            if previous_chunk and token.startswith(previous_chunk):
                delta = token[len(previous_chunk):]
            else:
                delta = token
            previous_chunk = token
            
            # 跳过空增量
            if not delta:
                continue
                
            # 发送文本块
            token_chunk = StreamChunk(type="token", content=delta, session_id=session_id)
            yield f"data: {token_chunk.model_dump_json()}\n\n"

        # 第四步：发送完成信号
        done_chunk = StreamChunk(
            type="done",
            content="",
            session_id=session_id,
            metadata={"latency_ms": int((time.time() - started) * 1000)},
        )
        yield f"data: {done_chunk.model_dump_json()}\n\n"
        
    except Exception as exc:
        # 发生错误时发送错误包
        error_chunk = StreamChunk(type="error", content=str(exc), session_id=session_id)
        yield f"data: {error_chunk.model_dump_json()}\n\n"


@router.post("/chat", response_model=ChatResponse, summary="非流式聊天")
async def chat(request: ChatRequest):
    """
    非流式聊天接口
    
    📌 适用场景：
    - 需要等待完整回答后再显示
    - 简单的问答场景
    
    🔄 处理流程：
    1. 接收用户请求
    2. 向量检索相关文档
    3. 结合历史对话生成回答
    4. 一次性返回完整结果
    
    Args:
        request: 聊天请求对象（包含 message, session_id, score_threshold）
        
    Returns:
        ChatResponse: 包含回答、引用文档、延迟等信息的响应对象
        
    Raises:
        HTTPException: 处理失败时抛出 500 错误
    """
    try:
        # 获取 RAG 服务实例
        rag_service = get_rag_service(request.score_threshold)
        
        # 执行查询（包含向量检索 + LLM 生成）
        result = rag_service.query_with_sources(request.message, request.session_id)
        
        # 构造响应对象
        return ChatResponse(
            success=True,
            message=result["answer"],              # LLM 生成的回答
            session_id=request.session_id,         # 会话 ID
            references=result["references"],       # 引用文档列表
            source_snapshot=result["source_snapshot"],  # 检索快照
            latency_ms=result["latency_ms"],       # 处理耗时（毫秒）
            metadata={
                "model": "RAG",
                "threshold": request.score_threshold,
                "retrieved_count": len(result["references"]),  # 检索到的文档数量
            },
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"聊天处理失败: {exc}") from exc


@router.post("/chat/stream", summary="流式聊天 (SSE)")
async def chat_stream(request: ChatRequest):
    """
    流式聊天接口（Server-Sent Events）
    
    📌 适用场景：
    - 需要实时显示生成进度（类似打字机效果）
    - 提升用户体验，减少等待焦虑
    
    🔄 数据流：
    meta 包 → token 包 × N → done 包
    
    Args:
        request: 聊天请求对象
        
    Returns:
        StreamingResponse: SSE 流式响应
    """
    return StreamingResponse(
        generate_stream_response(request.message, request.session_id, request.score_threshold),
        media_type="text/event-stream",  # SSE 媒体类型
        headers={
            "Cache-Control": "no-cache",     # 禁用缓存
            "Connection": "keep-alive",      # 保持连接
            "X-Accel-Buffering": "no",       # 禁用 Nginx 缓冲
        },
    )


@router.get("/sessions", response_model=list[SessionInfo], summary="列出所有会话")
async def sessions():
    """
    获取所有会话列表
    
    Returns:
        list[SessionInfo]: 会话信息列表（按更新时间倒序）
    """
    return [SessionInfo(**item) for item in list_sessions()]


@router.delete("/sessions/{session_id}", response_model=SessionClearResponse, summary="删除会话")
async def delete_session_route(session_id: str):
    """
    删除指定会话（包括历史记录文件）
    
    Args:
        session_id: 要删除的会话 ID
        
    Returns:
        SessionClearResponse: 删除结果
        
    Raises:
        HTTPException: 会话不存在时抛出 404 错误
    """
    removed = delete_session(session_id)
    if not removed:
        raise HTTPException(status_code=404, detail=f"会话不存在: {session_id}")
    return SessionClearResponse(success=True, message=f"会话 {session_id} 已删除", session_id=session_id)


@router.delete("/session/{session_id}", response_model=SessionClearResponse, summary="清空会话历史")
async def clear_session(session_id: str):
    """
    清空指定会话的历史记录（保留会话文件）
    
    📌 与 delete_session_route 的区别：
    - clear_session: 清空消息，但保留会话文件
    - delete_session_route: 完全删除会话文件
    
    Args:
        session_id: 要清空的会话 ID
        
    Returns:
        SessionClearResponse: 清空结果
        
    Raises:
        HTTPException: 清空失败时抛出 500 错误
    """
    try:
        history = FileChatMessageHistory(session_id)
        history.clear()
        return SessionClearResponse(success=True, message=f"会话 {session_id} 的历史记录已清空", session_id=session_id)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"清空会话失败: {exc}") from exc
