"""
文件处理模块

提供文档加载、清洗、去重和格式转换等工具函数。

主要功能：
- 文件MD5哈希计算（用于去重）
- 目录文件扫描（支持过滤文件类型）
- PDF和TXT文档加载
- 文本清洗（去除BOM、统一换行符、压缩空白等）
- QA问答格式文档拆分

使用场景：
- 知识库文档入库前的预处理
- FAQ文档的智能化拆分
- 文档去重判断
"""

import hashlib
import os
import re

from langchain_core.documents import Document

from utils.logger_handler import logger
from langchain_community.document_loaders import PyPDFLoader, TextLoader


def get_file_md5_hex(file_path: str):
    """
    计算文件的MD5哈希值，用于知识库增量入库时的去重判断
    
    Args:
        file_path: 文件的绝对路径
        
    Returns:
        str: MD5哈希值的十六进制字符串，如果文件不存在或读取失败则返回None
        
    Example:
        >>> md5 = get_file_md5_hex("data/uploads/document.pdf")
        >>> print(md5)
        'd41d8cd98f00b204e9800998ecf8427e'
        
    Note:
        - 使用4096字节分块读取，适合大文件处理
        - MD5相同表示文件内容完全一致，可用于跳过重复上传
    """
    # 检查文件是否存在
    if not os.path.exists(file_path):
        logger.error(f"文件不存在: {file_path}")
        return None
    
    # 检查是否为文件（而非目录）
    if not os.path.isfile(file_path):
        logger.error(f"路径不是一个文件: {file_path}")
        return None
    
    # 创建MD5对象
    md5_obj = hashlib.md5()
    chunk_size = 4096  # 每次读取4KB，平衡内存使用和效率
    
    try:
        # 以二进制模式打开文件，逐块读取并更新MD5
        with open(file_path, 'rb') as f:
            while chunk := f.read(chunk_size):
                md5_obj.update(chunk)
            md5_hex = md5_obj.hexdigest()
            return md5_hex
    except Exception as e:
        logger.error(f"计算文件{file_path}md5失败, {str(e)}")
        return None


def listdir_with_allowed_type(path, allowed_types):
    """
    递归扫描目录，只返回允许后缀的文件
    
    Args:
        path: 要扫描的目录路径
        allowed_types: 允许的文件后缀元组，如 ('.pdf', '.txt')
        
    Returns:
        tuple: 排序后的文件绝对路径元组
        
    Example:
        >>> files = listdir_with_allowed_type("data/uploads", ('.pdf', '.txt'))
        >>> print(files)
        ('/path/to/file1.pdf', '/path/to/file2.txt')
        
    Note:
        - 使用 os.walk 递归遍历所有子目录
        - _ 是占位符变量名，表示"这个值我们暂时不需要/不会使用"
        - 返回结果为排序后的元组，保证顺序稳定
    """
    files = []
    
    # 检查路径是否为目录
    if not os.path.isdir(path):
        logger.error(f"路径不是一个目录: {path}")
        return tuple()
    
    # 递归遍历目录树
    # root: 当前遍历的目录路径
    # _: 子目录列表（不使用）
    # filenames: 当前目录下的文件名列表
    for root, _, filenames in os.walk(path):
        for filename in filenames:
            # 只保留指定后缀的文件
            if filename.endswith(allowed_types):
                files.append(os.path.join(root, filename))

    # 返回排序后的元组，保证结果顺序稳定
    return tuple(sorted(files))


def pdf_loader(file_path, password=None):
    """
    加载PDF文件并转换为LangChain Document列表
    
    Args:
        file_path: PDF文件的绝对路径
        password: PDF密码（可选），用于加密的PDF文件
        
    Returns:
        list[Document]: LangChain文档对象列表，每个对象包含page_content和metadata
        
    Example:
        >>> docs = pdf_loader("data/sample.pdf")
        >>> print(len(docs))  # PDF页数
        >>> print(docs[0].page_content[:100])  # 第一页前100字符
    """
    return PyPDFLoader(file_path=file_path, password=password).load()


def txt_loader(file_path):
    """
    加载UTF-8编码的文本文件并转换为LangChain Document列表
    
    Args:
        file_path: TXT文件的绝对路径
        
    Returns:
        list[Document]: LangChain文档对象列表
        
    Example:
        >>> docs = txt_loader("data/sample.txt")
        >>> print(docs[0].page_content[:200])  # 文件内容前200字符
    """
    return TextLoader(file_path, encoding="utf-8").load()


def clean_text(text: str) -> str:
    """
    执行轻量级文本清洗，统一空白、换行和特殊字符
    
    清洗步骤：
    1. 移除BOM标记（\ufeff）和全角空格（\u3000）
    2. 统一换行符为 \n
    3. 压缩连续的空白字符和制表符为单个空格
    4. 清理换行符周围的多余空格
    5. 将3个及以上连续换行符压缩为2个（保留段落分隔）
    6. 去除首尾空白
    
    Args:
        text: 原始文本内容
        
    Returns:
        str: 清洗后的文本
        
    Example:
        >>> raw = "Hello\r\n  World   \r\n\r\n\r\nTest"
        >>> cleaned = clean_text(raw)
        >>> print(cleaned)
        'Hello\nWorld\n\nTest'
    """
    if not text:
        return ""

    # 第1步：移除BOM标记和全角空格
    cleaned = text.replace("\ufeff", "").replace("\u3000", " ")
    
    # 第2步：统一换行符（Windows的\r\n和旧Mac的\r都转为\n）
    cleaned = cleaned.replace("\r\n", "\n").replace("\r", "\n")
    
    # 第3步：压缩连续的空白字符和制表符为单个空格
    cleaned = re.sub(r"[ \t]+", " ", cleaned)
    
    # 第4步：清理换行符周围的多余空格
    cleaned = re.sub(r" *\n *", "\n", cleaned)
    
    # 第5步：将3个及以上连续换行符压缩为2个（保留段落分隔）
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    
    # 第6步：去除首尾空白
    return cleaned.strip()


def normalize_documents(documents: list[Document]) -> list[Document]:
    """
    对一组文档执行统一清洗，并过滤掉空内容文档
    
    Args:
        documents: LangChain文档对象列表
        
    Returns:
        list[Document]: 清洗后的文档列表（已移除空文档）
        
    Example:
        >>> docs = [Document(page_content="  Hello  "), Document(page_content="")]
        >>> normalized = normalize_documents(docs)
        >>> print(len(normalized))  # 1（空文档被过滤）
        >>> print(normalized[0].page_content)  # "Hello"
    """
    normalized = []
    for document in documents:
        # 清洗文档内容
        cleaned = clean_text(document.page_content)
        
        # 过滤空内容文档
        if not cleaned:
            continue
        
        # 更新文档内容为清洗后的文本
        document.page_content = cleaned
        normalized.append(document)
    
    return normalized


def split_qa_documents(documents: list[Document]) -> list[Document]:
    """
    将FAQ/问答类长文本拆分成独立的"问题-答案"文档
    
    目的：提升知识库命中率，避免整个FAQ文件被当成长文切碎后难以匹配到具体问题。
    
    识别规则：
    - 问题必须以问号（？或?）结尾
    - 问题和答案之间用 "- " 分隔
    - 至少需要3个QA对才进行拆分，否则保留原文档
    
    Args:
        documents: 包含FAQ内容的LangChain文档列表
        
    Returns:
        list[Document]: 拆分后的独立QA文档列表
        
    Example:
        输入文档内容：
        ```
        1. **如何重置密码？**
        - 点击"忘记密码"链接
        
        2. **如何联系客服？**
        - 发送邮件至 support@example.com
        ```
        
        输出两个独立文档：
        - Document 1: "问题：如何重置密码？\n答案：点击"忘记密码"链接"
        - Document 2: "问题：如何联系客服？\n答案：发送邮件至 support@example.com"
        
    Note:
        - 正则表达式使用了多行模式和命名捕获组
        - 每个拆分出的文档会保留原metadata并添加qa_index字段
    """
    qa_documents = []
    
    # 编译正则表达式，匹配问答对格式
    # (?ms): 启用多行模式(m)和点号匹配所有字符模式(s)
    # (?P<question>...): 命名捕获组，捕获问题文本
    # (?P<answer>...): 命名捕获组，捕获答案文本
    pattern = re.compile(
        r"(?ms)(?:^|\n)(?:\d+\.\s*)?(?:\*\*)?(?P<question>[^\n？?]{3,}[？?])(?:\*\*)?\s*\n-\s*(?P<answer>.*?)(?=(?:\n(?:\d+\.\s*)?(?:\*\*)?[^\n？?]{3,}[？?](?:\*\*)?\s*\n-\s)|\Z)"
    )

    for document in documents:
        # 查找所有匹配的问答对
        matches = list(pattern.finditer(document.page_content))
        
        # 如果少于3个问答对，不进行拆分，直接保留原文档
        if len(matches) < 3:
            qa_documents.append(document)
            continue

        # 逐个提取问答对并创建独立文档
        for index, match in enumerate(matches):
            question = clean_text(match.group("question"))
            answer = clean_text(match.group("answer"))
            
            # 跳过空的问题或答案
            if not question or not answer:
                continue
            
            # 创建新的QA文档，格式为"问题：xxx\n答案：xxx"
            qa_documents.append(
                Document(
                    page_content=f"问题：{question}\n答案：{answer}",
                    metadata={**document.metadata, "qa_index": index},  # 保留原metadata并添加索引
                )
            )

    return qa_documents
