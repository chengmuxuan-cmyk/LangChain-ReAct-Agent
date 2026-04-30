"""Document management routes."""
import os

from fastapi import APIRouter, File, HTTPException, UploadFile

from api.schemas import DocumentListResponse, DocumentUploadRequest, DocumentUploadResponse
from api.services.document_service import document_service


router = APIRouter(prefix="/documents", tags=["documents"], responses={404: {"description": "Not found"}})


def _decode_content(raw: bytes) -> str:
    for encoding in ("utf-8", "utf-8-sig", "gbk", "latin-1"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="ignore")


@router.post("/upload", response_model=DocumentUploadResponse, summary="上传文本到知识库")
async def upload_document(request: DocumentUploadRequest):
    try:
        message = document_service.upload_document(request.content, request.filename)
        return DocumentUploadResponse(success=True, message=message, filename=request.filename)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"文档上传失败: {exc}") from exc


@router.post("/upload-file", response_model=DocumentUploadResponse, summary="上传文件到知识库")
async def upload_file(file: UploadFile = File(...)):
    try:
        if not file.filename:
            raise HTTPException(status_code=400, detail="缺少文件名")

        ext = os.path.splitext(file.filename)[1].lower()
        if ext not in {".txt", ".md"}:
            raise HTTPException(status_code=400, detail="仅支持 .txt / .md 文件")

        raw = await file.read()
        if not raw:
            raise HTTPException(status_code=400, detail="文件内容为空")

        content = _decode_content(raw)
        message = document_service.upload_document(content, file.filename)
        return DocumentUploadResponse(success=True, message=message, filename=file.filename)
    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"文件上传失败: {exc}") from exc


@router.get("/", response_model=DocumentListResponse, summary="文档列表")
async def list_documents():
    try:
        return DocumentListResponse(success=True, documents=document_service.list_documents())
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"获取文档列表失败: {exc}") from exc


@router.delete("/{filename}", summary="删除文档")
async def delete_document(filename: str):
    try:
        removed = document_service.delete_document(filename)
        if removed == 0:
            raise HTTPException(status_code=404, detail=f"文档不存在: {filename}")
        return {"success": True, "filename": filename, "removed_chunks": removed}
    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"删除文档失败: {exc}") from exc


@router.post("/rebuild", summary="重建知识库索引")
async def rebuild_documents():
    try:
        document_service.rebuild()
        return {"success": True, "message": "知识库索引已重建"}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"重建索引失败: {exc}") from exc
