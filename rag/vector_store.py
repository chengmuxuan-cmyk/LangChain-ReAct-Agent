"""
向量存储服务模块

负责知识库文档的向量化存储、检索和管理。

主要功能：
- 文档加载与预处理（PDF、TXT、MD等格式）
- 文本智能切块（支持不同文件类型的独立配置）
- MD5去重（避免重复入库）
- Manifest管理（记录每个文件的状态和版本）
- 向量检索（基于ChromaDB的相似度搜索）
- 增量更新（只处理变更的文件）
- 陈旧数据清理（自动删除已移除文件的向量）

核心组件：
- ChromaDB: 向量数据库
- DashScope Embeddings: 阿里云文本嵌入模型
- RecursiveCharacterTextSplitter: 递归字符文本分割器

配置来源：config/chroma.yaml
数据存储：storage/ 目录

使用示例：
    from rag.vector_store import VectorStoreService
    vs = VectorStoreService()
    vs.load_document()  # 加载文档到向量库
    retriever = vs.get_retriever()  # 获取检索器
    results = retriever.invoke("查询内容")
"""

from langchain_chroma import Chroma
from chromadb.config import Settings
from utils.config_handler import chroma_conf
from model.factory import get_embedding_model
from langchain_text_splitters import RecursiveCharacterTextSplitter
from utils.path_tool import get_abs_path
import hashlib
import json
import os
import shutil
from datetime import datetime
from utils.file_handler import (
    clean_text,
    get_file_md5_hex,
    listdir_with_allowed_type,
    normalize_documents,
    pdf_loader,
    split_qa_documents,
    txt_loader,
)
from utils.logger_handler import logger


class VectorStoreService:
    """
    知识库入库与向量库维护服务
    
    提供完整的RAG向量库管理功能，包括文档加载、切块、向量化、存储和检索。
    
    Attributes:
        collection_name: ChromaDB集合名称
        persist_directory: 向量库持久化存储目录
        md5_hex_store: MD5哈希值存储文件路径（旧版）
        manifest_store: Manifest清单文件路径（新版）
        vector_store: ChromaDB向量库实例
        default_splitter: 默认文本分割器
        txt_splitter: TXT文件专用分割器
        pdf_splitter: PDF文件专用分割器
        
    Example:
        >>> vs = VectorStoreService()
        >>> vs.load_document()  # 加载所有文档
        >>> retriever = vs.get_retriever()
        >>> results = retriever.invoke("如何重置密码？")
    """

    def __init__(self):
        """
        初始化向量存储服务
        
        执行步骤：
        1. 从配置文件读取各项参数
        2. 创建必要的目录结构
        3. 关闭ChromaDB遥测（避免无关报错）
        4. 初始化ChromaDB向量库实例
        5. 为不同文件类型创建独立的文本分割器
        """
        # 从配置文件中读取集合名称
        self.collection_name = chroma_conf['collection_name']
        # 向量库持久化存储目录
        self.persist_directory = get_abs_path(chroma_conf['persist_directory'])
        # MD5哈希值存储文件路径（用于去重，旧版方案）
        self.md5_hex_store = get_abs_path(chroma_conf['md5_hex_store'])
        # Manifest清单文件路径（新版方案，记录每个文件的状态）
        self.manifest_store = get_abs_path(
            chroma_conf.get('manifest_store', os.path.join(self.persist_directory, 'knowledge_manifest.json'))
        )
        
        # 确保向量库目录存在
        os.makedirs(self.persist_directory, exist_ok=True)
        # 确保Manifest文件所在目录存在
        manifest_dir = os.path.dirname(self.manifest_store)
        if manifest_dir:
            os.makedirs(manifest_dir, exist_ok=True)
        
        # 关闭 Chroma 匿名遥测，避免无关 telemetry 报错干扰
        os.environ.setdefault("ANONYMIZED_TELEMETRY", "False")
        
        # 创建ChromaDB向量库实例
        self.vector_store = self._create_vector_store()
        
        # 为不同文件类型创建独立的文本分割器，允许分别调优切块参数
        # 默认分割器（用于未知类型）
        self.default_splitter = self._build_splitter(
            chunk_size=chroma_conf['chunk_size'],
            chunk_overlap=chroma_conf['chunk_overlap'],
        )
        # TXT文件专用分割器
        self.txt_splitter = self._build_splitter(
            chunk_size=chroma_conf.get('txt_chunk_size', chroma_conf['chunk_size']),
            chunk_overlap=chroma_conf.get('txt_chunk_overlap', chroma_conf['chunk_overlap']),
        )
        # PDF文件专用分割器
        self.pdf_splitter = self._build_splitter(
            chunk_size=chroma_conf.get('pdf_chunk_size', chroma_conf['chunk_size']),
            chunk_overlap=chroma_conf.get('pdf_chunk_overlap', chroma_conf['chunk_overlap']),
        )

    def _build_splitter(self, chunk_size: int, chunk_overlap: int) -> RecursiveCharacterTextSplitter:
        """
        按给定参数构造文本分割器
        
        Args:
            chunk_size: 每个文本块的最大字符数
            chunk_overlap: 相邻文本块之间的重叠字符数
            
        Returns:
            RecursiveCharacterTextSplitter: 递归字符文本分割器实例
            
        Note:
            - 使用递归分割策略，优先在自然边界（段落、句子、单词）处切分
            - separators 从配置文件读取，定义分割优先级
        """
        return RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=chroma_conf['separators'],  # 分割符优先级列表
            length_function=len,  # 使用字符数计算长度
        )

    def _get_splitter(self, read_path: str) -> RecursiveCharacterTextSplitter:
        """
        根据文件类型选择更合适的文本分割器
        
        Args:
            read_path: 文件路径
            
        Returns:
            RecursiveCharacterTextSplitter: 对应的文本分割器实例
            
        Example:
            >>> splitter = vs._get_splitter("data/document.pdf")
            >>> # 返回 pdf_splitter
        """
        if read_path.endswith(".txt"):
            return self.txt_splitter
        if read_path.endswith(".pdf"):
            return self.pdf_splitter
        return self.default_splitter

    def _create_vector_store(self):
        """
        创建ChromaDB向量库客户端实例
        
        Returns:
            Chroma: ChromaDB向量库对象
            
        Note:
            - 使用DashScope嵌入模型进行向量化
            - 禁用匿名遥测以避免报错
            - 向量库数据持久化到磁盘
        """
        return Chroma(
            collection_name=self.collection_name,
            embedding_function=get_embedding_model(),  # 使用缓存的嵌入模型
            persist_directory=self.persist_directory,
            client_settings=Settings(anonymized_telemetry=False),
        )

    def get_retriever(self):
        """
        获取向量库检索器
        
        Returns:
            VectorStoreRetriever: LangChain检索器对象
            
        Example:
            >>> retriever = vs.get_retriever()
            >>> results = retriever.invoke("用户问题")
            >>> for doc in results:
            ...     print(doc.page_content)
            
        Note:
            - 检索返回的文档数量由 chroma_conf['k'] 控制
            - 默认使用相似度搜索（cosine similarity）
        """
        return self.vector_store.as_retriever(search_kwargs={"k": chroma_conf['k']})

    def get_collection_count(self):
        """
        获取向量库中文档总数
        
        Returns:
            int: 文档数量
        """
        return self.vector_store._collection.count()

    def _load_manifest(self) -> dict:
        """
        读取知识库Manifest清单，用于增量同步
        
        Manifest记录了每个已入库文件的状态，包括：
        - md5: 文件哈希值
        - chunk_count: 切块数量
        - updated_at: 最后更新时间
        
        Returns:
            dict: Manifest数据字典，键为文件相对路径，值为文件状态信息
            
        Example:
            {
                "faq.txt": {
                    "md5": "d41d8cd98f00b204e9800998ecf8427e",
                    "chunk_count": 15,
                    "updated_at": "2024-01-01T12:00:00"
                }
            }
        """
        if not os.path.exists(self.manifest_store):
            return {}
        try:
            with open(self.manifest_store, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, dict) else {}
        except Exception as e:
            logger.warning(f"读取知识库 manifest 失败，将按空 manifest 处理: {str(e)}")
            return {}

    def _save_manifest(self, manifest: dict):
        """
        保存Manifest清单到磁盘，记录每个来源文件的当前状态
        
        Args:
            manifest: Manifest数据字典
            
        Note:
            - 使用UTF-8编码保存
            - 启用ensure_ascii=False以支持中文
            - indent=2 美化JSON格式
            - sort_keys=True 保证键顺序稳定
        """
        with open(self.manifest_store, "w", encoding="utf-8") as f:
            json.dump(manifest, f, ensure_ascii=False, indent=2, sort_keys=True)

    @staticmethod
    def _manifest_item(md5_hex: str, chunk_count: int) -> dict:
        """
        构造单个知识文件的Manifest记录
        
        Args:
            md5_hex: 文件的MD5哈希值
            chunk_count: 切块数量
            
        Returns:
            dict: Manifest记录项
            
        Example:
            >>> item = VectorStoreService._manifest_item("abc123", 10)
            >>> print(item)
            {
                "md5": "abc123",
                "chunk_count": 10,
                "updated_at": "2024-01-01T12:00:00"
            }
        """
        return {
            "md5": md5_hex,
            "chunk_count": chunk_count,
            "updated_at": datetime.now().isoformat(timespec="seconds"),
        }

    def _sync_manifest_from_legacy_md5(self, manifest: dict):
        """
        兼容旧版md5.txt文件，避免升级后全部文件被重复视为新文件
        
        迁移逻辑：
        1. 如果已有Manifest或不存在旧版md5.txt，直接返回
        2. 读取旧版md5.txt中的所有哈希值
        3. 扫描data目录下所有允许的文件类型
        4. 匹配MD5值并生成新的Manifest记录
        
        Args:
            manifest: 当前Manifest字典（可能为空）
            
        Returns:
            dict: 合并后的Manifest字典
            
        Note:
            - 这是向后兼容机制，仅在首次升级到新版本时生效
            - 迁移完成后会生成新的manifest文件
        """
        if manifest or not os.path.exists(self.md5_hex_store):
            return manifest
        try:
            # 读取旧版md5.txt文件
            with open(self.md5_hex_store, "r", encoding="utf-8") as f:
                legacy_md5s = {line.strip() for line in f if line.strip()}
        except Exception as e:
            logger.warning(f"读取旧 md5 文件失败，跳过兼容迁移: {str(e)}")
            return manifest

        # 扫描data目录下所有允许的文件类型
        allowed_files_path = listdir_with_allowed_type(
            get_abs_path(chroma_conf["data_path"]),
            tuple(chroma_conf["allow_knowledge_file_type"])
        )
        
        # 为每个匹配的文件生成Manifest记录
        for path in allowed_files_path:
            md5_hex = get_file_md5_hex(path)
            if md5_hex in legacy_md5s:
                relative_source = os.path.relpath(path, get_abs_path(chroma_conf["data_path"]))
                manifest.setdefault(relative_source, self._manifest_item(md5_hex, 0))
        
        # 如果有迁移数据，保存新的Manifest
        if manifest:
            self._save_manifest(manifest)
        return manifest

    @staticmethod
    def _build_chunk_id(source: str, chunk_index: int, content: str) -> str:
        """
        基于来源、位置和内容哈希生成稳定的Chunk ID
        
        ID格式：{source}:{chunk_index}:{content_hash}
        
        Args:
            source: 文档来源（相对路径）
            chunk_index: 切块索引号
            content: 切块内容
            
        Returns:
            str: 唯一的Chunk ID字符串
            
        Example:
            >>> chunk_id = VectorStoreService._build_chunk_id("faq.txt", 0, "问题内容...")
            >>> print(chunk_id)
            'faq.txt:0:a1b2c3d4e5f6'
            
        Note:
            - 使用内容哈希确保ID的唯一性和稳定性
            - 即使重新切块，相同内容的ID也保持一致
        """
        digest = hashlib.md5(content.encode("utf-8")).hexdigest()[:12]
        return f"{source}:{chunk_index}:{digest}"

    def _delete_documents_by_source(self, source: str):
        """
        按来源删除旧切片，保证文件更新时不会残留历史版本
        
        Args:
            source: 文档来源（相对路径）
            
        Example:
            >>> vs._delete_documents_by_source("faq.txt")
            # 删除所有 source="faq.txt" 的向量
            
        Note:
            - 在重新入库前先删除该文件的旧向量
            - 避免因文件更新导致的重复数据
        """
        try:
            self.vector_store.delete(where={"source": source})
        except Exception as e:
            logger.warning(f"按来源删除旧切片失败，source={source}, error={str(e)}")

    def _cleanup_stale_documents(self, allowed_files_path: tuple[str, ...]):
        """
        清理已经从data目录移除，但仍残留在向量库中的旧来源
        
        清理流程：
        1. 获取当前data目录下所有允许的文件
        2. 读取向量库中所有文档的metadata
        3. 找出不在当前目录中的陈旧来源
        4. 删除这些陈旧来源的所有向量
        5. 更新Manifest
        
        Args:
            allowed_files_path: 当前允许的文件路径元组
            
        Note:
            - 防止删除文件后向量库中仍有残留数据
            - 保持向量库与文件系统的一致性
        """
        # 构建当前存在的文件来源集合
        existing_sources = {
            os.path.relpath(path, get_abs_path(chroma_conf["data_path"])) for path in allowed_files_path
        }
        
        # 加载Manifest（含旧版兼容）
        manifest = self._sync_manifest_from_legacy_md5(self._load_manifest())
        
        # 获取向量库中所有文档的metadata
        try:
            stored = self.vector_store.get(include=["metadatas"])
        except Exception as e:
            logger.warning(f"读取向量库元数据失败，跳过陈旧切片清理: {str(e)}")
            stored = {"metadatas": []}

        # 找出陈旧的来源
        stale_sources = set()
        for metadata in stored.get("metadatas", []):
            if not metadata:
                continue
            source = metadata.get("source")
            if source and source not in existing_sources:
                stale_sources.add(source)
        
        # 检查Manifest中是否有已删除的文件
        for source in list(manifest.keys()):
            if source not in existing_sources:
                stale_sources.add(source)

        # 删除所有陈旧来源的向量
        for source in stale_sources:
            self._delete_documents_by_source(source)
            manifest.pop(source, None)
            logger.info(f"已清理已删除知识文件遗留的切片: {source}")
        
        # 保存更新后的Manifest
        self._save_manifest(manifest)

    def reset_store(self, clear_md5=True):
        """
        重建本地向量库，处理索引文件与元数据不一致的问题
        
        重置流程：
        1. 删除ChromaDB集合
        2. 清空持久化目录
        3. 删除MD5去重文件（可选）
        4. 删除Manifest清单
        5. 重新创建向量库实例
        
        Args:
            clear_md5: 是否同时清除MD5去重文件，默认为True
            
        Warning:
            - 此操作不可逆，会删除所有向量数据
            - 需要重新调用 load_document() 加载文档
            
        Example:
            >>> vs.reset_store()  # 完全重置向量库
            >>> vs.load_document()  # 重新加载所有文档
        """
        try:
            # 删除ChromaDB集合
            self.vector_store.delete_collection()
        except Exception as e:
            logger.warning(f"删除旧向量集合失败，将继续重建目录: {str(e)}")

        try:
            # 清空持久化目录
            if os.path.exists(self.persist_directory):
                shutil.rmtree(self.persist_directory)
        except Exception as e:
            logger.warning(f"删除向量库目录失败: {str(e)}")

        # 重新创建目录
        os.makedirs(self.persist_directory, exist_ok=True)

        # 删除MD5去重文件（如果存在且需要清除）
        if clear_md5 and os.path.exists(self.md5_hex_store):
            try:
                os.remove(self.md5_hex_store)
            except Exception as e:
                logger.warning(f"删除md5去重文件失败: {str(e)}")
        
        # 删除Manifest清单
        if os.path.exists(self.manifest_store):
            try:
                os.remove(self.manifest_store)
            except Exception as e:
                logger.warning(f"删除知识库 manifest 失败: {str(e)}")

        # 重新创建向量库实例
        self.vector_store = self._create_vector_store()
        logger.info("向量库重建完成")

    def load_document(self, force_reload=False):
        """
        从数据文件读取内容并存放到向量数据库，支持MD5去重
        
        完整流程：
        1. 扫描data目录下所有允许的文件类型
        2. 清理陈旧文档（已删除文件的残留向量）
        3. 加载Manifest（含旧版兼容）
        4. 逐个处理文件：
           a. 计算MD5并检查是否变化
           b. 加载文档内容（PDF/TXT/MD）
           c. 文本清洗和标准化
           d. FAQ特殊处理（问答拆分）
           e. 添加metadata（来源、类型等）
           f. 文本切块
           g. 删除旧向量
           h. 批量写入新向量（每批10个）
           i. 更新Manifest
        
        Args:
            force_reload: 是否强制重新加载所有文件（忽略MD5检查），默认为False
            
        Example:
            >>> vs = VectorStoreService()
            >>> vs.load_document()  # 增量加载（只处理新文件和变更文件）
            >>> vs.load_document(force_reload=True)  # 强制重新加载所有文件
            
        Note:
            - FAQ/100问类资料会优先按问答结构拆分，比纯长度切块更稳定
            - DashScope单次embedding批量上限较小，采用分批写入（batch_size=10）
            - 保留exc_info以便定位具体是加载、切块还是写库阶段出错
        """
        def get_file_document(read_path):
            """
            根据文件后缀选择对应的文档加载器
            
            Args:
                read_path: 文件路径
                
            Returns:
                list[Document]: LangChain文档列表
            """
            if read_path.endswith(("txt", "md")):
                return txt_loader(read_path)
            elif read_path.endswith("pdf"):
                return pdf_loader(read_path)
            return []

        # 第1步：扫描data目录下所有允许的文件类型
        allowed_files_path = listdir_with_allowed_type(
            get_abs_path(chroma_conf["data_path"]),
            tuple(chroma_conf["allow_knowledge_file_type"])
        )
        
        # 第2步：清理陈旧文档（已删除文件的残留向量）
        self._cleanup_stale_documents(allowed_files_path)
        
        # 第3步：加载Manifest（含旧版兼容）
        manifest = self._sync_manifest_from_legacy_md5(self._load_manifest())

        # 第4步：逐个处理文件
        for path in allowed_files_path:
            # 计算文件MD5
            md5_hex = get_file_md5_hex(path)
            # 转换为相对路径（作为来源标识）
            relative_source = os.path.relpath(path, get_abs_path(chroma_conf["data_path"]))
            
            # 检查文件是否发生变化（如果未强制重载）
            if not force_reload and manifest.get(relative_source, {}).get("md5") == md5_hex:
                logger.info(f"文件{path}未发生变化，跳过加载")
                continue
            
            try:
                # a. 加载文档内容
                documents = get_file_document(path)
                if not documents:
                    logger.warning(f"文件{path}没有加载到任何文档，可能是格式不受支持")
                    continue
                
                # b. 文本清洗和标准化
                documents = normalize_documents(documents)
                
                # c. FAQ特殊处理：问答结构拆分
                # FAQ/100问类资料优先按问答结构拆分，比纯长度切块更稳定
                if relative_source.endswith("100问.txt") or "常见问题" in clean_text(documents[0].page_content[:80]):
                    documents = split_qa_documents(documents)
                
                # d. 添加metadata（来源、类型等）
                for document in documents:
                    document.metadata["source"] = relative_source
                    document.metadata["source_type"] = os.path.splitext(path)[1].lstrip(".").lower()
                
                # e. 文本切块
                split_document = self._get_splitter(path).split_documents(documents)
                if not split_document:
                    logger.warning(f"文件{path}没有被切分成任何文档，可能是内容过短或切分参数不合适")
                    continue
                
                # f. 删除旧向量（准备更新）
                self._delete_documents_by_source(relative_source)
                
                # g. 为每个切块添加索引
                for index, document in enumerate(split_document):
                    document.metadata["chunk_index"] = index
                
                # h. 生成稳定的Chunk ID
                ids = [
                    self._build_chunk_id(
                        relative_source,
                        index,
                        document.page_content,
                    )
                    for index, document in enumerate(split_document)
                ]
                
                # i. 批量写入新向量（DashScope单次embedding批量上限较小）
                batch_size = 10
                for i in range(0, len(split_document), batch_size):
                    self.vector_store.add_documents(
                        split_document[i:i + batch_size],
                        ids=ids[i:i + batch_size],
                    )
                
                # j. 更新Manifest
                manifest[relative_source] = self._manifest_item(md5_hex, len(split_document))
                self._save_manifest(manifest)
                logger.info(f"文件{path}已成功加载到向量数据库中")
                
            except Exception as e:
                # 保留 exc_info，方便定位具体是加载、切块还是写库阶段出错
                logger.error(f"加载文件{path}到向量数据库失败: {str(e)}", exc_info=True)
                continue


if __name__ == '__main__':
    # 测试向量库功能
    vs = VectorStoreService()
    
    # 加载文档到向量库
    print("正在加载文档...")
    vs.load_document()
    
    # 获取检索器
    retriever = vs.get_retriever()
    
    # 测试检索
    print("\n测试检索：'迷路'")
    res = retriever.invoke("迷路")
    for r in res:
        print("-" * 50)
        print(r.page_content)
        print(f"来源: {r.metadata.get('source')}")
        print(f"相似度分数: {r.metadata.get('score', 'N/A')}")
