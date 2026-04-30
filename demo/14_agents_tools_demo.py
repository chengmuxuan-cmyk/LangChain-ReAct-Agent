from openai import OpenAI
from dotenv import load_dotenv
import os
from langchain.tools import tool
from langchain.agents import create_agent
from langchain.chat_models import init_chat_model
from langchain.messages import HumanMessage, AIMessage, SystemMessage
from langchain_community.embeddings import DashScopeEmbeddings

# 加载环境变量
load_dotenv()



# 初始化模型
model = init_chat_model(
    model=os.getenv("OPENAI_MODEL"), # 模型名称，这里可以自定义
     # 如果是Langchain不支持的模型，需要指定模型提供者（虽然我们用的是阿里，但是阿里兼容openai，所以这里用openai，就是默认采用openai的API规范）
    model_provider="openai",
    base_url=os.getenv("OPENAI_BASE_URL"),
    api_key=os.getenv("OPENAI_API_KEY")
)

# 初始化 Embeddings 模型（使用阿里云 DashScope）
embeddingsModel = DashScopeEmbeddings(
    model=os.getenv("DASHSCOPE_MODEL"),  # text-embedding-v2
    dashscope_api_key=os.getenv("DASHSCOPE_API_KEY")
)

# 测试， 字符串转换为向量
# print(embeddingsModel.embed_query("hello world"))
# print(embeddingsModel.embed_documents(["hello world", "你好，世界。", "今天天气真好！"]))


#docstring 是必填项（给模型看），description 是可选的覆盖项（需要精简或定制时才写）。
@tool(description="获取指定地点的当前天气情况。")
def getWeather(location: str) -> str:
    """Get the weather in a given location.
    args:
        location : city name or coordinates.
   """
    return f"The weather in {location} is sunny."

# 创建一个Agent,并将工具添加到Agent中
agent = create_agent(
    model=model,
    tools=[getWeather],
    system_prompt="你是一个AI助手，你需要根据用户的输入给出专业简洁的回答。"
)

# massage = [
#      SystemMessage(content="你是一个AI助手，你需要根据用户的输入给出相应的回答。"),
#      HumanMessage(content="你好，我是CMX"),
#      AIMessage(content="你好，CMX，很高兴认识你。"),
#      HumanMessage(content="杭州今天天气如何?")
# ]

massage = [
   
     ("human", "你好，我是CMX"),
    ("ai", "你好，CMX，很高兴认识你。"),
    ("human", "杭州今天天气如何?")
]

for token, metadata in agent.stream({
    "messages": massage
},stream_mode="messages"
):
        if token.content:
            print(token.content, end="", flush=True)






# response = agent.invoke({
#     "messages": [
#         HumanMessage(content="你好，我是CMX"),
#         AIMessage(content="你好，CMX，很高兴认识你。"),
#         HumanMessage(content="杭州今天天气如何")
#     ]
# })

# for message in response['messages']:
#     message.pretty_print()

# # 4.调用模型
# print("🚀 正在调用大模型...")
# print("="*80)
# print("使用 stream_mode='messages' 查看LLM生成的每一个token片段")
# print("="*80)

# # 方式1: 只使用 messages 模式（最常用）
# # 
# # 语法解释：
# # agent.stream() 返回一个生成器(generator)，当 stream_mode="messages" 时，
# # 每次迭代返回一个元组 (token, metadata)，其中：
# #   - token: 是一个消息对象(AIMessageChunk)，包含LLM生成的文本内容
# #   - metadata: 是元数据字典，包含额外的上下文信息
# #
# # for token, metadata in ... : 这是Python的元组解包(unpacking)语法
# #   相当于：
# #   result = agent.stream(...)  # 获取生成器
# #   for item in result:         # 遍历生成器
# #       token = item[0]         # 取第一个元素作为token
# #       metadata = item[1]      # 取第二个元素作为metadata

# for token, metadata in agent.stream(
#     {"messages": [{"role": "user", "content": "杭州今天天气如何"}]},  # 传入用户消息
#     stream_mode="messages"  # 指定流模式为messages，返回(token, metadata)元组
# ):
#     # 打印metadata信息（如果有的话）
#     if metadata:
#         print(f"\n[Metadata]: {metadata}")
    
#     # 检查token是否有实际内容（避免打印空字符串）
#     if token.content:  # Check if there's actual content
#         # 打印token内容：
#         # - end="" : 不换行，实现流式输出效果
#         # - flush=True : 立即刷新缓冲区，实时显示每个token
#         print(token.content, end="", flush=True)  # Print token


