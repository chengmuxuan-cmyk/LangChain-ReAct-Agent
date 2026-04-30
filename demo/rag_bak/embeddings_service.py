"""
嵌入模型服务

📌 核心功能：
负责文本向量化模型的初始化和配置

💡 什么是嵌入模型？
将文本转换为高维向量，使得语义相似的文本在向量空间中距离更近

🔢 示例：
"猫喜欢吃鱼" → [0.1, 0.8, -0.3, ..., 0.5]  # 768 或 1536 维向量
"狗狗爱啃骨头" → [0.2, 0.7, -0.2, ..., 0.6]  # 相似但不相同
"Python 编程"  → [-0.5, 0.1, 0.9, ..., -0.2] # 完全不同

🌐 本项目使用阿里云 DashScope（通义千问）的嵌入模型
"""
import os
from dotenv import load_dotenv
from langchain_community.embeddings import DashScopeEmbeddings

# 加载环境变量（从 .env 文件读取配置）
load_dotenv()


def create_embeddings_model():
    """
    创建 Embeddings 模型实例
    
    📌 为什么需要嵌入模型？
    RAG 系统的核心组件之一，负责：
    1. 文档上传时：将文本块转为向量存入数据库
    2. 用户提问时：将问题转为向量进行检索
    
    Returns:
        DashScopeEmbeddings: 阿里云通义千问的文本嵌入模型
        
    💡 关键参数：
    - model: 模型名称
      * text-embedding-v1: 基础版
      * text-embedding-v2: 推荐（性能和精度平衡）
      * text-embedding-v3: 最新版（更高精度）
    
    - dashscope_api_key: API 密钥（从环境变量读取）
    
    🔄 备选方案：
    如果网络有问题或想使用本地模型，可以改用 HuggingFace：
    
    ```python
    from langchain_community.embeddings import HuggingFaceEmbeddings
    return HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2"
    )
    ```
    
    ⚠️ 注意事项：
    1. 确保已设置环境变量 DASHSCOPE_API_KEY
    2. 不同模型的向量维度不同（v2 是 1536 维）
    3. 切换模型后需要重建向量数据库
    """
    # 初始化 Embeddings 模型（使用阿里云 DashScope）
    # ⚠️ 确保已设置环境变量 DASHSCOPE_API_KEY
    embeddings_model = DashScopeEmbeddings(
        model=os.getenv("DASHSCOPE_MODEL", "text-embedding-v2"),  # 默认使用 v2
        dashscope_api_key=os.getenv("DASHSCOPE_API_KEY")           # API 密钥
    )
    return embeddings_model
