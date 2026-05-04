"""
路径工具模块

为整个工程提供统一的绝对路径转换功能，确保在不同环境下都能正确定位项目文件。

主要功能：
- 获取项目根目录
- 将相对路径转换为绝对路径

使用场景：
- 配置文件路径解析
- 数据存储路径管理
- 日志文件路径生成
"""

import os


def get_project_root() -> str:
    """
    获取项目根目录
    
    通过当前文件（utils/path_tool.py）的位置向上回溯两层，定位到项目根目录。
    
    Returns:
        str: 项目根目录的绝对路径
        
    Example:
        >>> root = get_project_root()
        >>> print(root)
        'C:\\Users\\...\\LangChain-ReAct-Agent'
    """
    # 先拿到当前工具文件的绝对路径
    current_file = os.path.abspath(__file__)
    # 获取当前文件所在目录 (utils/)
    current_dir = os.path.dirname(current_file)
    # 向上一层得到项目根目录
    project_root = os.path.dirname(current_dir)
    return project_root


def get_abs_path(relative_path: str) -> str:
    """
    将项目内相对路径转换为绝对路径
    
    Args:
        relative_path: 相对于项目根目录的路径，如 "config/rag.yaml" 或 "data/uploads"
        
    Returns:
        str: 完整的绝对路径
        
    Example:
        >>> path = get_abs_path("config/rag.yaml")
        >>> print(path)
        'C:\\Users\\...\\LangChain-ReAct-Agent\\config\\rag.yaml'
        
        >>> data_dir = get_abs_path("data")
        >>> print(data_dir)
        'C:\\Users\\...\\LangChain-ReAct-Agent\\data'
    """
    project_root = get_project_root()
    # 拼接项目根目录和相对路径，并转换为绝对路径
    return os.path.abspath(os.path.join(project_root, relative_path))


if __name__ == '__main__':
    # 测试路径转换功能
    print("项目根目录:", get_project_root())
    print("\n测试路径转换:")
    print("data 目录:", get_abs_path('data'))
    print("config 目录:", get_abs_path('config'))
    print("配置文件:", get_abs_path('config/rag.yaml'))
