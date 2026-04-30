"""
StrOutputParser 和 JsonOutputParser 示例演示

本文件演示如何使用 LangChain 的输出解析器（Output Parsers）处理模型输出。
输出解析器的作用是将模型的原始响应转换为特定格式的数据。

主要学习点：
1. StrOutputParser：将 AIMessage 转换为纯字符串
2. JsonOutputParser：将模型输出解析为 JSON 对象（字典）
3. 如何构建多步骤的 LCEL 链
4. 多个 PromptTemplate 串联时的注意事项

应用场景：
- 提取结构化数据（如 JSON、CSV）
- 清理模型输出的多余文本
- 确保下游代码能正确处理模型响应
"""

# 从 langchain_core.output_parsers 导入输出解析器
# StrOutputParser: 将 AI 消息转换为纯字符串
# JsonOutputParser: 尝试将 AI 消息解析为 JSON 对象（Python 字典）
from langchain_core.output_parsers import StrOutputParser, JsonOutputParser

# 从 langchain_core.prompts 导入 PromptTemplate
# PromptTemplate 用于创建可复用的提示模板
from langchain_core.prompts import PromptTemplate

# 导入通用的模型初始化函数
from langchain.chat_models import init_chat_model

# 导入操作系统模块和环境变量加载工具
import os
from dotenv import load_dotenv


# ==================== 第一步：加载环境变量 ====================
# 加载 .env 文件中的环境变量
load_dotenv()

# ==================== 第二步：创建输出解析器实例 ====================
# 虽然可以直接在链中使用类（如 | StrOutputParser()），但预先创建实例也是可行的
str_parser = StrOutputParser()   # 字符串解析器：提取 AIMessage.content
json_parser = JsonOutputParser()  # JSON 解析器：尝试将内容解析为 JSON 对象

# ==================== 第三步：创建第一个提示模板 ====================
# 这个模板的任务是让 AI 根据姓氏和性别起一个名字，并返回 JSON 格式
# 
# ⚠️ 重要提示：在 PromptTemplate 中，如果需要显示字面量的花括号（如 JSON 格式示例），
# 必须使用双花括号 {{ 和 }} 进行转义，否则会被误认为是变量占位符
frist_prompt = PromptTemplate.from_template(
    "我邻居姓: {lastname}，刚生了{gender}，请起名，并返回一个json格式的数据，格式为：{{'name': '名字'}}。"
)
# 当传入 {"lastname": "张", "gender": "女儿"} 时，渲染后的提示为：
# "我邻居姓: 张，刚生了女儿，请起名，并返回一个json格式的数据，格式为：{'name': '名字'}。"

# ==================== 第四步：创建第二个提示模板 ====================
# 这个模板接收上一步生成的名字，要求 AI 将其转换为拼音
# {name} 是变量占位符，会从上一步的 JSON 解析结果中提取
second_prompt = PromptTemplate.from_template(
    "请将{name}的姓名转为拼音，并返回一个json格式的数据，格式为：{{'name': '名字', 'pinyin': '拼音'}}"
)
# 当传入 {"name": "张美"} 时，渲染后的提示为：
# "请将张美的姓名转为拼音，并返回一个json格式的数据，格式为：{'name': '名字', 'pinyin': '拼音'}"


# ==================== 第五步：初始化聊天模型 ====================
model = init_chat_model(
    model=os.getenv("OPENAI_MODEL"),  # 模型名称，如 "gpt-3.5-turbo"
    model_provider="openai",          # 模型提供商（兼容 OpenAI API）
    base_url=os.getenv("OPENAI_BASE_URL"),  # API 基础 URL
    api_key=os.getenv("OPENAI_API_KEY")     # API 密钥
)


# ==================== 第六步：构建多步骤 LCEL 链 ====================
# 这是一个复杂的多步骤链，每个组件按顺序执行：
# 
# 执行流程详解：
# 1. frist_prompt: 接收 {"lastname": "张", "gender": "女儿"}，生成起名提示
# 2. model: 调用 API，返回类似 AIMessage(content="{'name': '张美'}")
# 3. json_parser: 解析 AIMessage.content，得到字典 {'name': '张美'}
# 4. second_prompt: 接收 {'name': '张美'}，生成拼音转换提示
# 5. model: 再次调用 API，返回类似 AIMessage(content="{'name': '张美', 'pinyin': 'zhang mei'}")
# 6. json_parser: 再次解析，得到最终字典 {'name': '张美', 'pinyin': 'zhang mei'}
# 
# ⚠️ 关键注意事项：
# - 每个 PromptTemplate 后面必须紧跟一个 model 才能执行该提示
# - 如果写成 prompt1 | model | parser | prompt2，最终会得到 StringPromptValue 而非模型响应
# - Parser 的输出（字典）会自动作为下一个 PromptTemplate 的输入变量
chain = frist_prompt | model | json_parser | second_prompt | model | json_parser

# ==================== 第七步：执行链并获取结果 ====================
# invoke() 同步执行整个链，只需传入第一个步骤所需的初始变量
res = chain.invoke({"lastname": "张", "gender": "女儿"})

# 打印结果类型和内容
# res 应该是一个字典（dict），包含 name 和 pinyin 两个键
print(f"结果类型: {type(res)}")  # 输出: <class 'dict'>
print(f"结果内容: {res}")        # 输出: {'name': '张美', 'pinyin': 'zhang mei'}

# ⚠️ 注意：因为最终输出经过 JsonOutputParser 解析，所以 res 是字典，不是 AIMessage
# 因此不能访问 res.content，直接使用 res 即可
