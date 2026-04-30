"""
ChatPromptTemplate 示例演示

本文件演示如何使用 LangChain 的 ChatPromptTemplate 创建聊天提示模板。
与 PromptTemplate 不同，ChatPromptTemplate 专门用于聊天场景，支持多轮对话和角色管理。

主要学习点：
1. ChatPromptTemplate 的基本结构和使用方法
2. MessagesPlaceholder 的作用：动态插入历史消息
3. 如何构建包含系统消息、历史消息和用户消息的完整对话
4. 消息格式规范：使用 role 和 content 字段
"""

# 从 langchain_core.prompts 导入 ChatPromptTemplate 和 MessagesPlaceholder
# ChatPromptTemplate: 专门用于聊天场景的提示模板
# MessagesPlaceholder: 占位符，用于在模板中动态插入历史消息列表
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

# 导入通用的模型初始化函数
from langchain.chat_models import init_chat_model

# 导入操作系统模块和环境变量加载工具
import os
from dotenv import load_dotenv


# ==================== 第一步：加载环境变量 ====================
# 加载 .env 文件中的环境变量（如 API Key、Base URL 等）
load_dotenv()

# ==================== 第二步：定义聊天提示模板 ====================
# ChatPromptTemplate 接受一个消息列表作为参数
# 每个消息是一个元组：(角色类型, 消息内容)
# 
# 支持的角色类型：
# - "system": 系统消息，用于设定 AI 助手的角色和行为准则
# - "human" / "user": 用户消息，表示用户的输入
# - "ai" / "assistant": AI 消息，表示 AI 的回复
# - MessagesPlaceholder: 特殊占位符，用于动态插入消息列表
chat_prompt_template = ChatPromptTemplate(
    [
        # 系统消息：设定 AI 的角色为"爱情诗人"
        # 这条消息会在每次对话中都发送给模型，指导其行为
        ("system", "你是一个爱情诗人，可以作诗歌来表达爱情的美好"),
        
        # MessagesPlaceholder 是一个特殊的占位符
        # 它会在运行时被替换为实际的消息列表（如历史对话记录）
        # 参数 "history" 是变量名，在 invoke 时需要传入对应的消息列表
        MessagesPlaceholder("history"),
        
        # 用户消息：当前的问题或请求
        # 这里是一个固定的问题，也可以改为变量形式如 ("human", "{question}")
        ("human", "请再来一首关于陈蔷薇爱情的诗")
    ]
)

# ==================== 第三步：准备历史对话数据 ====================
# 历史消息必须是标准的消息格式：包含 "role" 和 "content" 两个键
# 
# 常见的角色：
# - "human": 用户发送的消息
# - "ai": AI 返回的消息
# - "system": 系统消息（较少用在历史中）
#
# ⚠️ 注意：不要使用 {"human": "内容"} 这种格式，这会引发 ValueError
chat_data = [
    {
        "role": "human",  # 角色：用户
        "content": "请写一首关于爱情的诗"  # 消息内容
    },
    {
        "role": "ai",  # 角色：AI
        "content": "情歌\n\n爱如春风拂面来，\n心中花开永不败。\n你是我梦中的月，\n照亮我夜的黑暗。"  # AI 的回复
    },
]

# ==================== 第四步：测试模板渲染（可选）====================
# invoke() 方法会将变量填充到模板中，生成完整的消息列表
# to_string() 方法将消息列表转换为可读的字符串格式，方便调试
prompt_text = chat_prompt_template.invoke({"history": chat_data}).to_string()
print("===== 渲染后的提示文本 =====")
print(prompt_text)
print("==========================\n")


# ==================== 第五步：初始化聊天模型 ====================
model = init_chat_model(
    model=os.getenv("OPENAI_MODEL"),  # 模型名称，如 "gpt-3.5-turbo"
    
    # 指定模型提供商为 "openai"（兼容 OpenAI API 规范的服务都可以用这个）
    model_provider="openai",
    
    # API 的基础 URL（对于非官方 OpenAI 服务需要自定义）
    base_url=os.getenv("OPENAI_BASE_URL"),
    
    # API 密钥（用于身份验证）
    api_key=os.getenv("OPENAI_API_KEY")
)


# ==================== 第六步：使用 LCEL 创建执行链 ====================
# 使用 | 运算符将模板和模型串联
# 执行流程：
# 1. chat_prompt_template 接收 {"history": chat_data}，生成完整的消息列表
# 2. model 接收消息列表，调用 API 生成响应
chain = chat_prompt_template | model

# ==================== 第七步：执行链并获取结果 ====================
# invoke() 方法同步执行链
# 传入的字典必须包含模板中所有需要的变量（这里是 "history"）
res = chain.invoke(input={"history": chat_data})

# 打印结果
# res 是 AIMessage 对象，包含：
# - res.content: 纯文本内容
# - res.role: 角色类型（通常是 "assistant"）
# - res.additional_kwargs: 额外的元数据
print("\n===== AI 回复 =====")
print(res)
print("==================")
