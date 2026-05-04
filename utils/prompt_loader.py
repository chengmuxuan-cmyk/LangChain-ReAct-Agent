"""
提示词加载器模块

负责从配置文件中读取提示词模板路径，并加载对应的提示词文本内容。

主要功能：
- 根据配置键名动态加载提示词文件
- 统一的错误处理和日志记录
- 支持多种类型的提示词（系统提示、RAG总结、报告生成等）

配置文件位置：config/prompt.yaml
提示词文件位置：prompts/ 目录

使用示例：
    from utils.prompt_loader import load_system_prompts, load_rag_prompts
    system_prompt = load_system_prompts()
    rag_prompt = load_rag_prompts()
"""

from utils.config_handler import prompts_conf
from utils.path_tool import get_abs_path
from utils.logger_handler import logger


def _load_prompt(config_key: str, prompt_name: str) -> str:
    """
    按配置键读取指定提示词文件
    
    Args:
        config_key: 配置文件中的键名，如 "main_prompt_path"
        prompt_name: 提示词名称（用于日志和错误提示），如 "系统提示词"
        
    Returns:
        str: 提示词文件的完整文本内容
        
    Raises:
        KeyError: 配置文件中找不到指定的配置键
        Exception: 文件读取失败
        
    Example:
        >>> prompt_text = _load_prompt("rag_summarize_prompt_path", "RAG总结提示词")
        >>> print(prompt_text[:100])  # 打印前100字符
        
    Note:
        - 这是一个内部辅助函数，不直接对外暴露
        - 通过 prompts_conf 字典查找文件路径
        - 使用 get_abs_path 将相对路径转换为绝对路径
    """
    try:
        # 从配置字典中获取提示词文件的相对路径
        prompt_path = get_abs_path(prompts_conf[config_key])
    except KeyError as e:
        # 如果配置键不存在，记录错误并抛出异常
        logger.error(f"{prompt_name}路径未在配置文件中找到: {str(e)}")
        raise

    try:
        # 以UTF-8编码读取提示词文件
        with open(prompt_path, "r", encoding="utf-8") as f:
            return f.read()
    except Exception as e:
        # 如果文件读取失败，记录错误并抛出异常
        logger.error(f"加载{prompt_name}失败: {str(e)}")
        raise


def load_system_prompts():
    """
    读取主对话系统提示词
    
    Returns:
        str: 系统提示词的文本内容
        
    配置键：main_prompt_path
    用途：定义AI助手的行为规范、回答风格等系统级指令
    """
    return _load_prompt("main_prompt_path", "系统提示词")


def load_rag_prompts():
    """
    读取RAG总结提示词
    
    Returns:
        str: RAG总结提示词的文本内容
        
    配置键：rag_summarize_prompt_path
    用途：指导LLM如何基于检索到的文档片段生成答案
    """
    return _load_prompt("rag_summarize_prompt_path", "RAG总结提示词")


def load_report_prompts():
    """
    读取报告生成提示词
    
    Returns:
        str: 报告生成提示词的文本内容
        
    配置键：report_prompt_path
    用途：指导LLM生成结构化报告或总结
    """
    return _load_prompt("report_prompt_path", "报告提示词")


if __name__ == '__main__':
    # 测试提示词加载功能
    print("=" * 50)
    print("测试RAG总结提示词:")
    print("=" * 50)
    print(load_rag_prompts())
    
    print("\n" + "=" * 50)
    print("测试系统提示词:")
    print("=" * 50)
    print(load_system_prompts())
    
    print("\n" + "=" * 50)
    print("测试报告提示词:")
    print("=" * 50)
    print(load_report_prompts())
