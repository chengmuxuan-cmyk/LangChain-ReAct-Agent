"""
文档处理器

📌 核心功能：
负责文档的上传、分块、向量化和存储管理

🔄 文档上传流程：
原始文本 → MD5 去重检查 → 文本分块 → 添加元数据 → 向量化 → 存入 ChromaDB

💡 关键概念：
- 文本分块 (Chunking): 将长文档切分为小片段，便于检索
- MD5 去重: 避免重复上传相同内容的文档
- 元数据 (Metadata): 记录文档来源、创建时间等信息
"""
import datetime
import hashlib
import os
from collections import defaultdict
from langchain_text_splitters import RecursiveCharacterTextSplitter
from demo.rag_bak import settings
from demo.rag_bak.embeddings_service import create_embeddings_model
from demo.rag_bak.vector_store_service import create_vector_store


def calculate_md5(text: str) -> str:
    """
    计算文本的 MD5 哈希值
    
    📌 用途：
    用于文档去重，相同内容的文档会产生相同的 MD5 值
    
    Args:
        text: 输入文本
        
    Returns:
        str: MD5 哈希字符串（32 位十六进制）
        
    💡 示例：
    >>> calculate_md5("Hello World")
    'b10a8db164e0754105b7a99be72e3fe5'
    """
    md5 = hashlib.md5()
    md5.update(text.encode("utf-8"))
    return md5.hexdigest()


def check_md5_exists(md5_str: str) -> bool:
    """
    检查 MD5 是否已存在于记录文件中
    
    📌 文件位置：rag/md5/knowledge_md5.txt
    
    Args:
        md5_str: 要检查的 MD5 字符串
        
    Returns:
        bool: True 表示已存在，False 表示不存在
    """
    # 如果 MD5 文件不存在，创建空文件
    if not os.path.exists(settings.MD5_FILE_PATH):
        os.makedirs(os.path.dirname(settings.MD5_FILE_PATH), exist_ok=True)
        open(settings.MD5_FILE_PATH, "w", encoding="utf-8").close()
        return False
    
    # 逐行读取并比对
    with open(settings.MD5_FILE_PATH, "r", encoding="utf-8") as file:
        for line in file:
            if line.strip() == md5_str:
                return True
    return False


def save_md5(md5_str: str) -> None:
    """
    保存 MD5 到记录文件
    
    Args:
        md5_str: 要保存的 MD5 字符串
    """
    with open(settings.MD5_FILE_PATH, "a", encoding="utf-8") as file:
        file.write(md5_str + "\n")


class DocumentProcessor:
    """
    文档处理器类
    
    📌 职责：
    - 初始化向量存储和文本分割器
    - 处理文档上传（去重、分块、向量化）
    - 管理文档列表和删除
    
    💡 设计说明：
    每个 DocumentProcessor 实例都会创建独立的向量存储连接
    """
    
    def __init__(self):
        """
        初始化文档处理器
        
        🔄 初始化步骤：
        1. 创建嵌入模型
        2. 创建向量存储
        3. 配置文本分割器
        """
        # 第一步：创建嵌入模型
        embedding_model = create_embeddings_model()
        
        # 第二步：创建向量存储
        self.vector_store = create_vector_store(embedding_model)
        
        # 第三步：配置文本分割器
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.CHUNK_SIZE,          # 每块最大字符数
            chunk_overlap=settings.CHUNK_OVERLAP,    # 块之间重叠字符数
            separators=settings.CHUNK_SEPARATORS,    # 分隔符优先级列表
            length_function=len,                     # 长度计算函数
        )

    def upload_document(self, content: str, filename: str) -> str:
        """
        上传文档到知识库
        
        🔄 完整流程：
        1. 计算内容 MD5
        2. 检查是否已存在（去重）
        3. 根据长度决定是否分块
        4. 添加元数据
        5. 向量化并存入数据库
        6. 保存 MD5 记录
        
        Args:
            content: 文档内容字符串
            filename: 文档文件名（作为元数据）
            
        Returns:
            str: 操作结果消息
            
        💡 返回值示例：
        - "[上传成功] 已上传 5 个文档块。"
        - "[跳过上传] 文档已存在。"
        """
        # 第一步：计算 MD5
        md5_hex = calculate_md5(content)
        
        # 第二步：检查是否已存在
        if check_md5_exists(md5_hex):
            return "[跳过上传] 文档已存在。"

        # 第三步：文本分块
        # 如果文档超过最大长度，进行分块；否则保持完整
        if len(content) > settings.MAX_SPLIT_LENGTH:
            chunks = self.text_splitter.split_text(content)
        else:
            chunks = [content]

        # 第四步：准备元数据
        metadata = {
            "source": filename,                                          # 来源文件名
            "create_time": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),  # 创建时间
            "operator": "admin",                                         # 操作者
        }
        
        # 第五步：向量化并存入数据库
        # add_texts 会自动调用嵌入模型将文本转为向量
        self.vector_store.add_texts(chunks, metadatas=[metadata for _ in chunks])
        
        # 第六步：保存 MD5 记录
        save_md5(md5_hex)
        
        return f"[上传成功] 已上传 {len(chunks)} 个文档块。"

    def list_documents(self) -> list[dict]:
        """
        列出知识库中所有文档
        
        📌 返回信息：
        - 文件名
        - 分块数量
        - 内容预览（前 120 字符）
        - 更新时间
        
        🔄 处理逻辑：
        1. 从向量库获取所有文档和元数据
        2. 按文件名分组统计
        3. 按文件名排序返回
        
        Returns:
            list[dict]: 文档信息列表
        """
        # 第一步：获取所有数据
        result = self.vector_store.get(include=["metadatas", "documents"])
        metadatas = result.get("metadatas", [])
        docs = result.get("documents", [])
        
        # 第二步：按文件名分组
        grouped: dict[str, dict] = defaultdict(
            lambda: {"filename": "", "chunk_count": 0, "preview": "", "updated_at": ""}
        )
        
        for index, metadata in enumerate(metadatas):
            source = (metadata or {}).get("source", "unknown")
            row = grouped[source]
            row["filename"] = source
            row["chunk_count"] += 1
            row["updated_at"] = (metadata or {}).get("create_time", "")
            
            # 只保留第一个块的预览
            if not row["preview"] and index < len(docs):
                row["preview"] = (docs[index] or "")[:120]
        
        # 第三步：按文件名排序
        return sorted(grouped.values(), key=lambda item: item["filename"])

    def delete_document(self, filename: str) -> int:
        """
        从知识库中删除指定文档
        
        📌 删除范围：
        - 向量数据库中该文件的所有分块
        - 注意：不会删除 MD5 记录（如需完全清除请重建数据库）
        
        Args:
            filename: 要删除的文件名
            
        Returns:
            int: 删除的分块数量（0 表示未找到）
        """
        # 第一步：查询该文件的所有 ID
        query = self.vector_store.get(where={"source": filename})
        ids = query.get("ids", [])
        
        if not ids:
            return 0
        
        # 第二步：批量删除
        self.vector_store.delete(ids=ids)
        
        return len(ids)
