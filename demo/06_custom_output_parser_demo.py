"""
自定义输出解析器（RunnableLambda）示例演示

本文件演示如何使用 LangChain 的 RunnableLambda 创建自定义的输出处理逻辑。
与标准的 StrOutputParser 和 JsonOutputParser 不同，RunnableLambda 允许你编写
任意的 Python 函数来处理模型的输出。

主要学习点：
1. RunnableLambda 的使用方法
2. 如何创建自定义的数据处理函数
3. 如何将自定义函数集成到 LCEL 链中
4. 在链中执行自定义逻辑的实际应用

应用场景：
- 数据清洗和格式化
- 添加业务逻辑处理
- 计算统计信息
- 转换数据格式
- 日志记录和监控
"""

# 从 langchain_core.output_parsers 导入标准输出解析器
# StrOutputParser: 将 AI 消息转换为纯字符串
# JsonOutputParser: 尝试将 AI 消息解析为 JSON 对象（Python 字典）
from langchain_core.output_parsers import StrOutputParser, JsonOutputParser

# 从 langchain_core.runnables 导入 RunnableLambda
# RunnableLambda 是一个包装器，可以将普通的 Python 函数转换为 LangChain 的可运行组件
# 这使得你可以在 LCEL 链中使用任意自定义逻辑
from langchain_core.runnables import RunnableLambda

# 从 langchain_core.prompts 导入 PromptTemplate
# PromptTemplate 用于创建可复用的提示模板
from langchain_core.prompts import PromptTemplate

# 导入通用的模型初始化函数
from langchain.chat_models import init_chat_model

# 导入操作系统模块和环境变量加载工具
import os
from dotenv import load_dotenv


# ==================== 第一步：加载环境变量 ====================
# 加载 .env 文件中的环境变量（API Key、Base URL 等）
load_dotenv()

# ==================== 第二步：创建标准输出解析器实例（可选）====================
# 虽然这个例子主要使用 RunnableLambda，但展示标准解析器的创建方式
str_parser = StrOutputParser()   # 字符串解析器：提取 AIMessage.content
json_parser = JsonOutputParser()  # JSON 解析器：尝试将内容解析为 JSON 对象


# ==================== 第三步：定义自定义处理函数 ====================
def process_and_calculate(ai_message):
    """
    自定义处理函数：分析 AI 消息的内容
    
    这个函数演示如何在 LCEL 链中添加自定义逻辑。
    它可以执行任何 Python 操作，如：
    - 数据分析和统计
    - 格式转换
    - 业务逻辑处理
    - 日志记录
    
    参数:
        ai_message: AIMessage 对象，包含模型的响应
        
    返回:
        字典，包含处理后的数据
    """
    # 从 AIMessage 对象中提取纯文本内容
    content = ai_message.content
    
    # 计算内容长度（字符数）
    content_length = len(content)
    
    # 打印调试信息（在实际应用中，可以使用 logging 模块）
    print(f"[处理中] 内容长度: {content_length}")
    
    # 统计中文字符数
    # Unicode 范围 \u4e00-\u9fff 包含了常用的中文字符
    # 使用生成器表达式和 sum() 高效计数
    chinese_chars = sum(1 for char in content if '\u4e00' <= char <= '\u9fff')
    print(f"[处理中] 中文字符数: {chinese_chars}")
    
    # 返回处理结果
    # 这里我们创建一个包含名字的字典
    # 在实际应用中，你可以返回任何你需要的数据结构
    return {
        "name": content  # 将 AI 生成的名字保存到字典中
    }

# ==================== 第四步：将函数转换为 RunnableLambda ====================
# RunnableLambda() 将普通函数包装成 LangChain 的可运行组件
# 这样它就可以像其他组件一样使用 | 运算符串联到链中
myfunc = RunnableLambda(process_and_calculate)

# 💡 提示：你也可以直接在链中使用 lambda 表达式，无需预先创建变量
# 例如: chain = prompt | model | RunnableLambda(lambda x: {"result": x.content})


# ==================== 第五步：创建第一个提示模板 ====================
# 这个模板的任务是让 AI 根据姓氏和性别起一个名字
# 
# ⚠️ 重要提示：在 PromptTemplate 中，如果需要显示字面量的花括号（如 JSON 格式示例），
# 必须使用双花括号 {{ 和 }} 进行转义，否则会被误认为是变量占位符
frist_prompt = PromptTemplate.from_template(
    "我邻居姓: {lastname}，刚生了{gender}，请起名，仅返回名字。"
)
# 当传入 {"lastname": "张", "gender": "女儿"} 时，渲染后的提示为：
# "我邻居姓: 张，刚生了女儿，请起名，仅返回名字。"

# ==================== 第六步：创建第二个提示模板 ====================
# 这个模板接收上一步生成的名字，要求 AI 解释这个名字的含义
# {name} 是变量占位符，会从上一步 RunnableLambda 的输出字典中提取
second_prompt = PromptTemplate.from_template(
    "请解释名字为 {name} 的名字的含义。"
)   
# 当传入 {"name": "张美"} 时，渲染后的提示为：
# "请解释名字为 张美 的名字的含义。"


# ==================== 第七步：初始化聊天模型 ====================
model = init_chat_model(
    model=os.getenv("OPENAI_MODEL"),  # 模型名称，如 "gpt-3.5-turbo"
    model_provider="openai",          # 模型提供商（兼容 OpenAI API）
    base_url=os.getenv("OPENAI_BASE_URL"),  # API 基础 URL
    api_key=os.getenv("OPENAI_API_KEY")     # API 密钥
)


# ==================== 第八步：构建多步骤 LCEL 链 ====================
# 这是一个包含自定义处理逻辑的多步骤链
# 
# 执行流程详解：
# 1. frist_prompt: 接收 {"lastname": "张", "gender": "女儿"}，生成起名提示
#    输出: StringPromptValue（提示文本）
# 
# 2. model: 调用 API，生成名字
#    输出: AIMessage(content="张美")
# 
# 3. myfunc (RunnableLambda): 执行自定义处理函数
#    - 提取 content: "张美"
#    - 计算长度和中文字符数
#    - 打印调试信息
#    输出: {"name": "张美"}
# 
# 4. second_prompt: 接收 {"name": "张美"}，生成解释含义的提示
#    输出: StringPromptValue（提示文本）
# 
# 5. model: 再次调用 API，生成名字含义的解释
#    输出: AIMessage(content="张美这个名字寓意...")
# 
# ⚠️ 关键注意事项：
# - RunnableLambda 可以放在链的任何位置，只要输入输出类型匹配
# - 自定义函数的返回值会成为下一个组件的输入
# - 如果下一个组件是 PromptTemplate，它会从字典中提取对应的变量
chain = frist_prompt | model | myfunc | second_prompt | model 

# ==================== 第九步：执行链并获取结果 ====================
# invoke() 同步执行整个链，只需传入第一个步骤所需的初始变量
res = chain.invoke({"lastname": "张", "gender": "女儿"})

# 打印结果类型和内容
print(f"\n===== 执行结果 =====")
print(f"结果类型: {type(res)}")  # 输出: <class 'langchain_core.messages.ai.AIMessage'>
print(f"结果内容: {res.content}")  # 输出: 名字含义的解释文本

# ⚠️ 注意：
# - 因为链的最后一个是 model，所以 res 是 AIMessage 对象
# - 可以通过 res.content 访问纯文本内容
# - 如果需要在链的末尾添加自定义处理，可以继续添加 RunnableLambda
# 例如: chain = frist_prompt | model | myfunc | second_prompt | model | RunnableLambda(lambda x: {"final": x.content})
