"""
RAG总结服务模块

提供基于检索增强生成（RAG）的智能问答功能。

核心流程：
1. 查询扩展：将用户口语化问题转换为更适合检索的表达
2. 向量检索：从ChromaDB中召回相关文档片段
3. 轻量重排：结合向量相似度和关键词覆盖率重新排序
4. LLM总结：基于检索到的上下文生成最终答案
5. 引用整理：附加参考来源信息

主要特性：
- 自动同义词扩展（如"迷路" -> "定位异常/建图异常/导航异常"）
- 停用词过滤，提升检索精度
- 索引损坏自动修复机制
- 首次使用自动加载知识库
- 支持引用来源追踪

配置来源：config/chroma.yaml, config/prompt.yaml
依赖服务：VectorStoreService（向量库）

使用示例：
    from rag.rag_service import RagSummarizeService
    rag = RagSummarizeService()
    answer = rag.rag_summarize("扫地机器人迷路怎么办？")
    print(answer)
"""

import re
import threading

from rag.vector_store import VectorStoreService
from utils.config_handler import chroma_conf
from utils.prompt_loader import load_rag_prompts
from utils.logger_handler import logger
from langchain_core.prompts import PromptTemplate
from model.factory import get_chat_model
from langchain_core.output_parsers import StrOutputParser


class RagSummarizeService(object):
    """
    RAG服务入口，负责检索、重排、总结和来源整理
    
    这是整个RAG系统的核心服务类，封装了从用户提问到最终答案的完整流程。
    
    Attributes:
        vector_store: 向量存储服务实例
        prompt_template: RAG总结提示词模板
        model: 聊天模型实例
        chain: LangChain执行链（提示词 -> 模型 -> 解析器）
        top_k: 最终返回的文档数量
        candidate_k: 候选召回数量（通常大于top_k，用于重排）
        min_relevance_score: 最低相关性分数阈值
        synonym_map: 同义词映射表，用于查询扩展
        stopwords: 停用词集合，用于过滤无意义词汇
        
    Example:
        >>> rag = RagSummarizeService()
        >>> answer = rag.rag_summarize("扫地机器人回不了充怎么办？")
        >>> print(answer)
    """

    def __init__(self):
        """
        初始化RAG服务
        
        执行步骤：
        1. 创建向量存储服务实例
        2. 加载RAG总结提示词
        3. 创建LangChain执行链
        4. 读取检索参数配置
        5. 初始化同义词映射表和停用词集合
        """
        # 创建向量存储服务实例
        self.vector_store = VectorStoreService()
        # 标记是否已检查过向量库就绪状态
        self._collection_ready_checked = False
        # 线程锁，用于保护向量库重建操作（避免并发修复）
        self._repair_lock = threading.Lock()
        
        # 加载RAG总结提示词模板
        self.prompt_text = load_rag_prompts()
        self.prompt_template = PromptTemplate.from_template(self.prompt_text)
        
        # 获取聊天模型实例（使用缓存）
        self.model = get_chat_model()
        
        # 初始化LangChain执行链
        self.chain = self._init_chain()
        
        # 读取检索参数配置
        self.top_k = chroma_conf["k"]  # 最终返回的文档数量
        # 候选召回数量（通常是top_k的2倍，用于后续重排筛选）
        self.candidate_k = chroma_conf.get("candidate_k", max(self.top_k * 2, self.top_k))
        # 最低相关性分数阈值（低于此分数的文档会被过滤）
        self.min_relevance_score = chroma_conf.get("min_relevance_score", 0.0)
        
        # ====================================================================
        # 同义词映射表：将口语化表达扩展为更专业的检索词
        # 格式：{口语词: [专业术语1, 专业术语2, ...]}
        # ====================================================================
        self.synonym_map = {
            "不回充": ["回充失败", "无法返回充电座", "找不到充电座"],
            "回不了充": ["回充失败", "无法返回充电座"],
            "迷路": ["定位异常", "建图异常", "导航异常"],
            "漏扫": ["清扫遗漏", "覆盖率低"],
            "水痕": ["拖地水痕", "拖布湿度", "地面残留水渍"],
            "缠头发": ["毛发缠绕", "边刷缠绕", "主刷缠绕"],
            "噪音大": ["异响", "噪声异常"],
            "不出水": ["拖地不出水", "水箱异常"],
            "卡住": ["脱困失败", "避障失败"],
        }
        
        # ====================================================================
        # 停用词集合：在提取检索关键词时会被过滤掉
        # 包括：助词、语气词、代词、常见动词等
        # ====================================================================
        self.stopwords = {
            "的", "了", "呢", "吗", "呀", "啊", "我", "想", "请问", "一下", "怎么", "怎样",
            "是否", "一个", "这个", "那个", "可以", "需要", "有没有", "如何", "机器人", "扫地机器人",
        }

    def _init_chain(self):
        """
        构造"提示词 -> 模型 -> 文本解析"的最小总结链
        
        Returns:
            RunnableSerializable: LangChain可执行对象
            
        Note:
            - 使用LCEL（LangChain Expression Language）语法构建链条
            - 流程：PromptTemplate | ChatModel | StrOutputParser
            - StrOutputParser将模型的AIMessage转换为纯文本字符串
        """
        chain = self.prompt_template | self.model | StrOutputParser()
        return chain

    def _ensure_collection_ready(self):
        """
        确保向量库已就绪，如果为空则自动触发知识入库
        
        目的：避免首次使用时因向量库为空而直接返回空检索结果。
        
        执行逻辑：
        1. 检查是否已经验证过（避免重复检查）
        2. 获取当前向量库文档数量
        3. 如果数量为0，自动调用load_document()加载文档
        4. 记录日志并更新状态标记
        
        Note:
            - 只在首次调用时执行一次
            - 如果加载失败会记录错误但不中断程序
        """
        if self._collection_ready_checked:
            return
        
        self._collection_ready_checked = True

        try:
            # 获取当前向量库中的文档数量
            current_count = self.vector_store.vector_store._collection.count()
        except Exception as e:
            logger.error(f"获取向量库文档数量失败: {str(e)}", exc_info=True)
            return

        # 如果已有文档，无需加载
        if current_count > 0:
            logger.info(f"当前向量库已有文档，数量: {current_count}")
            return

        # 向量库为空，自动加载知识文档
        logger.warning("检测到向量库为空，开始自动加载知识文档")
        try:
            self.vector_store.load_document()
            latest_count = self.vector_store.vector_store._collection.count()
            logger.info(f"自动加载完成，当前向量库文档数量: {latest_count}")
        except Exception as e:
            logger.error(f"自动加载知识文档失败: {str(e)}", exc_info=True)

    @staticmethod
    def _is_corrupted_index_error(error: Exception) -> bool:
        """
        判断异常是否为向量索引损坏错误
        
        Args:
            error: 捕获的异常对象
            
        Returns:
            bool: 是否为索引损坏错误
            
        Note:
            - 通过错误消息中的关键字判断
            - 常见错误："hnsw segment reader", "nothing found on disk", "error executing plan"
        """
        message = str(error).lower()
        return (
            "hnsw segment reader" in message
            or "nothing found on disk" in message
            or "error executing plan" in message
        )

    def _repair_vector_store(self):
        """
        在检测到索引损坏时，串行重建向量库
        
        重建流程：
        1. 获取线程锁（避免并发修复）
        2. 重置向量库（删除所有数据）
        3. 强制重新加载所有文档
        4. 更新就绪状态标记
        5. 记录新文档数量
        
        Warning:
            - 此操作会清空所有向量数据
            - 使用线程锁保证同一时间只有一个线程在执行修复
        """
        with self._repair_lock:
            logger.warning("检测到向量索引异常，开始重建向量库")
            # 重置向量库（清除MD5去重文件）
            self.vector_store.reset_store(clear_md5=True)
            # 强制重新加载所有文档
            self.vector_store.load_document(force_reload=True)
            # 更新就绪状态
            self._collection_ready_checked = True
            # 记录新文档数量
            latest_count = self.vector_store.get_collection_count()
            logger.info(f"向量库重建完成，当前文档数量: {latest_count}")

    @staticmethod
    def _normalize_query(query: str) -> str:
        """
        对用户问题进行轻量规范化，统一一些常见别名
        
        处理步骤：
        1. 去除首尾空白
        2. 压缩连续空白为单个空格
        3. 转换为小写
        4. 替换常见别名（如"基站" -> "充电座"）
        
        Args:
            query: 用户原始问题
            
        Returns:
            str: 规范化后的问题
            
        Example:
            >>> RagSummarizeService._normalize_query("  扫拖一体  怎么   回基站  ")
            '扫拖一体机器人 怎么 回充'
        """
        normalized = re.sub(r"\s+", " ", query.strip().lower())
        
        # 常见别名替换表
        replacements = {
            "扫拖一体": "扫拖一体机器人",
            "回充座": "充电座",
            "基站": "充电座",
            "回基站": "回充",
        }
        
        # 逐个替换别名
        for source, target in replacements.items():
            normalized = normalized.replace(source, target)
        
        return normalized

    def _expand_query(self, query: str) -> str:
        """
        把口语化问题扩展成更适合检索的表达
        
        扩展策略：
        1. 先对问题进行规范化处理
        2. 查找问题中是否包含同义词映射表中的口语词
        3. 如果找到，附加对应的专业术语到查询中
        
        Args:
            query: 用户原始问题
            
        Returns:
            str: 扩展后的查询字符串
            
        Example:
            >>> rag = RagSummarizeService()
            >>> rag._expand_query("扫地机器人迷路了")
            '扫地机器人迷路了 定位异常 建图异常 导航异常'
            
        Note:
            - 扩展后的查询会同时匹配口语词和专业术语
            - 提升检索召回率，避免因表述差异导致漏检
        """
        normalized = self._normalize_query(query)
        expansions = []
        
        # 查找同义词映射
        for phrase, candidates in self.synonym_map.items():
            if phrase in normalized:
                expansions.extend(candidates)
        
        # 如果有扩展词，附加到原查询后
        if expansions:
            normalized = f"{normalized} {' '.join(expansions)}"
        
        return normalized

    def _query_terms(self, query: str) -> set[str]:
        """
        提取检索关键词，供后续重排计算覆盖率
        
        提取规则：
        1. 先对查询进行扩展
        2. 使用正则提取中文词汇（2个字符以上）和英文数字组合
        3. 过滤停用词
        
        Args:
            query: 用户原始问题
            
        Returns:
            set[str]: 关键词集合
            
        Example:
            >>> rag = RagSummarizeService()
            >>> rag._query_terms("扫地机器人迷路怎么办")
            {'扫地', '机器人', '迷路', '怎么办'}
        """
        expanded = self._expand_query(query)
        terms = set()
        
        # 提取中文词汇（2字符以上）和英文数字组合
        for term in re.findall(r"[\u4e00-\u9fff]{2,}|[a-z0-9]+", expanded):
            if term not in self.stopwords:
                terms.add(term)
        
        return terms

    @staticmethod
    def _document_terms(content: str) -> set[str]:
        """
        把文档内容切成词项集合，便于和query做简单交集比较
        
        Args:
            content: 文档内容字符串
            
        Returns:
            set[str]: 文档词项集合
            
        Note:
            - 提取规则与 _query_terms 一致
            - 用于计算查询词和文档词的交集
        """
        return set(re.findall(r"[\u4e00-\u9fff]{2,}|[a-z0-9]+", content.lower()))

    def _rerank_score(self, query_terms: set[str], content: str, relevance_score: float) -> float:
        """
        组合向量分数和关键词覆盖率，计算重排分数
        
        这不是完整的reranker，而是一个成本很低的启发式重排，
        用来避免"向量相似但关键词没对上"的片段排得过高。
        
        计算公式：
            rerank_score = relevance_score * 0.7 + coverage * 0.3
        
        Args:
            query_terms: 查询关键词集合
            content: 文档内容
            relevance_score: 向量相似度分数（0-1）
            
        Returns:
            float: 重排后的综合分数（0-1）
            
        Example:
            >>> rag = RagSummarizeService()
            >>> score = rag._rerank_score({'迷路', '导航'}, '导航异常...', 0.85)
            >>> print(score)  # 约 0.895（假设覆盖率为1.0）
            
        Note:
            - 向量相似度权重：70%
            - 关键词覆盖率权重：30%
            - 覆盖率 = 交集词数 / 查询词总数
        """
        doc_terms = self._document_terms(content)
        overlap = len(query_terms & doc_terms)  # 计算交集
        coverage = overlap / max(len(query_terms), 1)  # 计算覆盖率
        return relevance_score * 0.7 + coverage * 0.3  # 加权求和

    def retriever_docs(self, query):
        """
        执行检索主流程：查询扩展 -> 候选召回 -> 轻量重排 -> 截断返回
        
        完整流程：
        1. 确保向量库就绪
        2. 扩展查询（添加同义词）
        3. 提取查询关键词
        4. 从向量库召回候选文档（candidate_k个）
        5. 过滤低相关性文档
        6. 计算重排分数并排序
        7. 截取前top_k个文档返回
        
        Args:
            query: 用户原始问题
            
        Returns:
            list[Document]: 检索到的文档列表（按重排分数降序）
            
        Example:
            >>> rag = RagSummarizeService()
            >>> docs = rag.retriever_docs("扫地机器人迷路怎么办")
            >>> print(len(docs))  # top_k 个文档
            >>> for doc in docs:
            ...     print(doc.page_content[:50])
            ...     print(doc.metadata['rerank_score'])
            
        Note:
            - 如果检测到索引损坏，会自动触发重建并重试
            - 重排分数存储在 doc.metadata['rerank_score']
            - 原始向量分数存储在 doc.metadata['relevance_score']
        """
        # 第1步：确保向量库就绪
        self._ensure_collection_ready()
        
        # 第2步：扩展查询
        expanded_query = self._expand_query(query)
        
        # 第3步：提取查询关键词
        query_terms = self._query_terms(query)
        
        # 第4步：从向量库召回候选文档
        try:
            candidates = self.vector_store.vector_store.similarity_search_with_relevance_scores(
                expanded_query,
                k=self.candidate_k,
            )
        except Exception as e:
            logger.error(f"向量检索失败: {str(e)}", exc_info=True)
            
            # 如果是索引损坏错误，尝试重建向量库
            if self._is_corrupted_index_error(e):
                try:
                    self._repair_vector_store()
                    candidates = self.vector_store.vector_store.similarity_search_with_relevance_scores(
                        expanded_query,
                        k=self.candidate_k,
                    )
                except Exception as repair_error:
                    logger.error(f"重建后检索仍失败: {str(repair_error)}", exc_info=True)
                    return []
            else:
                return []

        # 第5步：重排候选文档
        scored_docs = []
        for doc, relevance_score in candidates:
            # 过滤低相关性文档
            if relevance_score < self.min_relevance_score:
                continue
            
            # 计算重排分数
            rerank_score = self._rerank_score(query_terms, doc.page_content, relevance_score)
            
            # 保存分数到metadata
            doc.metadata["relevance_score"] = round(float(relevance_score), 4)
            doc.metadata["rerank_score"] = round(float(rerank_score), 4)
            
            scored_docs.append((doc, rerank_score))

        # 第6步：按重排分数降序排序
        scored_docs.sort(key=lambda item: item[1], reverse=True)
        
        # 第7步：截取前top_k个文档
        docs = [doc for doc, _ in scored_docs[: self.top_k]]
        
        logger.info(
            f"RAG检索完成，原始query={query}，扩展query={expanded_query}，候选数={len(candidates)}，入选数={len(docs)}"
        )
        return docs

    @staticmethod
    def _format_references(docs) -> str:
        """
        把命中的来源整理成回答尾部可展示的引用列表
        
        Args:
            docs: 检索到的文档列表
            
        Returns:
            str: 格式化的引用列表字符串
            
        Example:
            输出格式：
            ```
            参考来源：
            - faq.txt 第5页
            - manual.pdf 第12页
            ```
            
        Note:
            - 自动去重（相同来源只显示一次）
            - 如果有页码信息会一并展示
        """
        references = []
        seen = set()
        
        for doc in docs:
            source = doc.metadata.get("source", "未知来源")
            page = doc.metadata.get("page")
            
            # 格式化引用字符串
            ref = f"{source} 第{page + 1}页" if isinstance(page, int) else source
            
            # 去重
            if ref not in seen:
                seen.add(ref)
                references.append(ref)
        
        if not references:
            return ""
        
        return "\n参考来源：\n- " + "\n- ".join(references)

    def rag_summarize(self, query):
        """
        对外暴露的RAG总入口，返回"总结结果 + 引用来源"
        
        完整流程：
        1. 检索相关文档（retriever_docs）
        2. 格式化上下文（添加来源标注）
        3. 调用LLM生成总结
        4. 附加引用来源
        
        Args:
            query: 用户问题
            
        Returns:
            str: LLM生成的答案（含引用来源）
            
        Example:
            >>> rag = RagSummarizeService()
            >>> answer = rag.rag_summarize("扫地机器人迷路怎么办？")
            >>> print(answer)
            "当扫地机器人出现迷路问题时...\n\n参考来源：\n- faq.txt 第5页"
            
        Note:
            - 如果检索失败，返回友好错误提示
            - 如果未检索到相关文档，返回提示信息
            - 每个参考资料都会标注来源、页码和切片索引
        """
        try:
            # 第1步：检索相关文档
            context_docs = self.retriever_docs(query)
        except Exception as e:
            logger.error(f"RAG检索流程异常: {str(e)}", exc_info=True)
            return "知识库检索暂时不可用，请稍后重试。"

        # 第2步：检查是否有检索结果
        if not context_docs:
            return "未检索到相关参考资料。"

        # 第3步：格式化上下文（添加来源标注）
        context_parts = []
        for counter, doc in enumerate(context_docs, start=1):
            source = doc.metadata.get("source", "未知来源")
            page = doc.metadata.get("page")
            chunk_index = doc.metadata.get("chunk_index")
            
            # 构建位置信息
            location_parts = [f"来源={source}"]
            if page is not None:
                location_parts.append(f"页码={page}")
            if chunk_index is not None:
                location_parts.append(f"切片={chunk_index}")
            
            # 格式化参考资料
            context_parts.append(
                f"[参考资料{counter}] {' | '.join(location_parts)}\n{doc.page_content.strip()}"
            )
        
        # 拼接所有参考资料
        context = "\n\n".join(context_parts)
        
        # 第4步：调用LLM生成总结
        try:
            answer = self.chain.invoke(
                {
                    "input": query,
                    "context": context,
                }
            )
            # 附加引用来源
            return answer.strip() + self._format_references(context_docs)
        except Exception as e:
            logger.error(f"RAG总结失败: {str(e)}", exc_info=True)
            return "知识总结暂时不可用，请稍后重试。"


if __name__ == '__main__':
    # 测试RAG服务
    rag = RagSummarizeService()
    
    # 测试问题
    test_queries = [
        "小户型适合什么扫地机器人",
        "扫地机器人迷路怎么办",
        "回不了充怎么处理",
    ]
    
    for query in test_queries:
        print("=" * 60)
        print(f"问题: {query}")
        print("=" * 60)
        answer = rag.rag_summarize(query)
        print(answer)
        print("\n")
