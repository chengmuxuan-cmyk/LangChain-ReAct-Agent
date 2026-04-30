"""
聊天模型服务

📌 核心功能：
负责 LLM（大语言模型）聊天模型的初始化和配置

🤖 什么是 LLM？
Large Language Model，大型语言模型，能够理解和生成自然语言

💡 本项目支持的模型提供商：
- OpenAI: GPT-3.5, GPT-4
- DeepSeek: deepseek-chat, deepseek-coder
- 通义千问: qwen-turbo, qwen-plus
- 其他兼容 OpenAI API 的服务

🔑 使用 OpenAI 兼容接口的好处：
只需修改环境变量即可切换不同的模型提供商
"""
import os
from dotenv import load_dotenv
from langchain.chat_models import init_chat_model

# 加载环境变量（从 .env 文件读取配置）
load_dotenv()


def create_chat_model():
    """
    创建 ChatModel 实例
    
    📌 为什么需要聊天模型？
    RAG 系统的"大脑"，负责：
    1. 理解用户问题
    2. 结合检索到的文档生成回答
    3. 保持对话的连贯性
    
    Returns:
        BaseChatModel: 聊天模型实例
        
    💡 LangChain 的 init_chat_model 函数：
    统一的接口，支持多种模型提供商
    
    🌐 支持的模型提供商：
    
    1️⃣ OpenAI
    ```python
    init_chat_model(
        model="gpt-3.5-turbo",
        model_provider="openai",
        base_url="https://api.openai.com/v1",
        api_key="sk-..."
    )
    ```
    
    2️⃣ DeepSeek（推荐，性价比高）
    ```python
    init_chat_model(
        model="deepseek-chat",
        model_provider="openai",  # DeepSeek 兼容 OpenAI API
        base_url="https://api.deepseek.com/v1",
        api_key="sk-..."
    )
    ```
    
    3️⃣ 通义千问
    ```python
    init_chat_model(
        model="qwen-turbo",
        model_provider="dashscope",
        api_key="sk-..."
    )
    ```
    
    ⚙️ 环境变量说明：
    - OPENAI_MODEL: 模型名称（如 "deepseek-chat"）
    - OPENAI_BASE_URL: API 基础 URL
    - OPENAI_API_KEY: API 密钥
    
    💡 切换模型只需修改 .env 文件：
    ```env
    # 使用 DeepSeek
    OPENAI_MODEL=deepseek-chat
    OPENAI_BASE_URL=https://api.deepseek.com/v1
    OPENAI_API_KEY=sk-xxx
    
    # 切换到通义千问
    OPENAI_MODEL=qwen-turbo
    OPENAI_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
    OPENAI_API_KEY=sk-yyy
    ```
    """
    chat_model = init_chat_model(
        model=os.getenv("OPENAI_MODEL"),           # 模型名称，如 "deepseek-chat"
        model_provider="openai",                    # 提供商标识（DeepSeek 兼容 OpenAI）
        base_url=os.getenv("OPENAI_BASE_URL"),      # API 基础 URL
        api_key=os.getenv("OPENAI_API_KEY")         # API 密钥
    )
    return chat_model
