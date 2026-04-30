"""
LangChain Chain 链式调用示例演示

本文件演示如何使用 LangChain 的 LCEL（LangChain Expression Language）构建和执行链。
链是 LangChain 的核心概念，它将多个组件（如提示模板、模型、解析器）串联成一个处理流程。

主要学习点：
1. 如何使用 | 运算符构建 LCEL 链
2. RunnableSerializable 类型注解的使用
3. 如何在链中传递历史消息（MessagesPlaceholder）
4. 链的 invoke() 和 stream() 方法执行机制

应用场景：
- 构建可复用的 AI 处理流程
- 组合多个组件实现复杂功能
- 管理多轮对话的历史上下文
"""

# 从 langchain_core.prompts 导入聊天提示模板和消息占位符
# ChatPromptTemplate: 用于构建聊天场景的提示词
# MessagesPlaceholder: 特殊占位符，用于动态插入历史消息列表
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

# 从 langchain.chat_models 导入通用的模型初始化函数
from langchain.chat_models import init_chat_model

# 从 langchain_core.runnables 导入 RunnableSerializable
# RunnableSerializable 是 LangChain 链的基类，所有可执行的链都继承自它
# 添加类型注解可以提高代码可读性和 IDE 的智能提示支持
from langchain_core.runnables import RunnableSerializable

# 导入操作系统模块和环境变量加载工具
import os
from dotenv import load_dotenv


# ==================== 第一步：加载环境变量 ====================
# load_dotenv() 会自动查找并加载 .env 文件中的环境变量
# 这样可以安全地管理敏感信息（如 API Key）
load_dotenv()

# ==================== 第二步：定义聊天提示模板 ====================
# ChatPromptTemplate 接受一个消息列表，每条消息包含角色和内容
# 
# 消息结构说明：
# - ("system", "..."): 系统消息，设定 AI 的角色和行为准则
# - MessagesPlaceholder("history"): 占位符，运行时会被替换为实际的历史消息
# - ("human", "..."): 用户消息，当前的问题或请求
chat_prompt_template = ChatPromptTemplate(
    [
        # 系统消息：设定 AI 为"爱情诗人"角色
        # 这条消息会在每次对话中都发送给模型，指导其生成诗歌风格的回复
        ("system", "你是一个爱情诗人，可以作诗歌来表达爱情的美好"),
        
        # MessagesPlaceholder 是一个特殊的占位符
        # 它允许我们在运行时动态插入历史对话记录
        # 参数 "history" 是变量名，在 invoke() 时需要传入对应的消息列表
        MessagesPlaceholder("history"),
        
        # 用户消息：固定的请求
        # 也可以改为变量形式，如 ("human", "{question}")
        ("human", "请再来一首关于陈蔷薇爱情的诗")
    ]
)

# ==================== 第三步：准备历史对话数据 ====================
# 历史消息必须是标准的字典格式，包含 "role" 和 "content" 两个键
# 
# 常见角色类型：
# - "human" / "user": 用户发送的消息
# - "ai" / "assistant": AI 返回的消息
# - "system": 系统消息（较少用在历史记录中）
#
# ⚠️ 重要提醒：
# - 必须使用 {"role": "human", "content": "..."} 格式
# - 不要使用 {"human": "..."} 这种简化格式，会引发 ValueError
chat_data = [
    {
        "role": "human",  # 角色：用户
        "content": "请写一首关于爱情的诗"  # 用户的第一个问题
    },
    {
        "role": "ai",  # 角色：AI
        "content": "情歌\n\n爱如春风拂面来，\n心中花开永不败。\n你是我梦中的月，\n照亮我夜的黑暗。"  # AI 的第一次回复
    },
]

# ==================== 第四步：测试模板渲染（可选）====================
# invoke() 方法会将变量填充到模板中，生成完整的消息列表
# to_string() 将消息列表转换为可读的字符串格式，方便调试和查看
prompt_text = chat_prompt_template.invoke({"history": chat_data}).to_string()
print("===== 渲染后的提示文本 =====")
print(prompt_text)
print("==========================\n")

# 预期的输出格式：
# System: 你是一个爱情诗人，可以作诗歌来表达爱情的美好
# Human: 请写一首关于爱情的诗
# AI: 情歌...
# Human: 请再来一首关于陈蔷薇爱情的诗


# ==================== 第五步：初始化聊天模型 ====================
# init_chat_model() 是一个统一的模型初始化接口，支持多种提供商
model = init_chat_model(
    model=os.getenv("OPENAI_MODEL"),  # 模型名称，如 "gpt-3.5-turbo"
    
    # model_provider 指定模型提供商
    # 虽然使用的是阿里云服务，但因为它兼容 OpenAI API，所以设置为 "openai"
    model_provider="openai",
    
    # base_url 指定 API 的基础 URL
    # 对于非官方 OpenAI 服务（如阿里云、DeepSeek），需要自定义端点
    base_url=os.getenv("OPENAI_BASE_URL"),
    
    # api_key 用于身份验证
    # 从环境变量读取，避免硬编码
    api_key=os.getenv("OPENAI_API_KEY")
)


# ==================== 第六步：使用 LCEL 创建链 ====================
# LCEL (LangChain Expression Language) 使用 | 运算符串联组件
# 这里的链结构：chat_prompt_template -> model
# 
# 执行流程：
# 1. chat_prompt_template 接收 {"history": chat_data}，生成完整消息列表
# 2. model 接收消息列表，调用 API 生成响应
# 
# 类型注解 RunnableSerializable 的作用：
# - 提高代码可读性，明确 chain 的类型
# - 启用 IDE 的智能提示和类型检查
# - 不是必需的，但可以改善开发体验
chain: RunnableSerializable = chat_prompt_template | model

# ==================== 第七步：执行链并获取结果 ====================

# 方式 1: invoke() 同步执行，一次性获取完整结果
# 传入 history 变量，对应 MessagesPlaceholder("history")
res = chain.invoke(input={"history": chat_data})

# 打印结果
# res 是 AIMessage 对象，包含：
# - res.content: 纯文本内容（诗歌）
# - res.role: 角色类型（通常是 "assistant"）
# - res.additional_kwargs: 额外的元数据（如 token 使用量）
print("\n===== AI 生成的诗歌 (Invoke) =====")
print(res.content)
print("==================================")

# 方式 2: stream() 流式执行，逐块打印结果
# 适用于长文本生成，可以提升用户体验，减少等待感
print("\n===== Stream 结果（流式）===")
for chunk in chain.stream({"history": chat_data}):
    # chunk 也是 AIMessageChunk 对象，使用 .content 获取当前片段文本
    # end="" 防止自动换行，flush=True 确保立即输出到控制台
    print(chunk.content, end="", flush=True)
print("\n==========================")