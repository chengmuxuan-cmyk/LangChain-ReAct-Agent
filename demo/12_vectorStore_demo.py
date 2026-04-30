"""
LangChain 向量存储（Vector Store）完整示例

学习目标：
1. 掌握向量存储的基本概念和使用方法
2. 学习 InMemoryVectorStore（内存向量存储）的使用
3. 了解 ChromaDB（持久化向量数据库）的使用
4. 理解文档向量化、存储和检索的完整流程
5. 掌握语义搜索的方法

应用场景：
- RAG（检索增强生成）系统的知识库构建
- 语义搜索引擎
- 相似文档/内容检索
- 问答系统的基础设施

核心概念：
- Embeddings: 将文本转换为向量（数值表示）
- Vector Store: 存储和索引这些向量
- Similarity Search: 通过向量相似度查找相关文档

⚠️ 注意：本示例默认使用阿里云 DashScope API，需要网络连接和有效的 API Key
   如果网络有问题，可以改用本地 HuggingFace 模型（见下方注释）
"""

from langchain_core.vectorstores import InMemoryVectorStore
from langchain_chroma import Chroma  # ChromaDB 向量存储
from langchain_community.document_loaders import CSVLoader
from langchain_community.embeddings import DashScopeEmbeddings
# from langchain_community.embeddings import HuggingFaceEmbeddings  # 本地模型（可选）
from dotenv import load_dotenv  # 用于加载 .env 文件
import os
import shutil

DEMO_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(DEMO_DIR, "data")
CHROMA_DB_PATH = os.path.join(DEMO_DIR, "chroma_db")

# 加载 .env 文件中的环境变量
load_dotenv()

def method_embeddings():
    """
    创建 Embeddings 模型实例
    
    Returns:
        DashScopeEmbeddings: 阿里云通义千问的文本嵌入模型
        
    💡 备选方案：如果网络有问题，可以改用本地模型
       from langchain_community.embeddings import HuggingFaceEmbeddings
       return HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
    """
    # 初始化 Embeddings 模型（使用阿里云 DashScope）
    embeddingsModel = DashScopeEmbeddings(
        model=os.getenv("DASHSCOPE_MODEL"),  # text-embedding-v2
        dashscope_api_key=os.getenv("DASHSCOPE_API_KEY")
    )
    return embeddingsModel


# ==================== 第一部分：InMemoryVectorStore（内存向量存储）====================
print("=" * 80)
print("第一部分：InMemoryVectorStore（内存向量存储）")
print("=" * 80)
print("特点：轻量级、快速，但重启后数据丢失\n")

# 1. 创建内存向量存储
vector_store = InMemoryVectorStore(
    embedding=method_embeddings()  # 传入 embeddings 模型
)

# 2. 加载 CSV 文档
CSVloader = CSVLoader(
    file_path=os.path.join(DATA_DIR, "sample.csv"),
    encoding="utf-8",
    source_column="point_Id"  # 指定哪一列作为文档来源标识 source_column 不影响读取哪些列，它只决定：用哪一列的值来填充 metadata 中的 source 字段。
)

csv_documents = CSVloader.load() 
print(f"✓ 成功加载 {len(csv_documents)} 个 CSV 文档")

# 3. 将文档添加到向量存储
# add_documents 会自动将文档内容转换为向量并存储
vector_store.add_documents(
    documents=csv_documents,  # 文档列表
    ids=["doc_" + str(i) for i in range(1, len(csv_documents) + 1)]  # 自定义文档 ID
)
print(f"✓ 成功将 {len(csv_documents)} 个文档添加到向量存储\n")

# 4. 删除指定文档
vector_store.delete(ids=["doc_1"])  # 删除 ID 为 "doc_1" 的文档
print("✓ 已删除文档 doc_1\n")

# 5. 语义搜索（Similarity Search）
# 根据查询文本的语义相似度，返回最相关的 k 个文档
print("执行语义搜索：查询 '07_Mode'")
result = vector_store.similarity_search(
    "07_Mode",  # 查询内容
    k=3  # 返回最相似的 3 个文档
)

print(f"\n找到 {len(result)} 个相关文档：")
for i, doc in enumerate(result, 1):
    print(f"\n{i}. 文档 ID: {doc.metadata.get('source', 'N/A')}")
    print(f"   内容预览: {doc.page_content[:150]}...")
    print(f"   相似度分数: {doc.metadata.get('score', 'N/A')}")

print("\n" + "=" * 80 + "\n")


# ==================== 第二部分：ChromaDB（持久化向量数据库）====================
print("\n" + "=" * 80)
print("第二部分：ChromaDB（持久化向量数据库）")
print("=" * 80)
print("特点：支持持久化存储、可重启后继续使用、适合生产环境\n")

# 1. 设置 ChromaDB 持久化目录
# 如果目录已存在，先删除（演示用，生产环境应保留）
if os.path.exists(CHROMA_DB_PATH):
    shutil.rmtree(CHROMA_DB_PATH)
    print(f"✓ 清理旧的 ChromaDB 目录: {CHROMA_DB_PATH}")

try:
    # 2. 从文档创建 ChromaDB 向量存储
    # from_documents 会一次性完成：文档加载 → 向量化 → 存储
    print("正在向量化文档并存储到 ChromaDB...")
    print(f"文档数量: {len(csv_documents)}")
    
    chroma_store = Chroma.from_documents(
        documents=csv_documents,  # 文档列表
        embedding=method_embeddings(),  # embeddings 模型
        persist_directory=CHROMA_DB_PATH  # 持久化存储路径
    )
    print(f"✓ 成功创建 ChromaDB 向量存储")
    print(f"✓ 数据已持久化到: {CHROMA_DB_PATH}\n")

    # 3. 语义搜索
    print("执行语义搜索：查询 '07_Mode'")
    chroma_result = chroma_store.similarity_search(
        "07_Mode",  # 查询内容
        k=3  # 返回最相似的 3 个文档
    )

   

    print(f"\n找到 {len(chroma_result)} 个相关文档：")
    for i, doc in enumerate(chroma_result, 1):
        print(f"\n{i}. 文档来源: {doc.metadata.get('source', 'N/A')}")
        print(f"   内容预览: {doc.page_content[:150]}...")

    # 4. 带分数的相似度搜索（返回相似度得分）
    print("\n" + "-" * 80)
    print("执行带分数的语义搜索")
    print("-" * 80)

    chroma_result_with_scores = chroma_store.similarity_search_with_score(
        "07_Mode",
        k=3
    )

    print(f"\n找到 {len(chroma_result_with_scores)} 个相关文档（含相似度分数）：")
    for i, (doc, score) in enumerate(chroma_result_with_scores, 1):
        # 注意：ChromaDB 的分数是距离值，越小越相似
        print(f"\n{i}. 相似度分数: {score:.4f}（越小越相似）")
        print(f"   文档来源: {doc.metadata.get('source', 'N/A')}")
        print(f"   内容预览: {doc.page_content[:150]}...")

    # 5. 重新加载已持久化的 ChromaDB
    print("\n" + "-" * 80)
    print("重新加载已持久化的 ChromaDB")
    print("-" * 80)

    loaded_chroma = Chroma(
        persist_directory=CHROMA_DB_PATH,  # 指定持久化路径
        embedding_function=method_embeddings()  # 必须使用相同的 embeddings 模型
    )
    print(f"✓ 成功从磁盘加载 ChromaDB")

    # 验证加载的数据
    reloaded_result = loaded_chroma.similarity_search("07_Mode", k=2)
    print(f"✓ 验证：重新加载后可以正常搜索，找到 {len(reloaded_result)} 个文档\n")

except Exception as e:
    print(f"\n❌ ChromaDB 操作失败: {type(e).__name__}")
    print(f"错误信息: {str(e)}")
    print("\n💡 可能的原因：")
    print("   1. 网络连接问题，请检查网络")
    print("   2. DashScope API Key 无效或配额不足")
    print("   3. API 服务暂时不可用")
    print("\n⚠️ 跳过 ChromaDB 部分，继续查看总结...\n")

print("=" * 80)


# ==================== 第三部分：两种向量存储对比 ====================
print("\n" + "=" * 80)
print("📚 学习总结：InMemoryVectorStore vs ChromaDB")
print("=" * 80)
print("""
┌─────────────────┬──────────────────────┬──────────────────────┐
│     特性         │ InMemoryVectorStore  │      ChromaDB        │
├─────────────────┼──────────────────────┼──────────────────────┤
│ 存储位置         │ 内存                 │ 磁盘（持久化）        │
│ 重启后数据       │ ❌ 丢失              │ ✅ 保留               │
│ 性能             │ ⚡ 非常快            │ 🚀 快                │
│ 适用场景         │ 测试、小规模应用      │ 生产环境、大规模应用  │
│ 依赖安装         │ 无需额外安装          │ uv add chromadb      │
│ 数据规模         │ 受内存限制            │ 可处理百万级文档      │
│ 并发支持         │ ❌ 不支持            │ ✅ 支持               │
└─────────────────┴──────────────────────┴──────────────────────┘

常用向量数据库推荐：
1. ChromaDB - 轻量级、易用，适合中小项目
2. FAISS - Facebook 开发，性能极佳，适合大规模
3. Pinecone - 云服务，无需维护基础设施
4. Milvus - 开源、分布式，适合企业级应用
5. Weaviate - 支持混合搜索（向量+关键词）

最佳实践：
- 开发测试阶段：使用 InMemoryVectorStore
- 生产环境：使用 ChromaDB 或其他持久化方案
- 确保使用相同的 embeddings 模型进行存储和检索
- 合理设置 k 值，平衡召回率和精度
""")
print("=" * 80)
