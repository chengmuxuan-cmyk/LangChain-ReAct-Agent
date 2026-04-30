"""
文档管理路由模块

📌 功能说明：
提供知识库文档的上传、查询、删除和重建功能

🔄 文档处理流程：
用户上传文档 → DocumentProcessor 处理 → 文本分块 → 向量化 → 存入 ChromaDB

📁 支持的文件格式：.txt, .md
"""
import os
from fastapi import APIRouter, File, HTTPException, UploadFile
from api.schemas import DocumentListResponse, DocumentUploadRequest, DocumentUploadResponse
from rag.database_manager import reset_vector_database
from rag.document_processor import DocumentProcessor

# 创建路由器实例
router = APIRouter(prefix="/documents", tags=["documents"], responses={404: {"description": "Not found"}})


def _decode_content(raw: bytes) -> str:
    """
    解码文件内容为字符串（支持多种编码）
    
    📌 尝试顺序：UTF-8 → GBK → Latin-1
    - UTF-8: 国际标准，优先尝试
    - GBK: 中文 Windows 常用编码
    - Latin-1: 兜底方案，几乎不会失败
    
    Args:
        raw: 原始字节数据
        
    Returns:
        str: 解码后的字符串
    """
    for encoding in ("utf-8", "gbk", "latin-1"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    # 如果所有编码都失败，使用 UTF-8 忽略错误
    return raw.decode("utf-8", errors="ignore")


@router.post("/upload", response_model=DocumentUploadResponse, summary="上传原始内容")
async def upload_document(request: DocumentUploadRequest):
    """
    上传文档内容（通过 JSON 请求体）
    
    📌 适用场景：
    - 前端直接发送文本内容
    - 小文档快速上传
    
    🔄 处理流程：
    1. 接收文档内容和文件名
    2. 计算 MD5 检查是否已存在（去重）
    3. 文本分块
    4. 向量化并存入数据库
    
    Args:
        request: 文档上传请求（包含 content 和 filename）
        
    Returns:
        DocumentUploadResponse: 上传结果
        
    Raises:
        HTTPException: 上传失败时抛出 500 错误
    """
    try:
        processor = DocumentProcessor()
        result = processor.upload_document(request.content, request.filename)
        
        # 判断是否成功（包含特定标记）
        success = "[上传成功]" in result or "[跳过上传]" in result
        
        return DocumentUploadResponse(success=success, message=result, filename=request.filename)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"文档上传失败: {exc}") from exc


@router.post("/upload-file", response_model=DocumentUploadResponse, summary="上传文件")
async def upload_file(file: UploadFile = File(...)):
    """
    上传文件（multipart/form-data）
    
    📌 适用场景：
    - 传统文件上传方式
    - 大文件上传
    
    🔄 处理流程：
    1. 验证文件扩展名（仅支持 .txt / .md）
    2. 读取文件内容并解码
    3. 调用 DocumentProcessor 处理
    
    Args:
        file: 上传的文件对象
        
    Returns:
        DocumentUploadResponse: 上传结果
        
    Raises:
        HTTPException: 文件格式错误或上传失败
    """
    try:
        # 验证文件名
        if not file.filename:
            raise HTTPException(status_code=400, detail="缺少文件名")
        
        # 验证文件扩展名
        ext = os.path.splitext(file.filename)[1].lower()
        if ext not in {".txt", ".md"}:
            raise HTTPException(status_code=400, detail="仅支持 .txt / .md 文件")
        
        # 读取文件内容
        raw = await file.read()
        if not raw:
            raise HTTPException(status_code=400, detail="文件为空")
        
        # 解码文件内容
        content = _decode_content(raw)
        
        # 处理文档
        processor = DocumentProcessor()
        result = processor.upload_document(content, file.filename)
        success = "[上传成功]" in result or "[跳过上传]" in result
        
        return DocumentUploadResponse(success=success, message=result, filename=file.filename)
    except HTTPException:
        # 重新抛出 HTTP 异常
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"文件上传失败: {exc}") from exc


@router.get("/", response_model=DocumentListResponse, summary="列出已索引的文档")
async def list_documents():
    """
    获取知识库中所有文档的列表
    
    📌 返回信息包括：
    - 文件名
    - 分块数量
    - 内容预览
    - 更新时间
    
    Returns:
        DocumentListResponse: 文档列表响应
        
    Raises:
        HTTPException: 获取失败时抛出 500 错误
    """
    try:
        processor = DocumentProcessor()
        return DocumentListResponse(success=True, documents=processor.list_documents())
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"获取文档列表失败: {exc}") from exc


@router.delete("/{filename}", summary="删除已索引的文档")
async def delete_document(filename: str):
    """
    从知识库中删除指定文档
    
    📌 删除内容：
    - 向量数据库中的文档块
    - 注意：不会删除 MD5 记录
    
    Args:
        filename: 要删除的文件名
        
    Returns:
        dict: 包含删除结果的字典
        
    Raises:
        HTTPException: 文档不存在或删除失败
    """
    try:
        processor = DocumentProcessor()
        removed = processor.delete_document(filename)
        
        if removed == 0:
            raise HTTPException(status_code=404, detail=f"未找到文档: {filename}")
        
        return {"success": True, "filename": filename, "removed_chunks": removed}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"删除文档失败: {exc}") from exc


@router.post("/rebuild", summary="重建知识索引")
async def rebuild_documents():
    """
    重建整个知识库索引
    
    ⚠️ 警告：此操作会删除所有现有数据！
    
    📌 适用场景：
    - 修改了向量数据库配置（如距离函数）
    - 测试数据混乱需要清空重来
    - 想从头开始构建知识库
    
    🔄 操作流程：
    1. 删除 ChromaDB 目录
    2. 删除 MD5 记录文件
    3. 重新创建必要目录
    
    Returns:
        dict: 重建结果
        
    Raises:
        HTTPException: 重建失败时抛出 500 错误
    """
    try:
        reset_vector_database()
        return {"success": True, "message": "知识库已重建"}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"重建失败: {exc}") from exc
