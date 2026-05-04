"""
日志处理器模块

提供统一的日志记录功能，支持同时输出到控制台和文件。

主要特性：
- 双输出：控制台（实时观察）+ 文件（持久化记录）
- 分级记录：控制台默认INFO级别，文件默认DEBUG级别
- 自动创建日志目录
- 防止重复添加处理器（适用于Streamlit等热重载场景）
- 自定义日志格式：包含时间、模块名、级别、文件名、行号和消息

使用示例：
    from utils.logger_handler import logger
    logger.info("应用启动")
    logger.error("发生错误")
"""

from datetime import datetime
import logging
import os

from utils.path_tool import get_abs_path

# ============================================================================
# 日志目录配置
# ============================================================================

# 日志根目录：项目根目录下的 logs/ 文件夹
LOG_ROOT = get_abs_path('logs')
# 确保日志目录存在，如果不存在则自动创建
os.makedirs(LOG_ROOT, exist_ok=True)

# 默认日志格式：时间 - 模块名 - 级别 - 文件名:行号 - 消息
DEFAULT_LOG_FORMAT = logging.Formatter(
    '%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s'
)


def get_logger(
        name: str = "agent",
        console_level: int = logging.INFO,
        file_level: int = logging.DEBUG,
        log_file: str = None,
) -> logging.Logger:
    """
    创建全局logger，同时输出到控制台和日志文件
    
    Args:
        name: logger名称，用于区分不同模块的日志，默认为 "agent"
        console_level: 控制台日志级别，默认为 INFO（只显示重要信息）
        file_level: 文件日志级别，默认为 DEBUG（记录所有详细信息）
        log_file: 日志文件路径，如果为None则自动生成带时间戳的文件名
        
    Returns:
        logging.Logger: 配置好的logger对象
        
    Example:
        >>> logger = get_logger("my_module")
        >>> logger.info("这是一条信息日志")
        >>> logger.debug("这是一条调试日志")
        
    Note:
        - 控制台适合实时观察应用行为
        - 文件日志更适合排查线上问题或回溯历史
        - 已添加防重复处理器机制，避免在Streamlit重跑时重复打印
    """
    # 获取指定名称的logger实例
    logger = logging.getLogger(name)
    # 设置最低日志级别为DEBUG，确保能捕获所有级别的日志
    logger.setLevel(logging.DEBUG)

    # 检查是否已有处理器，避免重复添加
    # 这在Streamlit等会重新执行脚本的环境中特别重要
    if logger.handlers:
        return logger
    
    # =========================================================================
    # 控制台处理器：用于实时观察应用行为
    # =========================================================================
    console_handler = logging.StreamHandler()
    console_handler.setLevel(console_level)  # 设置控制台日志级别
    console_handler.setFormatter(DEFAULT_LOG_FORMAT)  # 设置日志格式
    logger.addHandler(console_handler)
    
    # =========================================================================
    # 文件处理器：用于持久化记录日志
    # =========================================================================
    if not log_file:
        # 如果未指定日志文件，自动生成带时间戳的文件名
        # f-string 让字符串能够嵌入变量和表达式，生成动态的文件名
        # 如果不写 f，花括号内容会被当作普通文本，导致文件名错误
        log_file = os.path.join(LOG_ROOT, f"{name}_{datetime.now().strftime('%Y%m%d%H%M%S')}.log")
    
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setLevel(file_level)  # 设置文件日志级别
    file_handler.setFormatter(DEFAULT_LOG_FORMAT)  # 设置日志格式
    logger.addHandler(file_handler)
    
    return logger


# ============================================================================
# 全局logger对象
# 其他模块可以直接导入使用：from utils.logger_handler import logger
# ============================================================================
logger = get_logger()


if __name__ == '__main__':
    # 测试日志功能
    logger.info("信息日志 - 这是正常运行的信息")
    logger.error("错误日志 - 这是错误信息")
    logger.debug("调试日志 - 这是详细的调试信息")
    logger.warning("警告日志 - 这是警告信息")