"""
===============================================================================
10_file_memory_parser_demo.py - 基于文件的对话历史管理
===============================================================================

【学习目标】
掌握如何自定义消息历史存储类,实现对话历史的持久化保存(文件存储)。

【核心概念】
1. BaseChatMessageHistory: LangChain 提供的消息历史基类,定义了标准接口
2. RunnableWithMessageHistory: 自动管理对话历史的包装器
3. messages_from_dict / message_to_dict: 消息对象与字典的相互转换工具

【应用场景】
- 多轮对话系统需要记住之前的对话内容
- 用户刷新页面后仍能继续之前的对话
- 不同用户有独立的对话历史

【实现思路】
继承 BaseChatMessageHistory 基类,实现三个核心方法:
1. messages (属性): 从存储中读取历史消息
2. add_messages (方法): 将新消息保存到存储
3. clear (方法): 清空历史消息

本示例使用 JSON 文件存储,你也可以改为数据库、Redis 等。

【执行流程】
用户输入 → RunnableWithMessageHistory 自动调用 history.messages 读取历史 
→ 构建完整提示词 → 调用模型 → 获取回复 
→ RunnableWithMessageHistory 自动调用 history.add_messages 保存对话
===============================================================================
"""

import json
from typing import Sequence

from langchain_core.output_parsers import StrOutputParser, JsonOutputParser
from langchain_core.runnables import RunnableLambda, RunnableConfig
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.chat_history import InMemoryChatMessageHistory
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain.chat_models import init_chat_model
import os
from dotenv import load_dotenv
from  langchain_core. chat_history import BaseChatMessageHistory
from langchain_core.messages import message_to_dict, messages_from_dict, BaseMessage

DEMO_DIR = os.path.dirname(os.path.abspath(__file__))
HISTORY_DIR = os.path.join(DEMO_DIR, "history")

# ⚠️ 关键工具函数说明:
# message_to_dict: 单个消息对象(BaseMessage实例) -> 字典
#   例如: HumanMessage(content="你好") -> {"type": "human", "data": {"content": "你好"}}
# 
# messages_from_dict: [字典, 字典, ...] -> [消息对象, 消息对象, ...]
#   例如: [{"type": "human", ...}] -> [HumanMessage(...)]
# 
# BaseMessage: 所有消息类型的基类
#   - HumanMessage: 人类消息
#   - AIMessage: AI 回复消息
#   - SystemMessage: 系统指令消息


# ==================== 第一步：加载环境变量 ====================
# 加载 .env 文件中的环境变量(API Key、Base URL 等)
load_dotenv()   

# ==================== 第二步：初始化聊天模型 ====================
# 方式1: 使用 OpenAI (已注释)
# model = init_chat_model(
#     model=os.getenv("OPENAI_MODEL"),  # 模型名称,如 "gpt-3.5-turbo" qwen3.5-plus
#     model_provider="openai",          # 模型提供商(兼容 OpenAI API)
#     base_url=os.getenv("OPENAI_BASE_URL"),  # API 基础 URL
#     api_key=os.getenv("OPENAI_API_KEY")     # API 密钥
# )

# 方式2: 使用阿里云 DashScope (通义千问)
# ⚠️ 注意: 必须指定 model_provider="openai",因为 DashScope 兼容 OpenAI API 格式
model = init_chat_model(
    model="qwen3.5-plus",  # 模型名称
    model_provider="openai",  # ⭐ 显式指定提供商,DashScope 使用 OpenAI 兼容接口
    base_url=os.getenv("DASHSCOPE_BASE_URL"),  # API 基础 URL
    api_key=os.getenv("DASHSCOPE_API_KEY")     # API 密钥
)


# ==================== 第三步：自定义文件存储的消息历史类 ====================
class FileChatMessageHistory(BaseChatMessageHistory):
    """
    基于文件的对话历史存储实现
    
    【设计思路】
    - 每个会话(session_id)对应一个独立的 JSON 文件
    - 文件路径: storage_path/session_id
    - 消息以字典列表形式存储,便于序列化和阅读
    
    【继承关系】
    FileChatMessageHistory -> BaseChatMessageHistory (LangChain 基类)
    
    【必须实现的方法】
    1. messages (property): 读取历史消息
    2. add_messages (method): 添加新消息
    3. clear (method): 清空历史
    """
    
    def __init__(self, session_id, storage_path):
        """
        初始化文件存储
        
        参数:
            session_id: 会话唯一标识,用作文件名
            storage_path: 存储目录路径
        """
        self.session_id = session_id
        self.storage_path = storage_path
        # 完整的文件路径: storage_path/session_id
        # 例如: "demo/history/user_001"
        self.file_path = os.path.join(self.storage_path, self.session_id)
        
        # 确保存储目录存在,不存在则创建
        # exist_ok=True: 如果目录已存在,不会报错
        os.makedirs(os.path.dirname(self.file_path), exist_ok=True)

    def add_messages(self, messages: Sequence[BaseMessage]) -> None:
        """
        添加新消息到历史记录 (由框架自动调用)
        
        【调用时机】
        当模型生成回复后,RunnableWithMessageHistory 会自动调用此方法,
        将用户的输入和模型的回复保存到文件中。
        
        【工作流程】
        1. 读取已有的历史消息
        2. 将新消息追加到列表末尾
        3. 将所有消息转换为字典格式
        4. 写入 JSON 文件(覆盖原文件)
        
        参数:
            messages: 要添加的消息列表,通常是 [HumanMessage, AIMessage]
        """
        # Step 1: 获取当前已有的历史消息
        # ⭐ 这里会自动调用下面的 messages 属性 getter
        all_messages = list(self.messages)
        
        # Step 2: 将新消息追加到历史消息列表
        all_messages.extend(messages)
        
        # Step 3: 将所有消息对象转换为字典格式
        # message_to_dict 会将 BaseMessage 对象转为可序列化的字典
        # 例如: HumanMessage(content="你好") 
        #      -> {"type": "human", "data": {"content": "你好", ...}}
        new_messages = [message_to_dict(message) for message in all_messages]
        
        # Step 4: 将字典列表写入 JSON 文件
        # 使用 'w' 模式会覆盖原文件,确保数据一致性
        with open(self.file_path, 'w', encoding='utf-8') as f:
            json.dump(new_messages, f, ensure_ascii=False, indent=2)
    
    @property
    def messages(self) -> Sequence[BaseMessage]:
        """
        从文件中读取历史消息 (由框架自动调用)
        
        【调用时机】
        在每次对话开始前,RunnableWithMessageHistory 会访问此属性,
        获取之前的对话历史,用于构建完整的提示词。
        
        【返回值】
        BaseMessage 对象列表,可以是空的 []
        
        【工作流程】
        1. 检查文件是否存在
        2. 如果存在,读取 JSON 数据
        3. 将字典列表转换回消息对象列表
        4. 返回消息对象列表
        """
        # Step 1: 如果文件不存在,返回空列表(首次对话)
        if not os.path.exists(self.file_path):
            return []
        
        try:
            # Step 2: 读取 JSON 文件
            with open(self.file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                
            # Step 3: 将字典列表转换回消息对象列表
            # messages_from_dict 会自动识别消息类型并创建对应的对象
            # 例如: [{"type": "human", ...}] -> [HumanMessage(...)]
            return messages_from_dict(data)
            
        except Exception as e:
            # 如果读取失败(文件格式错误等),打印错误并返回空列表
            print(f"Error loading messages from {self.file_path}: {e}")
            return []
    
    def clear(self) -> None:
        """
        清空消息历史 (通常由开发者手动调用)
        
        【使用场景】
        - 用户主动清除聊天记录
        - 开始新的对话会话
        - 测试时重置状态
        
        【工作流程】
        将文件内容清空为空列表 []
        """
        # 如果文件不存在,无需操作
        if not os.path.exists(self.file_path):
            return
        
        try:
            # 写入空列表,相当于清空历史
            with open(self.file_path, 'w', encoding='utf-8') as f:
                json.dump([], f)
        except Exception as e:
            print(f"Error clearing messages in {self.file_path}: {e}")


# ==================== 第四步：创建输出解析器 ====================
str_parser = StrOutputParser()   
# 作用: 从 AIMessage 对象中提取 content 字段(字符串)
# 例如: AIMessage(content="你好") -> "你好"


# ==================== 第五步：创建调试辅助函数 ====================
def print_prompt(full_prompt):
    """
    打印完整的提示词内容(用于调试)
    
    这个函数会被插入到 LCEL 链中,在发送给模型之前打印提示词,
    方便我们观察历史消息是如何被注入的。
    """
    print("\n" + "="*50)
    print("📋 完整提示词:")
    print(full_prompt.to_string())  # 将提示词对象转为可读字符串
    print("="*50 + "\n")
    return full_prompt  # ⚠️ 必须返回原值,否则会中断链条


# ==================== 第六步：定义历史获取工厂函数 ====================
def get_history(session_id):
    """
    会话历史工厂函数 (由 RunnableWithMessageHistory 调用)
    
    【作用】
    根据 session_id 创建对应的 FileChatMessageHistory 实例
    
    【调用时机】
    每次 conversation.invoke() 时,框架会调用此函数获取历史管理器
    
    参数:
        session_id: 从 config 中传入的会话标识
    
    返回:
        FileChatMessageHistory 实例
    """
    return FileChatMessageHistory(session_id, HISTORY_DIR)
    # 文件将保存在: demo/history/{session_id}


# ==================== 第七步：构建提示词模板 ====================
prompt = ChatPromptTemplate.from_messages([
    ("system", "你需要根据会话历史回应用户的提问"),  # 系统指令
    MessagesPlaceholder(variable_name="chat_history"),  # ⚠️ 历史消息占位符
    ("human", "{input}")  # 用户当前输入
])

# ⚠️ 重要说明:
# 1. 必须使用 ChatPromptTemplate,不能用 PromptTemplate
# 2. MessagesPlaceholder 会自动被 RunnableWithMessageHistory 填充
# 3. variable_name="chat_history" 必须与后面的 history_messages_key 一致


# ==================== 第八步：构建基础执行链 ====================
base_chain = prompt | RunnableLambda(print_prompt) | model | str_parser

# 链条流程:
# 1. prompt: 构建完整提示词(包含历史消息)
# 2. RunnableLambda(print_prompt): 打印提示词用于调试
# 3. model: 调用大语言模型生成回复
# 4. str_parser: 提取回复文本(字符串)


# ==================== 第九步：创建带记忆的对话链 ====================
conversation = RunnableWithMessageHistory(
    base_chain,              # 基础链条(不含记忆功能)
    get_history,             # 会话历史工厂函数
    input_messages_key="input",           # 指定用户输入的键名
    history_messages_key="chat_history"   # ⚠️ 历史消息键名,必须与 MessagesPlaceholder 一致
)

# ⚠️ RunnableWithMessageHistory 工作原理:
# 
# 【invoke 时的内部流程】
# 1. 从 config 中提取 session_id
# 2. 调用 get_history(session_id) 获取历史管理器
# 3. 读取历史: history.messages (⭐ 自动调用你的 getter)
# 4. 将历史消息注入到 MessagesPlaceholder
# 5. 执行 base_chain 获取回复
# 6. 保存对话: history.add_messages([人类消息, AI消息]) (⭐ 自动调用)
# 7. 返回最终结果


# ==================== 第十步：测试多轮对话 ====================
if __name__ == "__main__":
    
    # 配置会话信息
    session_config = {
        "session_id": "user_0011",      # 会话唯一标识,决定使用哪个历史文件
        "user_name": "张三",            # 可以添加更多用户信息(暂未使用)
        "user_role": "premium"          # 用户等级等元数据(暂未使用)
    }
    
    print("\n🚀 开始测试多轮对话记忆功能\n")
    print("-" * 60)
    
    # 💡 测试建议: 依次取消注释,观察每次对话的变化
    
    # # 第一轮对话
    # res = conversation.invoke({"input": "小明有2只猫"}, config=session_config)
    # print("💬 第一次执行:" + res)
    # print("-" * 60)
    # 
    # 此时文件内容:
    # [
    #   {"type": "human", "data": {"content": "小明有2只猫"}},
    #   {"type": "ai", "data": {"content": "..."}}
    # ]
    
    # # 第二轮对话(应该记得第一轮的内容)
    # res = conversation.invoke({"input": "小明有1只狗"}, config=session_config)
    # print("💬 第二次执行:" + res)
    # print("-" * 60)
    # 
    # 此时文件内容: 4条消息(2轮对话)
    
    # 第三轮对话(应该综合前两轮的 information)
    res = conversation.invoke({"input": "小明有几只宠物"}, config=session_config)
    print("💬 第三次执行:" + res)
    print("-" * 60)
    
    print("\n✅ 测试完成!观察上面的输出:")
    print("   - 第一次:只知道2只猫")
    print("   - 第二次:记得2只猫+新增1只狗")
    print("   - 第三次:能正确回答总共3只宠物")
    print("\n💡 这说明对话历史被成功保存和检索!")
    
    # 🎯 验证方法:
    # 1. 查看 demo/history/user_0011 文件,应该包含所有对话记录
    # 2. 多次运行程序,历史会持续累积
    # 3. 修改 session_id,会创建新的独立会话


# ============================================================================
# 【完整执行流程图解】
# ============================================================================
# 
# 第一次对话: conversation.invoke({"input": "小明有2只猫"}, config=session_config)
# │
# ├─ 1. RunnableWithMessageHistory 提取 session_id = "user_0011"
# │
# ├─ 2. 调用 get_history("user_0011")
# │   └─ 创建 FileChatMessageHistory("user_0011", HISTORY_DIR)
# │
# ├─ 3. 读取历史: history.messages  ← ⭐ 自动调用你的 getter
# │   └─ 文件不存在,返回 []
# │
# ├─ 4. 构建提示词:
# │   ┌─────────────────────────────────────┐
# │   │ System: 你需要根据会话历史回应...   │
# │   │ (无历史消息)                         │
# │   │ Human: 小明有2只猫                  │
# │   └─────────────────────────────────────┘
# │
# ├─ 5. 调用模型生成回复
# │
# ├─ 6. 保存对话: history.add_messages([人类消息, AI消息])  ← ⭐ 自动调用
# │   └─ 写入文件: demo/history/user_0011
# │
# └─ 7. 返回回复文本
# 
# ----------------------------------------------------------------------------
# 
# 第二次对话: conversation.invoke({"input": "小明有1只狗"}, config=session_config)
# │
# ├─ 1-2. 同上,获取同一个 FileChatMessageHistory 实例
# │
# ├─ 3. 读取历史: history.messages  ← ⭐ 自动调用
# │   └─ 从文件读取第1轮的2条消息
# │
# ├─ 4. 构建提示词:
# │   ┌─────────────────────────────────────┐
# │   │ System: 你需要根据会话历史回应...   │
# │   │ Human: 小明有2只猫                  │
# │   │ AI: (第1轮的回复)                    │
# │   │ Human: 小明有1只狗                  │
# │   └─────────────────────────────────────┘
# │
# ├─ 5-7. 同上,保存第2轮对话
# │
# └─ 现在文件中有4条消息
# 
# ============================================================================
# 
# 【扩展思考】
# 1. 如果想改用数据库存储,只需修改 FileChatMessageHistory 的三个方法
# 2. 如果想添加消息数量限制,可在 add_messages 中截断旧消息
# 3. 如果想支持多用户,可使用 session_id 区分不同用户
# 4. 生产环境建议使用 Redis/数据库,而非文件系统
