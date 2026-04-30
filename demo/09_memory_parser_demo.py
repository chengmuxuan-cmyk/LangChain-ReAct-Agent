"""
09_memory_parser_demo.py - LangChain 对话记忆管理演示

【学习目标】
1. 掌握 RunnableWithMessageHistory 的使用方法
2. 理解 ChatPromptTemplate + MessagesPlaceholder 的消息注入机制
3. 学习 InMemoryChatMessageHistory 的会话历史管理
4. 了解如何通过 RunnableLambda 实现调试功能

【核心概念】
- 对话记忆(Chat Memory): 让 AI 能够记住之前的对话内容,实现多轮连贯对话
- 会话历史(Session History): 按用户/会话ID隔离不同的对话上下文
- 消息占位符(MessagesPlaceholder): 在提示词模板中动态插入历史消息的位置

【应用场景】
- 聊天机器人:保持对话连贯性
- 智能客服:记住用户之前的问题和偏好
- 个人助手:基于历史上下文提供个性化服务

【技术要点】
⚠️ 必须使用 ChatPromptTemplate 而非 PromptTemplate
⚠️ MessagesPlaceholder 的 variable_name 必须与 history_messages_key 一致
⚠️ get_history 函数必须返回 BaseChatMessageHistory 实例
"""

from langchain_core.output_parsers import StrOutputParser, JsonOutputParser
from langchain_core.runnables import RunnableLambda, RunnableConfig
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.chat_history import InMemoryChatMessageHistory
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain.chat_models import init_chat_model
import os
from dotenv import load_dotenv


# ==================== 第一步：加载环境变量 ====================
# 加载 .env 文件中的环境变量(API Key、Base URL 等)
load_dotenv()

# ==================== 第二步：初始化聊天模型 ====================
model = init_chat_model(
    model=os.getenv("OPENAI_MODEL"),  # 模型名称,如 "gpt-3.5-turbo"
    model_provider="openai",          # 模型提供商(兼容 OpenAI API)
    base_url=os.getenv("OPENAI_BASE_URL"),  # API 基础 URL
    api_key=os.getenv("OPENAI_API_KEY")     # API 密钥
)

# ==================== 第三步：创建输出解析器 ====================
str_parser = StrOutputParser()   # 字符串解析器:从 AIMessage 中提取 content 字段

# ==================== 第四步：定义辅助函数 ====================

def print_prompt(full_prompt):
    """
    调试函数:打印完整的提示词内容
    
    【作用】
    - 在模型调用前,可视化最终发送给模型的完整提示词
    - 帮助理解 MessagesPlaceholder 如何注入历史消息
    - 便于调试和验证消息格式是否正确
    
    【参数】
    - full_prompt: StringPromptValue 对象,包含格式化后的完整提示词
    
    【返回值】
    - 返回原始的 prompt 对象,保证链条可以继续执行
    
    【注意】
    - 此函数必须返回输入值,否则会中断 LCEL 链条
    - 通过 RunnableLambda 包装后可以嵌入到链条中
    """
    print("\n" + "="*50)
    print("📋 完整提示词:")
    print(full_prompt.to_string())
    print("="*50 + "\n")
    return full_prompt


# ==================== 第五步：创建会话历史存储 ====================
# 使用字典存储不同会话的历史记录,key 为 session_id
store = {}

def get_history(session_id):
    """
    会话历史工厂函数:根据 session_id 获取或创建聊天历史
    
    【作用】
    - RunnableWithMessageHistory 会调用此函数获取当前会话的历史对象
    - 如果会话不存在,则创建新的 InMemoryChatMessageHistory 实例
    - 如果会话已存在,则返回已有的历史对象
    
    【参数】
    - session_id: 会话唯一标识符,用于区分不同用户的对话
    
    【返回值】
    - InMemoryChatMessageHistory 实例,继承自 BaseChatMessageHistory
    
    【工作流程】
    1. 检查 store 字典中是否存在该 session_id
    2. 不存在 → 创建新的 InMemoryChatMessageHistory() 并存入 store
    3. 存在 → 直接返回已有的历史对象
    
    【注意】
    ⚠️ 生产环境中应使用数据库(如 Redis、PostgreSQL)替代内存存储
    ⚠️ 内存存储在应用重启后会丢失所有对话历史
    """
    if session_id not in store:  # 如果会话不存在,则创建一个空的会话
        store[session_id] = InMemoryChatMessageHistory()
    return store[session_id]


# ==================== 第六步：构建提示词模板 ====================
# 使用 ChatPromptTemplate 而非 PromptTemplate,因为需要处理消息列表
prompt = ChatPromptTemplate.from_messages([
    ("system", "你需要根据会话历史回应用户的提问"),  # 系统指令
    MessagesPlaceholder(variable_name="chat_history"),  # ⚠️ 自动注入历史消息的占位符
    ("human", "{input}")  # 用户当前输入
])

"""
【MessagesPlaceholder 工作原理】
1. variable_name="chat_history" 指定了占位符的名称
2. RunnableWithMessageHistory 会自动将历史消息填充到这个位置
3. 历史消息格式为 List[BaseMessage],包含 HumanMessage 和 AIMessage
4. 每次调用时,历史消息会被动态插入到提示词中

【提示词结构示例】
第一次调用:
  System: 你需要根据会话历史回应用户的提问
  Human: 小明有2只猫

第二次调用:
  System: 你需要根据会话历史回应用户的提问
  Human: 小明有2只猫
  AI: 好的,小明有2只猫...
  Human: 小明有1只狗

第三次调用:
  System: 你需要根据会话历史回应用户的提问
  Human: 小明有2只猫
  AI: 好的,小明有2只猫...
  Human: 小明有1只狗
  AI: 小明一共有3只宠物...
  Human: 小明有几只宠物
"""

# ==================== 第七步：构建 LCEL 链条 ====================
# 在链条中添加 print_prompt 用于调试,可以看到每次调用时的完整提示词
base_chain = prompt | RunnableLambda(print_prompt) | model | str_parser

"""
【链条执行流程】
1. prompt: 接收 {"input": "..."} 和 chat_history,生成完整提示词
2. RunnableLambda(print_prompt): 打印提示词并透传(调试用)
3. model: 调用 LLM 生成响应,返回 AIMessage
4. str_parser: 从 AIMessage 中提取 content 字符串

【为什么需要 RunnableLambda?】
- LCEL 链条中的每个组件都必须是 Runnable 对象
- 普通函数需要通过 RunnableLambda 包装才能嵌入链条
- RunnableLambda 会将函数的输入作为第一个参数传入
"""

# ==================== 第八步：创建带记忆的对话链 ====================
conversation = RunnableWithMessageHistory(
    base_chain,              # 基础链条(不含记忆功能)
    get_history,             # 会话历史工厂函数
    input_messages_key="input",           # 指定用户输入的键名
    history_messages_key="chat_history"   # ⚠️ 指定历史消息的键名,必须与 MessagesPlaceholder 的 variable_name 一致
)

"""
【RunnableWithMessageHistory 工作原理】
1. 接收用户输入:{"input": "用户问题"}
2. 从 config 中提取 session_id
3. 调用 get_history(session_id) 获取历史对象
4. 从历史对象中读取之前的消息列表
5. 将消息列表注入到 MessagesPlaceholder 位置
6. 执行 base_chain 生成响应
7. 将新的对话(HumanMessage + AIMessage)保存到历史对象

【关键参数说明】
- input_messages_key: 告诉组件哪个字段是用户输入(默认 "input")
- history_messages_key: 告诉组件哪个占位符用于注入历史消息(默认 "chat_history")
  ⚠️ 必须与 ChatPromptTemplate 中 MessagesPlaceholder 的 variable_name 完全一致!

【config 参数传递】
调用时需要传递 config={"configurable": {"session_id": "xxx"}}
或者简写为 config={"session_id": "xxx"}(新版本支持)
"""

# ==================== 第九步：测试多轮对话 ====================
if __name__ == "__main__":
    
    # 配置会话信息
    session_config = {
        "session_id": "user_0011",      # 会话唯一标识
        "user_name": "张三",            # 可以添加更多用户信息
        "user_role": "premium"          # 用户等级等元数据
    }
    
    print("\n🚀 开始测试多轮对话记忆功能\n")
    print("-" * 60)
    
    # 第一轮对话
    res = conversation.invoke({"input": "小明有2只猫"}, config=session_config)
    print("💬 第一次执行:" + res)
    print("-" * 60)
    
    # 第二轮对话(应该记得第一轮的内容)
    res = conversation.invoke({"input": "小明有1只狗"}, config=session_config)
    print("💬 第二次执行:" + res)
    print("-" * 60)
    
    # 第三轮对话(应该综合前两轮的 information)
    res = conversation.invoke({"input": "小明有几只宠物"}, config=session_config)
    print("💬 第三次执行:" + res)
    print("-" * 60)
    
    print("\n✅ 测试完成!观察上面的输出:")
    print("   - 第一次:只知道2只猫")
    print("   - 第二次:记得2只猫+新增1只狗")
    print("   - 第三次:能正确回答总共3只宠物")
    print("\n💡 这说明对话历史被成功保存和检索!")
