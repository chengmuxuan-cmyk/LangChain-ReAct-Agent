"""Document management adapter for the current vector store implementation."""
import json
import os
import re
from datetime import datetime

from rag.vector_store import VectorStoreService
from utils.config_handler import chroma_conf
from utils.file_handler import clean_text
from utils.path_tool import get_abs_path


ALLOWED_UPLOAD_EXTENSIONS = {".txt", ".md"}


class DocumentService:
    def __init__(self) -> None:
        self.data_dir = get_abs_path(chroma_conf["data_path"])
        self.manifest_file = get_abs_path(
            chroma_conf.get("manifest_store", os.path.join(chroma_conf["persist_directory"], "knowledge_manifest.json"))
        )
        self._vector_store: VectorStoreService | None = None

    @property
    def vector_store(self) -> VectorStoreService:
        if self._vector_store is None:
            self._vector_store = VectorStoreService()
        return self._vector_store

    def _load_manifest(self) -> dict:
        if not os.path.exists(self.manifest_file):
            return {}
        try:
            with open(self.manifest_file, "r", encoding="utf-8") as file:
                data = json.load(file)
        except Exception:
            return {}
        return data if isinstance(data, dict) else {}

    def _save_manifest(self, manifest: dict) -> None:
        os.makedirs(os.path.dirname(self.manifest_file), exist_ok=True)
        with open(self.manifest_file, "w", encoding="utf-8") as file:
            json.dump(manifest, file, ensure_ascii=False, indent=2, sort_keys=True)

    @staticmethod
    def _safe_upload_name(filename: str) -> str:
        base_name = os.path.basename(filename.strip())
        base_name = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', "_", base_name)
        if not base_name:
            raise ValueError("文件名不能为空")
        ext = os.path.splitext(base_name)[1].lower()
        if ext not in ALLOWED_UPLOAD_EXTENSIONS:
            raise ValueError("仅支持 .txt / .md 文件")
        return base_name

    def _safe_source(self, filename: str) -> str:
        source = os.path.normpath(filename.strip()).replace("\\", os.sep).replace("/", os.sep)
        if source.startswith("..") or os.path.isabs(source):
            raise ValueError("非法文件路径")
        return source

    def _preview_for_source(self, source: str) -> str:
        path = os.path.abspath(os.path.join(self.data_dir, self._safe_source(source)))
        if not path.startswith(os.path.abspath(self.data_dir)):
            return ""
        if not os.path.exists(path) or not path.lower().endswith((".txt", ".md")):
            return ""
        try:
            with open(path, "r", encoding="utf-8") as file:
                return clean_text(file.read())[:120]
        except Exception:
            return ""

    def upload_document(self, content: str, filename: str) -> str:
        safe_name = self._safe_upload_name(filename)
        os.makedirs(self.data_dir, exist_ok=True)
        target = os.path.join(self.data_dir, safe_name)
        with open(target, "w", encoding="utf-8") as file:
            file.write(content)
        self.vector_store.load_document()
        return f"上传成功: {safe_name}"

    def list_documents(self) -> list[dict]:
        manifest = self._load_manifest()
        rows = []
        for source, item in sorted(manifest.items()):
            rows.append(
                {
                    "filename": source,
                    "chunk_count": int(item.get("chunk_count") or 0),
                    "preview": self._preview_for_source(source),
                    "updated_at": item.get("updated_at") or "",
                }
            )

        if rows:
            return rows

        if not os.path.isdir(self.data_dir):
            return []
        for root, _, filenames in os.walk(self.data_dir):
            for filename in sorted(filenames):
                if not filename.lower().endswith((".txt", ".md", ".pdf")):
                    continue
                path = os.path.join(root, filename)
                source = os.path.relpath(path, self.data_dir)
                rows.append(
                    {
                        "filename": source,
                        "chunk_count": 0,
                        "preview": self._preview_for_source(source),
                        "updated_at": datetime.fromtimestamp(os.path.getmtime(path)).isoformat(),
                    }
                )
        return rows

    def delete_document(self, filename: str) -> int:
        source = self._safe_source(filename)
        removed = 0
        try:
            stored = self.vector_store.vector_store.get(where={"source": source})
            ids = stored.get("ids", []) if isinstance(stored, dict) else []
            if ids:
                self.vector_store.vector_store.delete(ids=ids)
                removed = len(ids)
        except Exception:
            removed = 0

        path = os.path.abspath(os.path.join(self.data_dir, source))
        if path.startswith(os.path.abspath(self.data_dir)) and os.path.exists(path):
            os.remove(path)
            removed = max(removed, 1)

        manifest = self._load_manifest()
        if source in manifest:
            manifest.pop(source, None)
            self._save_manifest(manifest)
            removed = max(removed, 1)
        return removed

    def rebuild(self) -> None:
        self.vector_store.reset_store(clear_md5=True)
        self.vector_store.load_document(force_reload=True)


document_service = DocumentService()
