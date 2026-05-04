"""
配置加载器模块

负责从YAML配置文件中读取项目所需的各种配置信息，包括：
- RAG模型配置（LLM和Embedding模型名称）
- ChromaDB向量库配置（集合名称、文本切块参数等）
- 提示词模板路径配置
- Agent业务配置

所有配置在模块导入时自动加载为全局对象，方便其他模块直接使用。
"""

import yaml
from utils.path_tool import get_abs_path


def load_rag_config(config_path: str = get_abs_path("config/rag.yaml"), encoding: str = "utf-8"):
    """
    读取RAG模型相关配置
    
    Args:
        config_path: 配置文件路径，默认为 config/rag.yaml
        encoding: 文件编码，默认为 utf-8
        
    Returns:
        dict: 包含 chat_model_name 和 embedding_model_name 的配置字典
        
    Example:
        {
            "chat_model_name": "qwen-plus",
            "embedding_model_name": "text-embedding-v2"
        }
    """
    with open(config_path, encoding=encoding) as f:
        return yaml.safe_load(f)


def load_chroma_config(config_path: str = get_abs_path("config/chroma.yaml"), encoding: str = "utf-8"):
    """
    读取ChromaDB向量库与文本切块相关配置
    
    Args:
        config_path: 配置文件路径，默认为 config/chroma.yaml
        encoding: 文件编码，默认为 utf-8
        
    Returns:
        dict: 包含向量库和文本处理参数的配置字典
        
    Example:
        {
            "collection_name": "my_collection",
            "chunk_size": 500,
            "chunk_overlap": 50,
            "similarity_top_k": 3,
            "score_threshold": 0.7
        }
    """
    with open(config_path, encoding=encoding) as f:
        return yaml.safe_load(f)


def load_prompts_config(config_path: str = get_abs_path("config/prompt.yaml"), encoding: str = "utf-8"):
    """
    读取提示词模板路径配置
    
    Args:
        config_path: 配置文件路径，默认为 config/prompt.yaml
        encoding: 文件编码，默认为 utf-8
        
    Returns:
        dict: 包含各类提示词文件路径的配置字典
        
    Example:
        {
            "rag_prompt_path": "prompts/rag_prompt.txt"
        }
    """
    with open(config_path, encoding=encoding) as f:
        return yaml.safe_load(f)


def load_agent_config(config_path: str = get_abs_path("config/agent.yaml"), encoding: str = "utf-8"):
    """
    读取Agent业务配置
    
    Args:
        config_path: 配置文件路径，默认为 config/agent.yaml
        encoding: 文件编码，默认为 utf-8
        
    Returns:
        dict: 包含Agent使用的模型配置字典
        
    Example:
        {
            "chat_model_name": "qwen-plus",
            "embedding_model_name": "text-embedding-v2"
        }
    """
    with open(config_path, encoding=encoding) as f:
        return yaml.safe_load(f)


# ============================================================================
# 全局配置对象
# 在模块导入阶段自动加载，其他模块可直接使用
# ============================================================================

# RAG模型配置
rag_conf = load_rag_config()

# ChromaDB向量库配置
chroma_conf = load_chroma_config()

# 提示词路径配置
prompts_conf = load_prompts_config()

# Agent业务配置
agent_conf = load_agent_config()


if __name__ == '__main__':
    # 测试配置加载是否正常
    print("RAG配置:", rag_conf)
    print("Chroma配置:", chroma_conf)
    print("提示词配置:", prompts_conf)
    print("Agent配置:", agent_conf)
    print("\n聊天模型名称:", rag_conf['chat_model_name'])
