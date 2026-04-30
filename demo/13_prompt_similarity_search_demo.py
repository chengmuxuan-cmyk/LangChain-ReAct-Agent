"""
LangChain Prompt + 相似度搜索完整示例（RAG 基础）

📚 学习目标：
1. 掌握向量存储与语义搜索的结合使用
2. 学习如何构建 RAG（检索增强生成）系统
3. 理解从检索到生成的完整流程
4. 掌握 ChatPromptTemplate 的动态上下文注入
5. 理解 LCEL（LangChain Expression Language）链式调用的高级用法

🎯 应用场景：
- 智能问答系统
- 基于知识库的对话
- 文档检索与总结
- 企业知识管理系统

💡 核心概念：
- Embeddings: 将文本转换为向量，捕捉语义信息
- Vector Store: 存储和索引向量，支持快速相似度搜索
- Retriever: 检索器，封装向量存储的查询接口
- RAG (Retrieval-Augmented Generation): 检索增强生成，先检索相关知识再生成回答
- LCEL: LangChain 表达式语言，用于构建可组合的处理链

⚠️ 注意：本示例默认使用 DashScope API，需要有效的 API Key
   如果 API 欠费或网络有问题，可以切换为本地 HuggingFace 模型（见代码注释）
"""

from langchain.chat_models import init_chat_model
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_community.embeddings import HuggingFaceEmbeddings  # 本地 Embeddings 模型（推荐）
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_community.embeddings import DashScopeEmbeddings  # 阿里云通义千问 Embeddings（可选）
from langchain_core.runnables import RunnablePassthrough  # 用于传递输入数据
from langchain_core.documents import Document  # 文档类型定义
import os
from dotenv import load_dotenv

DEMO_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(DEMO_DIR, "data")

# 加载 .env 文件中的环境变量
load_dotenv()

# ==================== 1. 初始化 LLM（大语言模型）====================
# 💡 说明：这里使用 DeepSeek API，通过 OpenAI 兼容接口调用
#    也可以使用其他支持 OpenAI 格式的模型服务
chatmodel = init_chat_model(
    model=os.getenv("OPENAI_MODEL"),  # 模型名称，如 "deepseek-chat"
    model_provider="openai",  # 提供商标识
    base_url=os.getenv("OPENAI_BASE_URL"),  # API 基础 URL
    api_key=os.getenv("OPENAI_API_KEY")  # API 密钥
)

# ==================== 2. 初始化 Embeddings 模型 ====================
# 📌 Embeddings 模型的作用：
#    - 将文本转换为固定长度的向量（数值数组）
#    - 语义相似的文本会有相近的向量
#    - 用于后续的相似度计算和检索
#
# 🔧 两种选择：
#    方案A（推荐）: HuggingFace 本地模型
#      ✅ 优点：免费、离线可用、无需 API Key
#      ❌ 缺点：首次运行需下载模型（约 80MB）
#    
#    方案B: DashScope 云端模型
#      ✅ 优点：无需下载、速度快
#      ❌ 缺点：需要 API Key、可能欠费、依赖网络

print("正在加载 Embeddings 模型...")

# 方案A：使用本地 HuggingFace 模型（推荐用于学习和测试）
embeddingsModel = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2"  # 轻量级多语言模型
)

# 方案B：使用阿里云 DashScope 模型（需要有效 API Key）
# embeddingsModel = DashScopeEmbeddings(
#     model=os.getenv("DASHSCOPE_MODEL"),  # text-embedding-v2
#     dashscope_api_key=os.getenv("DASHSCOPE_API_KEY")
# )

print("✓ Embeddings 模型加载完成\n")

# ==================== 3. 创建提示模板 ====================
# 📝 ChatPromptTemplate 用于构建动态提示
#    {context}: 占位符，将被检索到的相关知识片段替换
#    {input}: 占位符，将被用户的实际问题替换
prompt = ChatPromptTemplate.from_messages([
    ("system", "以我提供的已知参考资料为主，简洁和专业的回答用户问题。参考资料: {context}。"),
    ("user", "用户提问: {input}")
])

# ==================== 4. 创建向量存储 ====================
# 💾 InMemoryVectorStore: 内存中的向量数据库
#    - 适合小规模数据和测试
#    - 程序重启后数据会丢失
#    - 生产环境建议使用 ChromaDB、FAISS 等持久化方案
vector_store = InMemoryVectorStore(
    embedding=embeddingsModel  # 传入 embeddings 模型，用于自动向量化
)

# ==================== 5. 准备知识库数据 ====================
# 📚 步骤说明：
#    1. 从文件加载原始文本
#    2. 将长文本分割为小片段（便于精确检索）
#    3. 将片段向量化并存储到向量数据库

print("正在加载知识库文件...")

# 导入文档加载器和文本分割器
from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

# 5.1 加载文本文件
text_loader = TextLoader(
    file_path=os.path.join(DATA_DIR, "knowledge_base.txt"),  # 知识库文件路径
    encoding="utf-8"  # 指定编码格式
)
docs = text_loader.load()  # 一次性加载所有文档
print(f"✓ 成功加载 {len(docs)} 个文档")

# 5.2 分割文档为更小的片段
# 📏 为什么要分割？
#    - 长文档包含多个主题，检索时可能不够精确
#    - 小片段更容易找到与问题相关的部分
#    - 减少 token 消耗，提高响应速度
splitter = RecursiveCharacterTextSplitter(
    chunk_size=300,  # 每个片段最大 300 字符
    chunk_overlap=50,  # 片段间重叠 50 字符，保持上下文连续性
    separators=["\n\n", "\n", "。", "！", "？", "；", "，", " ", ""]  # 分隔符优先级列表
)
documents = splitter.split_documents(docs)  # 执行分割
print(f"✓ 分割为 {len(documents)} 个知识片段\n")

# 5.3 提取文本内容并添加到向量存储
texts = [doc.page_content for doc in documents]  # 提取纯文本内容
print("正在向量化存储知识库数据...")
vector_store.add_texts(texts)  # 自动向量化并存储
print(f"✓ 已向量化存储 {len(texts)} 个知识片段\n")

# ==================== 6. 执行相似度搜索 ====================
# 🔍 相似度搜索的工作原理：
#    1. 将用户问题转换为向量
#    2. 计算问题向量与知识库中所有向量的余弦相似度
#    3. 返回最相似的 k 个文档片段

input_text = "怎么减肥？"  # 用户的问题

# ========== 方法一：手动检索 + 手动构建提示（已注释）==========
# print(f"用户提问: {input_text}")
# print("正在检索相关知识库...")
# 
# # 检索向量库，返回最相似的 k=3 个文档
# result = vector_store.similarity_search(input_text, k=3)
# 
# # 将检索结果合并为参考文本
# reference_text = ""
# for i, doc in enumerate(result, 1):
#     reference_text += f"{i}. {doc.page_content}\n"
#     print(f"  ✓ 检索到相关文档 {i}: {doc.page_content[:100]}...")
# 
# print(f"\n合并后的参考资料:\n{reference_text}\n")
# 
# # 构建简单的 RAG 链
# chain = prompt | chatmodel | StrOutputParser()
# response = chain.invoke({"context": reference_text, "input": input_text})

# ========== 方法二：使用 Retriever + LCEL 高级链（推荐）==========
# 🚀 这种方法的优势：
#    - 自动化检索流程，无需手动处理
#    - 代码更简洁、更易维护
#    - 充分利用 LCEL 的组合能力

# 6.1 将向量存储转换为检索器
# 📌 as_retriever() 返回一个 Runnable 对象，可以在 LCEL 链中使用
retriever = vector_store.as_retriever(search_kwargs={"k": 3})  # 返回最相似的3个片段

# 6.2 定义调试函数：打印完整的提示内容
# 💡 这个函数会在链执行时被调用，帮助理解数据流向
def print_prompt(full_prompt):
    """
    打印完整的提示内容（包含上下文和用户输入）
    
    Args:
        full_prompt: 完整的提示对象
        
    Returns:
        原样返回提示对象，保证链的正常执行
    """
    print(f"{full_prompt}")
    return full_prompt

# 6.3 定义文档格式化函数
# 📝 将检索到的 Document 对象列表转换为字符串格式
def format_documents(docs: list[Document]):
    """
    将检索到的文档列表格式化为字符串
    
    Args:
        docs: 检索到的 Document 对象列表
        
    Returns:
        格式化后的字符串，包含所有文档内容
    """
    if not docs:
        return "没有找到相关的参考资料。"
    else:
        formatted_str = "["
        for doc in docs:
            formatted_str += f"{doc.page_content}\n"
        formatted_str += "]"
        return formatted_str

# 6.4 构建 LCEL 链（核心部分）
# 🔗 LCEL 链的执行流程：
# 
# 输入: "怎么减肥？"
#   ↓
# {"input": RunnablePassthrough(), "context": retriever | format_documents}
#   ↓ 并行执行两个分支：
#   ├─ input 分支: 直接传递原始问题
#   └─ context 分支: 检索相关文档 → 格式化为字符串
#   ↓ 合并为字典: {"input": "怎么减肥？", "context": "[文档1\n文档2\n文档3\n]"}
#   ↓
# prompt: 填充模板变量
#   ↓ 输出: SystemMessage + HumanMessage
#   ↓
# print_prompt: 打印调试信息（不影响数据流）
#   ↓
# chatmodel: 调用 LLM 生成回答
#   ↓ 输出: AIMessage
#   ↓
# StrOutputParser: 提取消息内容
#   ↓ 输出: 纯文本字符串

chain = (
    {
        "input": RunnablePassthrough(),  # 直接传递用户输入
        "context": retriever | format_documents  # 检索并格式化相关知识
    } 
    | prompt  # 构建完整提示
    | print_prompt  # 调试：打印提示内容
    | chatmodel  # 调用大语言模型
    | StrOutputParser()  # 解析输出为字符串
)

'''
📖 LCEL 链条组件说明：

1. RunnablePassthrough(): 
   - 作用：原样传递输入数据
   - 场景：当需要将原始输入同时传递给多个下游组件时使用

2. retriever | format_documents:
   - retriever: 从向量存储中检索相关知识片段（返回 List[Document]）
   - format_documents: 将文档列表格式化为字符串
   - 组合效果：检索 → 格式化

3. prompt:
   - 接收字典: {"input": "...", "context": "..."}
   - 填充模板变量，生成消息列表

4. print_prompt:
   - 调试工具，打印中间结果
   - 必须返回输入值，否则会中断数据流

5. chatmodel:
   - 接收消息列表，调用 LLM 生成回答
   - 输出: AIMessage 对象

6. StrOutputParser:
   - 从 AIMessage 中提取 content 字段
   - 输出: 纯文本字符串
'''

# 6.5 执行链，获取最终回答
print("=" * 80)
print(f"用户提问: {input_text}")
print("=" * 80)
print("\n正在检索知识库并生成回答...\n")

response = chain.invoke(input_text)  # 传入用户问题，执行整个链

# 7. 输出结果
print(f"\n{'='*80}")
print(f"🤖 AI 回答:")
print(f"{'='*80}")
print(response)
print(f"{'='*80}")

'''
🎓 学习总结：

✅ 核心知识点：
1. Embeddings 模型：将文本转换为向量，捕捉语义信息
2. Vector Store：存储向量，支持快速相似度搜索
3. Retriever：封装检索逻辑，可在 LCEL 链中使用
4. RAG 架构：检索相关知识 → 注入提示 → 生成回答
5. LCEL 链：通过管道操作符 | 组合多个组件

✅ 两种实现方式对比：
┌──────────────┬─────────────────────┬──────────────────────┐
│     特性      │   方法一（手动）     │  方法二（LCEL 链）    │
├──────────────┼─────────────────────┼──────────────────────┤
│ 代码复杂度    │ 较高                │ 较低                 │
│ 灵活性       │ 高（可自定义每一步）  │ 中等（遵循链式结构）  │
│ 可维护性     │ 一般                │ 优秀                 │
│ 调试难度     │ 容易（每步可打印）    │ 需要调试函数          │
│ 适用场景     │ 学习理解原理         │ 实际项目开发          │
└──────────────┴─────────────────────┴──────────────────────┘

✅ 最佳实践：
1. 选择合适的 chunk_size：太小会丢失上下文，太大会降低检索精度
2. 设置合理的 k 值：通常 3-5 个相关片段即可
3. 使用 overlap 保持上下文连续性
4. 优先使用本地 Embeddings 模型进行测试和开发
5. 生产环境考虑使用持久化向量数据库（如 ChromaDB）

✅ 扩展方向：
1. 添加更多类型的知识库（PDF、网页、数据库等）
2. 实现多级检索策略（关键词 + 向量）
3. 添加重排序（Re-ranking）提升检索质量
4. 集成缓存机制减少重复计算
5. 监控和优化检索效果
'''
