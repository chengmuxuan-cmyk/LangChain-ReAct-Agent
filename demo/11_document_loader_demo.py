"""
LangChain 文档加载器（Document Loader）完整示例

学习目标：
1. 掌握各种文档加载器的使用方法（Text、CSV、JSON、PDF）
2. 理解 load() 和 lazy_load() 的区别
3. 学习文本分割器（TextSplitter）的配置和使用
4. 了解 Document 对象的结构（page_content 和 metadata）

应用场景：
- RAG（检索增强生成）系统中的文档预处理
- 从不同格式文件中提取文本内容
- 大文档的分块处理，适配 LLM 的上下文窗口限制
"""

from langchain_community.document_loaders import TextLoader, CSVLoader, JSONLoader, PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pathlib import Path

DEMO_DIR = Path(__file__).resolve().parent
DATA_DIR = DEMO_DIR / "data"

# ==================== 第一部分：文本文件加载与分割 ====================
print("=" * 80)
print("第一部分：文本文件加载与分割")
print("=" * 80)

# 1. 创建文本加载器
# TextLoader 用于加载纯文本文件（.txt, .md 等）
text_loader = TextLoader(
    file_path=str(DATA_DIR / "sample.txt"),  # 文件路径
    encoding="utf-8"  # 指定编码，中文文件必须使用 utf-8
)

# 2. 创建递归字符文本分割器
# RecursiveCharacterTextSplitter 是 LangChain 中最常用的分割器
# 它会按照优先级依次尝试不同的分隔符进行分割
splitter = RecursiveCharacterTextSplitter(
    chunk_size=500,  # 每个片段的最大字符数（包括重叠部分）
    chunk_overlap=100,  # 片段之间的重叠字符数，保证上下文连续性
    separators=["\n\n", "\n", "。", "！", "？", "；", "，", ""],  # 分隔符列表，优先级从高到低
    # 分割策略说明：
    # 1. 先尝试在段落边界 \n\n 处分割
    # 2. 如果片段仍太大，再在行边界 \n 处分割
    # 3. 如果还不够小，在中文标点处分割
    # 4. 最后手段：在任意位置强制分割（空字符串 ""）
    length_function=len  # 计算长度的函数，默认就是 len
)

# 3. 加载文本文件
# load() 方法一次性加载所有文档，返回 Document 对象列表
docs = text_loader.load()
print(f"✓ 成功加载 {len(docs)} 个原始文档")

# 4. 分割文档
# split_documents() 将原始文档分割成更小的片段
documents = splitter.split_documents(docs)
print(f"✓ 分割后得到 {len(documents)} 个文档段落\n")

# 5. 详细显示分割结果
print("\n" + "=" * 80)
print("分割结果详情")
print("=" * 80)

for i, doc in enumerate(documents, 1):  # enumerate 自动计数，从1开始
    print(f"\n{'='*80}")
    print(f"📄 文档段落 {i}:")
    print(f"   字符数: {len(doc.page_content)}")
    print(f"   内容预览:")
    print(f"   {doc.page_content[:200]}...")  # 只显示前200个字符
    print(f"   元数据: {doc.metadata}")
    
    # 检查与前一个文档的重叠部分（验证 chunk_overlap 是否生效）
    if i > 1:
        prev_doc = documents[i-2]  # 上一个文档（索引从0开始，所以是 i-2）
        
        # 获取前一个文档的末尾50个字符和当前文档的开头50个字符
        prev_end = prev_doc.page_content[-50:] if len(prev_doc.page_content) >= 50 else prev_doc.page_content
        curr_start = doc.page_content[:50] if len(doc.page_content) >= 50 else doc.page_content
        
        print(f"\n   [重叠检查]")
        print(f"   上一段末尾: ...{prev_end}")
        print(f"   当前段开头: {curr_start}...")
        
        # 检查是否有重叠
        if prev_end in doc.page_content or curr_start in prev_doc.page_content:
            print(f"   ✅ 存在重叠内容（chunk_overlap={splitter.chunk_overlap} 生效）")
        else:
            print(f"   ⚠️ 无明显重叠（可能因为分隔符位置导致自然断点）")

print(f"\n{'='*80}")
print(f"📊 统计：总计 {len(documents)} 个文档段落")
print(f"{'='*80}\n")


# ==================== 第二部分：CSV 文件加载 ====================
print("\n" + "=" * 80)
print("第二部分：CSV 文件加载")
print("=" * 80)

# 1. 创建 CSV 加载器
# CSVLoader 用于加载 CSV 格式的表格数据
CSVloader = CSVLoader(
    file_path=str(DATA_DIR / "sample.csv"),  # CSV 文件路径
    encoding="utf-8",  # 编码格式
    csv_args={
        "delimiter": ",",  # 分隔符，CSV 通常用逗号
        "quotechar": '"',  # 引用字符，用于处理包含分隔符的字段
        # 其他常用参数：
        # "fieldnames": ["id", "name", "age"],  # 自定义列名（如果CSV没有表头）
    }
)

# 2. 方式1：使用 load() 方法一次性加载所有文档
print("\n" + "-" * 80)
print("方式1：使用 load() 方法（一次性加载到内存）")
print("-" * 80)
csv_documents = CSVloader.load()  # 注意：这里用新变量名，避免覆盖前面的 documents
print(f"✓ 成功加载 {len(csv_documents)} 个文档\n")

# 显示前3个文档
for i, doc in enumerate(csv_documents[:3], 1):  # [:3] 切片取前3个
    print(f"📄 文档 {i}:")
    print(f"   类型: {type(doc)}")  # <class 'langchain_core.documents.base.Document'>
    print(f"   内容预览: {doc.page_content[:200]}...")
    print(f"   元数据: {doc.metadata}")  # 包含行号、源文件等信息
    print("-" * 80)

# 3. 方式2：使用 lazy_load() 方法流式加载（适合大文件）
print("\n" + "-" * 80)
print("方式2：使用 lazy_load() 方法（流式加载，节省内存）")
print("-" * 80)

count = 0
for doc in CSVloader.lazy_load():  # 返回生成器，逐行加载，不占用大量内存
    count += 1
    if count <= 3:  # 只显示前3个
        print(f"📄 文档 {count}:")
        print(f"   类型: {type(doc)}")
        print(f"   内容预览: {doc.page_content[:200]}...")
        print(f"   元数据: {doc.metadata}")
        print("-" * 80)

print(f"\n✅ 总共流式加载了 {count} 个文档")

# 💡 load() vs lazy_load() 对比：
# - load(): 一次性加载所有文档到内存，返回 List[Document]
#   优点：可以随机访问、多次遍历
#   缺点：大文件会占用大量内存
# 
# - lazy_load(): 流式加载，返回 Generator[Document]
#   优点：内存效率高，适合GB级大文件
#   缺点：只能遍历一次，不能回溯


# ==================== 第三部分：JSON 文件加载 ====================
print("\n" + "=" * 80)
print("第三部分：JSON 文件加载")
print("=" * 80)

# 1. 创建 JSON 加载器
# JSONLoader 使用 jq 表达式从 JSON 中提取特定字段
JSONLoader = JSONLoader(
    file_path=str(DATA_DIR / "sample.json"),  # JSON 文件路径
    jq_schema=".hobby.[]",  # jq 表达式：提取 hobby 数组中的所有元素
    # jq 表达式语法说明：
    # "."         - 根节点
    # ".name"     - 提取 name 字段
    # ".hobby[]"  - 提取 hobby 数组的所有元素
    # ".users[].name" - 提取 users 数组中每个元素的 name 字段
    
    text_content=False,  # 是否将整个 JSON 作为文本
    # False: 根据 jq_schema 提取指定字段作为 page_content（推荐）
    # True: 将整个 JSON 对象转换为字符串作为 page_content
    
    # json_lines=False,  # 是否为 JSON Lines 格式（每行一个 JSON 对象）
    # False: 标准 JSON 格式（整个文件是一个 JSON 对象/数组）
    # True: JSON Lines 格式（.jsonl 文件，每行独立）
)

# 2. 加载 JSON 文档
print("\n正在加载 JSON 文档...")
json_documents = JSONLoader.load()
print(f"✓ 成功加载 {len(json_documents)} 个 JSON 文档\n")

# 显示所有文档
for i, doc in enumerate(json_documents, 1):  # 修复：使用 enumerate 自动计数
    print(f"📄 JSON 文档 {i}:")
    print(f"   类型: {type(doc)}")
    print(f"   内容: {doc.page_content}")  # JSON 内容通常较短，全部显示
    print(f"   元数据: {doc.metadata}")  # 包含源文件、jq 表达式等信息
    print("-" * 80)


# ==================== 第四部分：PDF 文件加载 ====================
print("\n" + "=" * 80)
print("第四部分：PDF 文件加载")
print("=" * 80)

# 1. 创建 PDF 加载器
# PyPDFLoader 使用 PyPDF2 库解析 PDF 文件
pdf_loader = PyPDFLoader(
    file_path=str(DATA_DIR / "sample.pdf"),  # PDF 文件路径
    mode="single"  # 加载模式
    # "single": 整个 PDF 作为一个文档（默认）
    # "pages": 每页作为独立的文档（适合需要按页处理的场景）
)

# 2. 加载 PDF 文档
print("\n正在加载 PDF 文档...")

# 使用手动计数方式遍历（演示另一种计数方法）
i = 0
for doc in pdf_loader.lazy_load():  # 流式加载 PDF 页面
    i += 1  # 手动递增计数器（Python 中没有 i++ 语法）
    
    print(f"\n📄 PDF 文档 {i}:")
    print(f"   类型: {type(doc)}")
    print(f"   内容预览: {doc.page_content[:200]}...")  # 只显示前200个字符
    print(f"   元数据: {doc.metadata}")  # 包含页码、源文件等信息
    print("-" * 80)
    
    # 可选：限制显示页数，避免输出过多
    if i >= 3:
        print(f"\n⚠️ 仅显示前3页，实际共加载了更多页面...")
        break

print(f"\n✅ PDF 加载完成，共 {i} 页")

# 💡 提示：如果需要提取所有页面，可以这样：
# all_pdf_docs = pdf_loader.load()  # 一次性加载所有页面
# print(f"总共 {len(all_pdf_docs)} 页")


# ==================== 总结 ====================
print("\n" + "=" * 80)
print("📚 学习总结")
print("=" * 80)
print("""
核心知识点：

1. Document 对象结构：
   - page_content: str - 文档的文本内容
   - metadata: dict - 元数据（来源、页码、行号等）

2. 加载方法对比：
   - load(): 一次性加载，返回 List[Document]
   - lazy_load(): 流式加载，返回 Generator[Document]

3. 常见文档加载器：
   - TextLoader: 纯文本文件 (.txt, .md)
   - CSVLoader: CSV 表格数据
   - JSONLoader: JSON 数据（支持 jq 表达式提取）
   - PyPDFLoader: PDF 文档
   - 还有：UnstructuredPDFLoader, Docx2txtLoader, WebBaseLoader 等

4. 文本分割器：
   - RecursiveCharacterTextSplitter: 递归字符分割（最常用）
   - 关键参数：chunk_size（片段大小）、chunk_overlap（重叠长度）
   - separators: 分隔符优先级列表

5. 最佳实践：
   - 小文件用 load()，大文件用 lazy_load()
   - 根据文档类型选择合适的加载器
   - 调整 chunk_size 适配 LLM 的上下文窗口
   - 设置合理的 chunk_overlap 保持上下文连续性
""")
print("=" * 80)
