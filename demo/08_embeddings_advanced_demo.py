"""
LangChain Embeddings 使用完整指南本文件是一个综合性的教程，演示如何在 LangChain 中使用 Embeddings（嵌入）技术。

什么是 Embeddings？
==================
Embeddings 是将文本转换为向量（数字数组）的技术。这些向量捕捉了文本的语义信息，
使得计算机可以理解和比较文本的含义。

主要应用场景：
1. 语义搜索：找到与查询最相关的文档
2. 文本相似度计算：判断两段文本是否表达相似的意思
3. RAG（检索增强生成）：从知识库中检索相关信息来增强 AI 回答
4. 聚类分析：将相似的文本分组在一起
5. 推荐系统：基于内容相似性推荐相关内容

技术原理：
==========
- 输入：文本字符串（如 "人工智能是未来的发展方向"）
- 输出：向量数组（如 [0.1, -0.5, 0.8, ...]，通常有 768、1536 或更多维度）
- 特性：语义相似的文本会产生相似的向量（向量距离近）

常用模型：
==========
- OpenAI: text-embedding-3-small（推荐，性价比高）、text-embedding-3-large（高精度）
- Azure OpenAI: 与 OpenAI 相同的模型
- 本地部署: Ollama、HuggingFace Transformers
- 其他云服务: Cohere、Google Vertex AI、阿里云 DashScope
"""

# 从 dotenv 导入环境变量加载工具
from dotenv import load_dotenv

# 导入操作系统模块，用于读取环境变量
import os

# 从 langchain_openai 导入 OpenAIEmbeddings
# 这是 LangChain 提供的 OpenAI Embeddings 封装类
# ⚠️ 注意：只有使用 OpenAI 或兼容 OpenAI API 的服务时才用这个
# 如果使用阿里云 DashScope，应该用: from langchain_community.embeddings import DashScopeEmbeddings
from langchain_openai import OpenAIEmbeddings

# 导入 numpy 用于数值计算（如计算向量相似度）
import numpy as np

# ==================== 加载环境变量 ====================
# 加载 .env 文件中的环境变量（主要是 OPENAI_API_KEY）
load_dotenv()


def method_1_openai_embeddings():
    """
    方法1: 使用 OpenAI 官方 Embeddings
    
    这是最简单直接的 Embeddings 使用方式。
    需要确保在 .env 文件中设置了 OPENAI_API_KEY。
    
    优点：
    - 简单易用，几行代码即可
    - 模型质量高，语义理解准确
    - 支持多种模型尺寸，可根据需求选择
    
    缺点：
    - 需要付费（按 token 计费）
    - 需要网络连接
    - 数据会发送到 OpenAI 服务器
    """
    print("="*80)
    print("方法1: OpenAI 官方 Embeddings")
    print("="*80)
    
    # 初始化 OpenAI Embeddings 模型
    # model 参数指定使用的模型版本：
    # - "text-embedding-3-small": 推荐，1536 维，性价比高（$0.02/1M tokens）
    # - "text-embedding-3-large": 更高精度，3072 维（$0.13/1M tokens）
    # - "text-embedding-ada-002": 旧版本，1536 维，已不推荐
    embeddings = OpenAIEmbeddings(
        model="text-embedding-3-small",  # 推荐使用 small 版本
        # model="text-embedding-3-large",  # 如果需要更高精度，取消注释
        # model="text-embedding-ada-002",  # 旧版本，已不推荐
    )
    
    # 准备要转换的文本
    text = "人工智能是未来的发展方向"
    
    # embed_query() 方法将单个文本转换为向量
    # 返回的是一个浮点数列表，长度取决于模型（small 是 1536 维）
    embedding = embeddings.embed_query(text)
    
    # 打印结果信息
    print(f"文本: {text}")
    print(f"向量维度: {len(embedding)}")  # 应该是 1536
    print(f"前5个值: {[f'{v:.4f}' for v in embedding[:5]]}")  # 显示前5个值，保留4位小数
    print(f"✅ 成功！\n")
    
    # 返回 embeddings 对象，供后续使用
    return embeddings


def method_2_compatible_api():
    """
    方法2: 使用兼容 OpenAI API 的服务
    
    除了 OpenAI 官方 API，还有许多服务提供兼容 OpenAI 接口的 Embeddings：
    - Azure OpenAI: 微软的企业级服务
    - 本地部署: Ollama、HuggingFace、LocalAI
    - 其他云服务商
    
    使用方式与 OpenAI 类似，只需配置不同的 base_url 和 api_key。
    """
    print("="*80)
    print("方法2: 兼容 OpenAI API 的服务（如 Azure、本地部署等）")
    print("="*80)
    
    # 示例1: Azure OpenAI
    # Azure 需要额外的配置参数
    # embeddings = OpenAIEmbeddings(
    #     model="text-embedding-ada-002",
    #     openai_api_key=os.getenv("AZURE_OPENAI_API_KEY"),  # Azure 的 API Key
    #     openai_api_base=os.getenv("AZURE_OPENAI_ENDPOINT"),  # Azure 的端点
    #     openai_api_type="azure",  # 指定 API 类型为 Azure
    #     openai_api_version="2023-05-15"  # API 版本
    # )
    
    # 示例2: 本地 Ollama
    # Ollama 允许在本地运行开源模型，无需联网，保护隐私
    # from langchain_community.embeddings import OllamaEmbeddings
    # embeddings = OllamaEmbeddings(model="nomic-embed-text")
    
    # 示例3: 阿里云 DashScope（通义千问）
    # ⚠️ 注意：DashScope 不兼容 OpenAI API，需要使用专门的类
    # from langchain_community.embeddings import DashScopeEmbeddings
    # embeddings = DashScopeEmbeddings(
    #     model="text-embedding-v2",
    #     dashscope_api_key=os.getenv("DASHSCOPE_API_KEY")
    # )
    
    print("⚠️  注意: DeepSeek 目前可能不支持 embeddings API")
    print("建议使用以下替代方案:\n")
    print("1. OpenAI 官方 API (推荐)")
    print("   - 质量最高，文档完善")
    print("   - 价格: $0.02/1M tokens (small), $0.13/1M tokens (large)")
    print("\n2. Azure OpenAI")
    print("   - 企业级服务，符合合规要求")
    print("   - 需要 Azure 订阅")
    print("\n3. 本地部署: Ollama, HuggingFace")
    print("   - 完全免费，保护隐私")
    print("   - 需要足够的硬件资源（GPU 推荐）")
    print("\n4. 其他云服务: Cohere, Google Vertex AI")
    print("   - 各有特色，可根据需求选择\n")
    
    return None


def practical_example():
    """
    实际应用示例：构建简单的语义搜索引擎
    
    这个示例展示了 Embeddings 最经典的应用场景：语义搜索。
    与传统关键词搜索不同，语义搜索能理解文本的含义。
    
    例如：
    - 搜索 "想学编程"，能找到 "Python 是一种编程语言"
    - 即使没有共同的关键词，也能识别语义相关性
    
    这就是 RAG（检索增强生成）系统的核心原理！
    """
    print("="*80)
    print("实际应用：简单语义搜索引擎")
    print("="*80)
    
    # 准备文档库（这里使用模拟数据）
    # 在实际应用中，这些文档可能来自数据库、文件系统或网页
    documents = [
        "Python 是一种广泛使用的编程语言",
        "Java 适合企业级应用开发",
        "JavaScript 用于 Web 前端开发",
        "机器学习让计算机从数据中学习",
        "深度学习是机器学习的子领域"
    ]
    
    # 显示文档库内容
    print("\n文档库:")
    for i, doc in enumerate(documents, 1):
        print(f"{i}. {doc}")
    
    # 详细说明使用步骤
    print("\n使用步骤:")
    print("1. 初始化 Embeddings 模型")
    print("   embeddings = OpenAIEmbeddings(model='text-embedding-3-small')")
    print("\n2. 将文档转换为向量（批量处理）")
    print("   doc_embeddings = embeddings.embed_documents(documents)")
    print("   # 返回一个二维数组，每行是一个文档的向量")
    print("\n3. 将查询转换为向量")
    print("   query_embedding = embeddings.embed_query('我想学习编程')")
    print("   # 返回一个一维数组，表示查询的向量")
    print("\n4. 计算相似度并排序")
    print("   # 使用余弦相似度（Cosine Similarity）衡量向量之间的相似程度")
    print("   # 公式: similarity = dot(A, B) / (||A|| * ||B||)")
    print("   # 取值范围: -1 到 1，越接近 1 表示越相似")
    print("   similarities = [cosine_similarity(query_emb, doc_emb) for doc_emb in doc_embeddings]")
    print("\n5. 返回最相关的文档")
    print("   # 按相似度从高到低排序，取前 N 个结果")
    print("   top_docs = sorted(zip(documents, similarities), key=lambda x: x[1], reverse=True)")
    print("   for doc, sim in top_docs[:3]:")
    print("       print(f'相似度 {sim:.4f}: {doc}')")
    
    print("\n✅ 这就是 RAG 系统的核心原理！")
    print("   RAG = Retrieval（检索） + Augmented（增强） + Generation（生成）")
    print("   通过检索相关文档，增强 AI 的回答能力\n")


def integration_with_agent():
    """
    与 LangChain Agent 集成示例
    
    展示如何在实际的 LangChain 应用中使用 Embeddings，
    特别是与向量数据库结合实现 RAG 功能。
    """
    print("="*80)
    print("与 LangChain Agent 集成")
    print("="*80)
    
    # 展示完整的 RAG 实现代码
    print("""
# 在 Agent 中使用 Embeddings 的典型场景：RAG（检索增强生成）

# ===== 第一步：安装必要的依赖 =====
# pip install langchain langchain-openai faiss-cpu

# ===== 第二步：导入所需模块 =====
from langchain.vectorstores import FAISS
from langchain.chains import RetrievalQA
from langchain_openai import OpenAIEmbeddings, ChatOpenAI

# ===== 第三步：准备文档数据 =====
documents = [
    "Python 是一种广泛使用的编程语言，适合初学者",
    "Java 是一种面向对象的编程语言，适合企业级应用",
    "JavaScript 主要用于 Web 前端开发",
    "机器学习是人工智能的一个分支",
    "深度学习使用神经网络进行模式识别"
]

# ===== 第四步：创建向量存储 =====
# 1. 初始化 Embeddings 模型
embeddings = OpenAIEmbeddings(model='text-embedding-3-small')

# 2. 从文本创建向量存储
# FAISS 是 Facebook 开发的向量相似度搜索引擎
# from_texts 方法会自动将文档转换为向量并建立索引
vectorstore = FAISS.from_texts(documents, embeddings)

# ===== 第五步：创建检索器 =====
# retriever 负责从向量存储中检索与查询最相关的文档
# search_kwargs 可以配置检索参数，如 k=2 表示返回最相关的2个文档
retriever = vectorstore.as_retriever(search_kwargs={"k": 2})

# ===== 第六步：创建 QA 链 =====
# RetrievalQA 是一个预定义的链，整合了检索和问答功能
# 1. 先用 retriever 检索相关文档
# 2. 再将文档和问题一起发送给 LLM 生成答案
model = ChatOpenAI(model="gpt-3.5-turbo")
qa_chain = RetrievalQA.from_chain_type(
    llm=model,              # 语言模型
    retriever=retriever,    # 检索器
    chain_type="stuff"      # 链类型：将所有文档拼接后发送给模型
)

# ===== 第七步：使用 QA 链回答问题 =====
result = qa_chain.invoke({"query": "我想学习编程，应该从哪里开始？"})
print(result['result'])
# 输出可能包含 Python 相关的建议，因为检索到了相关文档

# ===== 进阶：保存和加载向量存储 =====
# 将向量存储保存到磁盘，避免每次都重新计算
vectorstore.save_local("faiss_index")

# 从磁盘加载向量存储
loaded_vectorstore = FAISS.load_local("faiss_index", embeddings)
    """)


if __name__ == "__main__":
    # 程序入口
    print("\n📚 LangChain Embeddings 使用指南\n")
    
    # 依次演示各种方法
    method_1_openai_embeddings()  # 方法1: OpenAI 官方 API
    method_2_compatible_api()     # 方法2: 兼容 API 的服务
    practical_example()           # 实际应用示例
    integration_with_agent()      # 与 Agent 集成示例
    
    # 显示更多学习资源
    print("\n" + "="*80)
    print("📖 更多信息请参考:")
    print("  - OpenAI Embeddings 官方文档: https://platform.openai.com/docs/guides/embeddings")
    print("  - LangChain Embeddings 文档: https://python.langchain.com/docs/integrations/text_embedding/")
    print("  - FAISS 向量数据库: https://faiss.ai/")
    print("  - RAG 完整教程: https://python.langchain.com/docs/tutorials/rag/")
    print("="*80)
