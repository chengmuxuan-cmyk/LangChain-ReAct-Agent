"""
向量存储服务

📌 核心功能：
封装 ChromaDB 向量数据库的创建、管理和检索操作

💡 设计模式：
- 工厂函数：create_vector_store() - 避免代码重复
- 服务类：VectorStoreService - 提供统一的接口

🗄️ ChromaDB 特点：
- 开源向量数据库
- 支持持久化存储
- 内置相似度搜索
- 支持元数据过滤
"""
import os
from langchain_chroma import Chroma
from demo.rag_bak import settings


def create_vector_store(embedding_function):
    """
    创建 Chroma 向量存储实例（工厂函数）
    
    📌 为什么使用工厂函数？
    - 避免在多处重复初始化逻辑
    - 便于统一修改配置
    - 方便测试时替换实现
    
    Args:
        embedding_function: 嵌入模型实例（用于将文本转为向量）
        
    Returns:
        Chroma: 配置好的 Chroma 向量存储实例
        
    💡 Chroma 关键参数：
    - collection_name: 集合名称（类似数据库中的表）
    - embedding_function: 嵌入模型（自动向量化文本）
    - persist_directory: 持久化目录（重启后数据不丢失）
    - collection_metadata: 集合元数据（配置距离算法）
    """
    # 确保持久化目录存在
    os.makedirs(settings.PERSIST_DIRECTORY, exist_ok=True)
    
    # 创建并返回 Chroma 实例
    return Chroma(
        collection_name=settings.COLLECTION_NAME,      # 集合名称："ragDB"
        embedding_function=embedding_function,          # 嵌入模型
        persist_directory=settings.PERSIST_DIRECTORY,   # 持久化目录："rag/chroma_db"
        # 使用余弦相似度(Cosine Similarity),分数范围[0, 1],越大越相似
        collection_metadata={"hnsw:space": "cosine"}
    )


class VectorStoreService:
    """
    向量数据库服务类
    
    📌 职责：
    - 管理向量存储实例
    - 提供文档检索功能
    - 配置相似度阈值和返回数量
    
    💡 为什么需要这个服务类？
    - 封装 ChromaDB 的复杂性
    - 提供统一的检索接口
    - 便于切换向量数据库实现
    """

    def __init__(self, embedding):
        """
        初始化向量数据库服务
        
        Args:
            embedding: 向量嵌入模型实例
            
        🔄 初始化流程：
        1. 保存嵌入模型引用
        2. 调用工厂函数创建向量存储
        """
        self.embedding = embedding
        # 使用工厂函数创建向量存储实例
        self.vector_store = create_vector_store(self.embedding)
       
    def get_retriever(self, score_threshold=settings.SCORE_THRESHOLD):
        """
        获取向量检索器实例
        
        📌 检索器的作用：
        将用户问题转换为向量，然后在数据库中查找最相似的文档
        
        Args:        
            score_threshold: 相似度分数阈值(0-1),低于此分数的文档将被过滤掉
            
        Returns:      
            VectorStoreRetriever: 向量检索器实例
        
        💡 检索器配置说明：
        - search_type: 检索模式
          * "similarity": 仅按相似度排序
          * "similarity_score_threshold": 相似度 + 阈值过滤（推荐）
          * "mmr": 最大边界相关（多样性优先）
        
        - search_kwargs:
          * k: 返回最相似的前K个文档（候选集大小）
          * score_threshold: 最低相似度要求，避免返回不相关的文档
        
        🎯 调优建议：
        - 如果检索结果太少 → 降低 score_threshold 或增加 k
        - 如果检索结果太多但不相关 → 提高 score_threshold
        """
        retriever = self.vector_store.as_retriever(
            search_type="similarity_score_threshold",  # 使用相似度分数阈值模式
            search_kwargs={
                "k": settings.SIMILARITY_TOP_K,        # 最终返回的文档数量（默认 4）
                "score_threshold": score_threshold      # 相似度分数阈值（默认 0.8）
            }
        )
        return retriever
