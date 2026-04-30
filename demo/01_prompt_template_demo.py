"""
PromptTemplate 示例演示

本文件演示如何使用 LangChain 的 PromptTemplate 创建提示模板，并与模型结合使用。
PromptTemplate 是 LangChain 中最基础的提示词模板类，用于将变量替换到模板字符串中。

主要学习点：
1. 如何创建 PromptTemplate 模板
2. 如何使用 LCEL (LangChain Expression Language) 构建链
3. 如何将模板与模型结合执行
"""

# 从 langchain_core.prompts 导入 PromptTemplate 类
# PromptTemplate 是最基础的提示词模板，支持简单的变量替换
from langchain_core.prompts import PromptTemplate

# 从 langchain.chat_models 导入 init_chat_model 函数
# 这是一个通用的模型初始化函数，可以适配多种聊天模型提供商
from langchain.chat_models import init_chat_model

# 导入操作系统相关模块，用于读取环境变量
import os

# 从 dotenv 导入 load_dotenv，用于加载 .env 文件中的环境变量
from dotenv import load_dotenv


# ==================== 第一步：加载环境变量 ====================
# load_dotenv() 会自动查找项目根目录下的 .env 文件并加载其中的环境变量
# 这样可以避免在代码中硬编码敏感信息（如 API Key）
load_dotenv()

# ==================== 第二步：创建提示模板 ====================
# PromptTemplate.from_template() 是一个便捷方法，从模板字符串快速创建模板对象
# 模板中使用 {variable_name} 语法定义变量占位符
# 在这个例子中，我们定义了两个变量：{foo} 和 {bar}
prompt_template = PromptTemplate.from_template(
    "我叫{foo}，我喜欢{bar}，请你介绍一下我自己。"
)

# 【可选操作】直接使用模板格式化文本（不调用模型）
# format() 方法会将变量替换为具体值，返回纯文本字符串
# prompt_text = prompt_template.format(foo="张三", bar="篮球")
# print(prompt_text)  # 输出: 我叫张三，我喜欢篮球，请你介绍一下我自己。

# ==================== 第三步：初始化聊天模型 ====================
# init_chat_model() 是一个统一的模型初始化接口，支持多种模型提供商
model = init_chat_model(
    model=os.getenv("OPENAI_MODEL"),  # 从环境变量获取模型名称，如 "gpt-3.5-turbo"
    
    # model_provider 指定模型提供商
    # 虽然这里使用的是阿里云的服务，但因为它兼容 OpenAI API 规范，所以设置为 "openai"
    # 这样 LangChain 会使用 OpenAI 兼容的客户端进行调用
    model_provider="openai",
    
    # base_url 指定 API 的基础 URL
    # 对于非 OpenAI 官方的服务（如阿里云、DeepSeek 等），需要指定自定义的 API 端点
    base_url=os.getenv("OPENAI_BASE_URL"),
    
    # api_key 用于身份验证
    # 从环境变量读取，避免在代码中硬编码敏感信息
    api_key=os.getenv("OPENAI_API_KEY")
)

# ==================== 第四步：使用 LCEL 创建链 ====================
# LCEL (LangChain Expression Language) 是 LangChain 的表达语言
# 使用 | 运算符可以将多个组件串联成一个处理链
# 这里的链结构是：prompt_template -> model
# 执行流程：
# 1. prompt_template 接收输入变量，生成完整的提示文本
# 2. model 接收提示文本，调用 API 生成响应
chain = prompt_template | model

# ==================== 第五步：执行链并获取结果 ====================
# invoke() 方法同步执行链，传入包含所有必需变量的字典
# 这里传入 foo="张三" 和 bar="篮球"，会替换模板中的对应占位符
res = chain.invoke(input={"foo": "张三", "bar": "篮球"})

# 打印结果
# res 是一个 AIMessage 对象，包含模型的响应内容
# 可以通过 res.content 访问纯文本内容
print(res)