"""
中央配置模块

📌 核心功能：
集中管理所有配置参数，避免硬编码

💡 为什么需要集中配置？
1. 便于统一修改（如调整分块大小）
2. 避免魔法数字（magic numbers）
3. 提高代码可读性
4. 方便不同环境使用不同配置

📁 目录结构：
rag/
├── settings.py          # 本文件：核心配置
├── chroma_db/           # 向量数据库
├── history/             # 会话历史
└── md5/                 # MD5 记录
"""
import os
from langchain_core.prompts import MessagesPlaceholder

# ========== 路径配置 ==========

# 项目根目录（rag/ 文件夹的绝对路径）
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# MD5 记录文件目录和路径
MD5_DIR = os.path.join(BASE_DIR, "md5")
MD5_FILE_PATH = os.path.join(MD5_DIR, "knowledge_md5.txt")

# ChromaDB 持久化目录
PERSIST_DIRECTORY = os.path.join(BASE_DIR, "chroma_db")

# 会话历史存储目录
HISTORY_STORAGE_PATH = os.path.join(BASE_DIR, "history")

# 应用设置目录（可选功能）
APP_SETTINGS_DIR = os.path.join(BASE_DIR, "app_settings")
APP_SETTINGS_FILE = os.path.join(APP_SETTINGS_DIR, "settings.json")

# ========== 向量数据库配置 ==========

# ChromaDB 集合名称（类似数据库中的表名）
COLLECTION_NAME = "ragDB"

# ========== 文本分块配置 ==========

# 每个文本块的最大字符数
# 💡 调优建议：
# - 太小：可能切断语义完整的句子
# - 太大：检索精度下降，LLM 上下文占用多
CHUNK_SIZE = 1000

# 文本块之间的重叠字符数
# 💡 为什么需要重叠？
# 避免在边界处切断重要信息，保持上下文连贯
CHUNK_OVERLAP = 100

# 文本分割符优先级列表
# 💡 分割策略：优先在自然边界（段落、句子）处切分
CHUNK_SEPARATORS = [
    "\n\n",   # 1. 优先在段落之间切分
    "\n",     # 2. 其次在换行处切分
    "。",     # 3. 中文句号
    ".",      # 4. 英文句号
    "?"       # 5. 问号
]

# 超过此长度才进行分块
# 💡 短文档保持完整，避免过度切分
MAX_SPLIT_LENGTH = 1000

# ========== 检索配置 ==========

# 返回最相似的前 K 个文档
# 💡 调优建议：
# - 太小：可能遗漏相关文档
# - 太大：增加 LLM 上下文负担，降低响应速度
SIMILARITY_TOP_K = 4

# 相似度分数阈值（余弦相似度，范围 0-1）
# 💡 调优建议：
# - 太高（>0.9）：可能检索不到结果
# - 太低（<0.5）：可能返回不相关文档
# - 推荐：0.7-0.85 之间
SCORE_THRESHOLD = 0.8

# ========== 提示词模板配置 ==========

# RAG 提示词模板
# 📌 LangChain ChatPromptTemplate 格式：
# [
#   ("system", "系统指令"),
#   MessagesPlaceholder("history"),  # 历史对话占位符
#   ("human", "用户消息")
# ]

RAG_PROMPT_TEMPLATE = [
    (
        "system",
        "以我提供的参考资料为主，简洁且专业地回答用户问题。参考资料: {context}。",
    ),
    MessagesPlaceholder("history"),  # 这里会自动插入历史对话
    ("human", "{input}"),            # 用户当前问题
]

# 💡 提示词模板说明：
# 
# 实际发送给 LLM 的内容示例：
# ─────────────────────────────────────
# System: 以我提供的参考资料为主，简洁且专业地回答用户问题。
#         参考资料: 
#         文档片段: Python 是一种高级编程语言...
#         文档元数据: {"source": "python.txt"}
#
# Human: 你好
# AI: 你好！有什么可以帮助你的？
#
# Human: Python 有什么特点？  ← 当前问题
# ─────────────────────────────────────
#
# 🎯 优化建议：
# 1. 可以添加角色设定："你是一个专业的技术助手..."
# 2. 可以限制回答风格："请用简洁的语言..."
# 3. 可以添加引用要求："请在回答中标注信息来源"
