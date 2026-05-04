"""
模型工厂模块 - 优化版

设计理念：
- 每个工厂类独立负责自己的模型类型
- 基类保持简洁，不做类型限制
- 扩展新模型时无需修改现有代码
"""

import os
import logging
from abc import ABC, abstractmethod
from functools import lru_cache

from dotenv import load_dotenv
load_dotenv()

from langchain_core.embeddings import Embeddings
from langchain_core.language_models import BaseChatModel
from langchain_community.embeddings import DashScopeEmbeddings
from langchain.chat_models import init_chat_model
from utils.config_handler import rag_conf

logger = logging.getLogger(__name__)


class ModelInitializationError(Exception):
    """模型初始化异常"""
    pass


class BaseModelFactory(ABC):
    """
    模型工厂抽象基类
    
    极简设计：只定义接口契约，不做类型限制
    每个具体工厂自行决定返回什么类型的模型
    """

    @abstractmethod
    def generate(self):
        """
        生成模型实例
        
        Returns:
            具体类型的模型实例，由子类决定
        """
        pass


class ChatModelFactory(BaseModelFactory):
    """
    聊天模型工厂
    返回类型：BaseChatModel
    """
    
    def generate(self) -> BaseChatModel:
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ModelInitializationError("缺少 OPENAI_API_KEY")
        
        return init_chat_model(
            model=rag_conf['chat_model_name'],
            model_provider="openai",
            base_url=os.getenv("OPENAI_BASE_URL"),
            api_key=api_key
        )


class EmbeddingsFactory(BaseModelFactory):
    """
    嵌入模型工厂
    返回类型：Embeddings
    """
    
    def generate(self) -> Embeddings:
        api_key = os.getenv("DASHSCOPE_API_KEY")
        if not api_key:
            raise ModelInitializationError("缺少 DASHSCOPE_API_KEY")
        
        return DashScopeEmbeddings(
            dashscope_api_key=api_key,
            model=rag_conf['embedding_model_name']
        )


@lru_cache(maxsize=1)
def get_chat_model() -> BaseChatModel:
    """获取聊天模型（自动缓存）"""
    return ChatModelFactory().generate()


@lru_cache(maxsize=1)
def get_embedding_model() -> Embeddings:
    """获取嵌入模型（自动缓存）"""
    return EmbeddingsFactory().generate()


# 未来扩展示例：添加新模型只需3步
class VisionModelFactory(BaseModelFactory):
    """视觉模型工厂"""
    def generate(self) -> VisionModel:
        return VisionModel(...)

@lru_cache(maxsize=1)  
def get_vision_model() -> VisionModel:
    """获取视觉模型（自动缓存）"""
    return VisionModelFactory().generate()