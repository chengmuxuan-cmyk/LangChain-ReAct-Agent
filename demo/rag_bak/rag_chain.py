"""
RAG 链构建器

📌 核心功能：
这是整个 RAG 系统的"大脑"，负责：
1. 向量检索相关文档
2. 构建提示词（结合上下文和历史对话）
3. 调用 LLM 生成回答
4. 管理会话历史

🔄 完整工作流程：
用户提问 → 向量检索 → 格式化文档 → 构建提示词 → LLM 生成 → 返回回答 + 引用
"""
import json
import time
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables.history import RunnableWithMessageHistory
from demo.rag_bak import settings
from demo.rag_bak.chat_model_service import create_chat_model
from demo.rag_bak.embeddings_service import create_embeddings_model
from demo.rag_bak.message_history import get_session_history
from demo.rag_bak.vector_store_service import VectorStoreService


class RAGChainBuilder:
    """
    RAG 聊天管道构建器
    
    📌 职责：
    - 初始化所有组件（嵌入模型、向量库、LLM）
    - 构建 RAG 链（检索 + 生成）
    - 提供查询接口（流式/非流式）
    
    💡 设计模式：
    使用 LangChain 的 Runnable 模式，将多个步骤串联成管道
    """

    def __init__(self, score_threshold=settings.SCORE_THRESHOLD):
        """
        初始化 RAG 链构建器
        
        🔄 初始化流程：
        1. 创建嵌入模型（用于文本向量化）
        2. 创建向量存储服务（连接 ChromaDB）
        3. 配置检索器（设置相似度阈值）
        4. 加载提示词模板
        5. 创建聊天模型（LLM）
        6. 构建完整的 RAG 链
        
        Args:
            score_threshold: 相似度分数阈值 (0-1)，低于此值的文档会被过滤
        """
        # 第一步：创建嵌入模型
        self.embedding = create_embeddings_model()
        
        # 第二步：创建向量存储服务
        self.vector_service = VectorStoreService(self.embedding)
        
        # 第三步：配置检索器
        self.retriever = self.vector_service.get_retriever(score_threshold=score_threshold)
        
        # 第四步：加载提示词模板
        self.prompt_template = ChatPromptTemplate.from_messages(settings.RAG_PROMPT_TEMPLATE)
        
        # 第五步：创建聊天模型
        self.chat_model = create_chat_model()
        
        # 第六步：构建 RAG 链
        self.rag_chain = self._build_rag_chain()

    def _format_documents(self, docs):
        """
        将检索到的文档格式化为字符串
        
        📌 格式化示例：
        文档片段: xxx内容xxx
        文档元数据: {"source": "file.txt", ...}
        
        文档片段: yyy内容yyy
        文档元数据: {"source": "file2.txt", ...}
        
        Args:
            docs: 检索到的文档列表
            
        Returns:
            str: 格式化后的文档字符串
        """
        if not docs:
            return "无相关参考资料。"

        rows = []
        for doc in docs:
            rows.append(
                "文档片段: {content}\n文档元数据: {meta}".format(
                    content=doc.page_content,
                    meta=json.dumps(doc.metadata or {}, ensure_ascii=False),
                )
            )
        return "\n\n".join(rows)

    def _map_reference(self, doc, rank):
        """
        将文档映射为引用对象
        
        📌 用途：
        前端展示引用来源时需要的结构化数据
        
        Args:
            doc: 检索到的文档
            rank: 引用排名（从 1 开始）
            
        Returns:
            dict: 包含来源、预览、元数据的字典
        """
        metadata = doc.metadata or {}
        return {
            "rank": rank,
            "source": metadata.get("source", "unknown"),
            "chunk_preview": doc.page_content[:220].strip(),  # 前 220 字符作为预览
            "metadata": metadata,
        }

    def build_context(self, question: str) -> dict:
        """
        构建问答上下文
        
        🔄 处理流程：
        1. 使用问题在向量库中检索相关文档
        2. 格式化文档为字符串
        3. 提取引用信息
        4. 返回上下文数据
        
        Args:
            question: 用户问题
            
        Returns:
            dict: 包含以下键：
                - context: 格式化后的文档字符串
                - references: 引用文档列表
                - source_snapshot: 检索快照（问题和检索数量）
        """
        # 第一步：向量检索
        docs = self.retriever.invoke(question)
        
        # 第二步：构建引用列表
        references = [self._map_reference(doc, index + 1) for index, doc in enumerate(docs)]
        
        # 第三步：返回上下文
        return {
            "context": self._format_documents(docs),
            "references": references,
            "source_snapshot": {"query": question, "retrieved_count": len(references)},
        }

    def _build_rag_chain(self):
        """
        构建 RAG 链（核心方法）
        
        📌 LangChain Runnable 管道：
        提示词模板 → 聊天模型 → 字符串解析器
        
        📌 RunnableWithMessageHistory 的作用：
        自动管理会话历史，每次对话都会：
        1. 加载历史消息
        2. 添加到提示词中
        3. 保存新生成的消息
        
        Returns:
            RunnableWithMessageHistory: 带历史记忆的 RAG 链
        """
        # 基础链：提示词 → LLM → 字符串输出
        base_chain = self.prompt_template | self.chat_model | StrOutputParser()
        
        # 添加历史记忆功能
        return RunnableWithMessageHistory(
            base_chain,
            get_session_history,              # 获取会话历史的函数
            input_messages_key="input",       # 输入消息的键名
            history_messages_key="history",   # 历史消息的键名
        )

    def query_with_sources(self, question: str, session_id: str = "default") -> dict:
        """
        查询并返回带引用来源的完整结果
        
        🔄 完整流程：
        1. 记录开始时间
        2. 构建上下文（向量检索）
        3. 调用 RAG 链生成回答
        4. 计算耗时
        5. 返回完整结果
        
        Args:
            question: 用户问题
            session_id: 会话 ID（用于管理历史对话）
            
        Returns:
            dict: 包含以下键：
                - answer: LLM 生成的回答
                - references: 引用文档列表
                - source_snapshot: 检索快照
                - latency_ms: 处理耗时（毫秒）
        """
        started = time.time()
        
        # 第一步：构建上下文（向量检索）
        context_data = self.build_context(question)
        
        # 第二步：调用 RAG 链生成回答
        answer = self.rag_chain.invoke(
            {"input": question, "context": context_data["context"]},
            config={"configurable": {"session_id": session_id}},
        )
        
        # 第三步：返回完整结果
        return {
            "answer": answer,
            "references": context_data["references"],
            "source_snapshot": context_data["source_snapshot"],
            "latency_ms": int((time.time() - started) * 1000),
        }

    async def stream_with_sources(self, question: str, session_id: str = "default", context_data: dict | None = None):
        """
        流式生成回答（异步）
        
        📌 与 query_with_sources 的区别：
        - query_with_sources: 等待完整回答后一次性返回
        - stream_with_sources: 逐字生成回答（打字机效果）
        
        🔄 处理流程：
        1. 准备上下文（如果未提供则重新检索）
        2. 流式调用 RAG 链
        3. 逐块 yield 生成的文本
        
        Args:
            question: 用户问题
            session_id: 会话 ID
            context_data: 预准备的上下文（可选，避免重复检索）
            
        Yields:
            str: 生成的文本块
        """
        # 如果未提供上下文，则重新构建
        prepared = context_data or self.build_context(question)
        
        # 流式调用 RAG 链
        async for chunk in self.rag_chain.astream(
            {"input": question, "context": prepared["context"]},
            config={"configurable": {"session_id": session_id}},
        ):
            if chunk:
                yield str(chunk)

    def stream_context(self, question: str) -> dict:
        """
        仅构建上下文（不生成回答）
        
        📌 用途：
        流式响应时，先发送元数据（引用文档），再发送回答内容
        
        Args:
            question: 用户问题
            
        Returns:
            dict: 上下文数据
        """
        return self.build_context(question)

    def query(self, question: str, session_id: str = "default") -> str:
        """
        简单查询（仅返回回答文本）
        
        📌 简化版接口，适用于不需要引用来源的场景
        
        Args:
            question: 用户问题
            session_id: 会话 ID
            
        Returns:
            str: LLM 生成的回答
        """
        return self.query_with_sources(question, session_id)["answer"]
