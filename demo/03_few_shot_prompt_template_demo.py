"""
FewShotPromptTemplate 示例演示

本文件演示如何使用 LangChain 的 FewShotPromptTemplate 实现少样本学习（Few-Shot Learning）。
少样本学习是一种通过提供少量示例来指导模型生成期望输出格式的技术。

主要学习点：
1. FewShotPromptTemplate 的结构和组成部分
2. 如何定义示例数据和示例模板
3. prefix 和 suffix 的作用
4. 完整的 LCEL 链构建和执行流程

应用场景：
- 确保模型输出特定格式（如 JSON、XML）
- 教模型执行特定任务（如翻译、分类、提取信息）
- 提高模型响应的一致性和准确性
"""

# 从 langchain_core.prompts 导入 FewShotPromptTemplate 和 PromptTemplate
# FewShotPromptTemplate: 支持少样本学习的提示模板，可以动态插入示例
# PromptTemplate: 基础的提示模板，用于定义单个示例的格式
from langchain_core.prompts import FewShotPromptTemplate, PromptTemplate

# 导入通用的模型初始化函数
from langchain.chat_models import init_chat_model

# 导入操作系统模块和环境变量加载工具
import os
from dotenv import load_dotenv


# ==================== 第一步：加载环境变量 ====================
# 加载 .env 文件中的环境变量（API Key、Base URL 等）
load_dotenv()

# ==================== 第二步：创建示例模板 ====================
# example_prompt 定义了单个示例的展示格式
# 这里我们使用简单的文本格式："单词：{word}，反义词：{antonym}。"
# 
# 注意：模板中的变量名 {word} 和 {antonym} 必须与示例数据中的键名一致
# ⚠️ 原代码中有拼写错误 "antotonym"，已修正为 "antonym"
example_prompt = PromptTemplate.from_template(
    "单词：{word}，反义词：{antonym}。"
)

# ==================== 第三步：准备示例数据 ====================
# examples 是一个列表，每个元素是一个字典
# 字典的键必须与 example_prompt 中的变量名对应
# 
# 这些示例会告诉模型我们期望的任务是什么（这里是"给出反义词"）
# 示例越多，模型理解越准确，但也会增加 token 消耗
example_data = [
    {"word": "大", "antonym": "小"},  # 示例 1：大的反义词是小
    {"word": "上", "antonym": "下"},  # 示例 2：上的反义词是下
]

# ==================== 第四步：创建 FewShotPromptTemplate ====================
# FewShotPromptTemplate 由以下几个部分组成：
# 
# 1. examples: 示例数据列表
# 2. example_prompt: 示例的格式化模板
# 3. prefix: 提示词的前缀，通常说明任务或提供上下文
# 4. suffix: 提示词的后缀，包含用户的具体问题和输入变量
# 5. input_variables: 声明后缀中使用的变量名（必须与 suffix 中的占位符一致）
few_shot_prompt = FewShotPromptTemplate(
    examples=example_data,           # 少样本示例数据
    example_prompt=example_prompt,   # 示例的格式化模板
    prefix="请给出反义词，如有下示例：",  # 前缀：说明任务并引入示例
    suffix="基于示例告诉我：{input_word}的反义词是什么？",  # 后缀：具体问题，包含变量 {input_word}
    input_variables=["input_word"]   # 声明输入变量，必须与 suffix 中的变量名一致
)

# ==================== 第五步：测试提示模板渲染 ====================
# invoke() 方法会将输入变量填充到模板中，并自动拼接示例
# to_string() 将消息转换为可读的字符串格式，方便查看最终发送给模型的提示
prompt_text = few_shot_prompt.invoke(input={"input_word": "左"}).to_string()
print("===== 渲染后的完整提示 =====")
print(prompt_text)
print("==========================\n")

# 预期的输出格式应该是：
# 请给出反义词，如有下示例：
# 单词：大，反义词：小。
# 单词：上，反义词：下。
# 基于示例告诉我：左的反义词是什么？

# ==================== 第六步：初始化聊天模型 ====================
model = init_chat_model(
    model=os.getenv("OPENAI_MODEL"),  # 模型名称
    model_provider="openai",          # 模型提供商（兼容 OpenAI API）
    base_url=os.getenv("OPENAI_BASE_URL"),  # API 基础 URL
    api_key=os.getenv("OPENAI_API_KEY")     # API 密钥
)

# ==================== 第七步：使用 LCEL 创建执行链 ====================
# 将 few_shot_prompt 和 model 串联成链
# 执行流程：
# 1. few_shot_prompt 接收 {"input_word": "左"}，生成包含示例的完整提示
# 2. model 接收提示，调用 API 生成响应（预期输出："右"）
chain = few_shot_prompt | model

# ==================== 第八步：执行链并获取结果 ====================
# invoke() 同步执行链，传入所需的输入变量
res = chain.invoke(input={"input_word": "左"})

# 打印结果
# res 是 AIMessage 对象，可以通过 res.content 访问纯文本内容
print("\n===== AI 回复 =====")
print(res)
print("==================")