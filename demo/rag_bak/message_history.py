"""
会话消息历史存储（基于 JSON 文件）

📌 核心功能：
管理多轮对话的历史记录，让 AI 能够"记住"之前的对话内容

💾 存储方式：
- 每个会话对应一个 JSON 文件
- 文件路径：rag/history/{session_id}
- 格式：LangChain 标准消息格式

🔄 工作流程：
用户提问 → 加载历史 → 添加到提示词 → LLM 生成 → 保存新消息
"""
import json
import os
from datetime import datetime
from typing import Sequence
from langchain_core.chat_history import BaseChatMessageHistory
from langchain_core.messages import BaseMessage, message_to_dict, messages_from_dict
from demo.rag_bak import settings


class FileChatMessageHistory(BaseChatMessageHistory):
    """
    基于文件的聊天消息历史类
    
    📌 继承自 LangChain 的 BaseChatMessageHistory
    实现了标准的消息历史接口
    
    💡 为什么使用文件存储？
    - 简单可靠，无需额外数据库
    - 易于调试和备份
    - 适合中小规模应用
    """
    
    def __init__(self, session_id: str, storage_path: str = None):
        """
        初始化会话历史
        
        Args:
            session_id: 会话唯一标识符
            storage_path: 存储目录路径（默认使用配置中的路径）
            
        📁 文件结构：
        {storage_path}/
        ├── default          # 默认会话
        ├── session_001      # 会话 001
        └── session_002      # 会话 002
        """
        self.session_id = session_id
        self.storage_path = storage_path or settings.HISTORY_STORAGE_PATH
        self.file_path = os.path.join(self.storage_path, self.session_id)
        
        # 确保存储目录存在
        os.makedirs(self.storage_path, exist_ok=True)

    def add_messages(self, messages: Sequence[BaseMessage]) -> None:
        """
        添加消息到历史记录
        
        📌 实现逻辑：
        1. 读取现有消息
        2. 追加新消息
        3. 序列化并保存到文件
        
        Args:
            messages: 要添加的消息列表
            
        💡 LangChain 消息类型：
        - HumanMessage: 用户消息
        - AIMessage: AI 回复
        - SystemMessage: 系统消息
        """
        # 第一步：加载现有消息
        all_messages = list(self.messages)
        
        # 第二步：追加新消息
        all_messages.extend(messages)
        
        # 第三步：序列化为字典格式
        payload = [message_to_dict(message) for message in all_messages]
        
        # 第四步：保存到文件
        with open(self.file_path, "w", encoding="utf-8") as file:
            json.dump(payload, file, ensure_ascii=False, indent=2)

    @property
    def messages(self) -> Sequence[BaseMessage]:
        """
        获取所有历史消息
        
        📌 属性装饰器：像访问属性一样调用方法
        
        Returns:
            Sequence[BaseMessage]: 消息列表（按时间顺序）
            
        💡 异常处理：
        - 文件不存在：返回空列表
        - 解析失败：返回空列表（避免崩溃）
        """
        if not os.path.exists(self.file_path):
            return []
        
        try:
            with open(self.file_path, "r", encoding="utf-8") as file:
                raw = json.load(file)
            return messages_from_dict(raw)
        except Exception:
            return []

    def clear(self) -> None:
        """
        清空当前会话的所有消息
        
        📌 实现方式：
        写入空列表到文件（保留文件本身）
        
        💡 与删除文件的区别：
        - clear(): 清空内容，保留文件
        - delete_session(): 完全删除文件
        """
        if not os.path.exists(self.file_path):
            return
        
        with open(self.file_path, "w", encoding="utf-8") as file:
            json.dump([], file)


def get_session_history(session_id: str) -> FileChatMessageHistory:
    """
    获取会话历史实例（工厂函数）
    
    📌 用途：
    被 RunnableWithMessageHistory 调用，用于懒加载会话历史
    
    Args:
        session_id: 会话 ID
        
    Returns:
        FileChatMessageHistory: 会话历史对象
        
    💡 为什么需要工厂函数？
    LangChain 需要在每次对话时动态获取对应的历史对象
    """
    return FileChatMessageHistory(session_id)


def _session_title_from_messages(messages: list) -> str | None:
    for message in messages:
        if not isinstance(message, dict):
            continue

        message_type = message.get("type") or message.get("role")
        data = message.get("data") if isinstance(message.get("data"), dict) else {}
        content = data.get("content") or message.get("content")

        if message_type not in {"human", "user"} or not isinstance(content, str):
            continue

        title = " ".join(content.split())
        if not title:
            continue
        return title if len(title) <= 28 else f"{title[:28]}..."

    return None


def list_sessions(storage_path: str = None) -> list[dict]:
    """
    列出所有会话
    
    📌 返回信息：
    - session_id: 会话 ID（文件名）
    - message_count: 消息数量
    - updated_at: 最后更新时间
    
    Args:
        storage_path: 存储目录路径（可选）
        
    Returns:
        list[dict]: 会话信息列表（按更新时间倒序）
    """
    root = storage_path or settings.HISTORY_STORAGE_PATH
    os.makedirs(root, exist_ok=True)
    
    rows = []
    
    # 遍历存储目录
    for entry in os.scandir(root):
        if not entry.is_file():
            continue
        
        try:
            stat = entry.stat()
            
            # 读取消息计算数量
            with open(entry.path, "r", encoding="utf-8") as file:
                messages = json.load(file)
            message_count = len(messages) if isinstance(messages, list) else 0
            title = _session_title_from_messages(messages) if isinstance(messages, list) else None
            
            rows.append(
                {
                    "session_id": entry.name,
                    "title": title,
                    "message_count": message_count,
                    "updated_at": datetime.fromtimestamp(stat.st_mtime).isoformat(),
                }
            )
        except Exception:
            # 跳过无法读取的文件
            continue
    
    # 按更新时间倒序排列（最新的在前）
    rows.sort(key=lambda row: row["updated_at"], reverse=True)
    return rows


def delete_session(session_id: str, storage_path: str = None) -> bool:
    """
    删除指定会话（包括文件）
    
    Args:
        session_id: 要删除的会话 ID
        storage_path: 存储目录路径（可选）
        
    Returns:
        bool: True 表示删除成功，False 表示会话不存在
    """
    root = storage_path or settings.HISTORY_STORAGE_PATH
    file_path = os.path.join(root, session_id)
    
    if not os.path.exists(file_path):
        return False
    
    os.remove(file_path)
    return True
