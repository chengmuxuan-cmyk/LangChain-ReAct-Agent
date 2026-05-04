"""
ReAct Agent主模块

实现基于LangGraph的ReAct（Reasoning + Acting）智能体，支持：
- 多工具调用（RAG问答、天气查询、用户数据检索等）
- 流式响应（逐token输出，提升用户体验）
- 会话事实提取（从历史消息中自动提取城市、用户ID等关键信息）
- 动态提示词切换（根据上下文选择不同prompt模板）
- 中间件增强（工具监控、日志记录等）

核心组件：
- create_agent: LangGraph Agent创建器
- 8个工具函数：来自agent_tools模块
- 3个中间件：来自middleware模块

配置来源：config/prompt.yaml（系统提示词）
依赖服务：RagSummarizeService（知识库问答）

使用示例：
    from agent.react_agent import ReactAgent
    agent = ReactAgent()
    messages = [{"role": "user", "content": "扫地机器人迷路怎么办"}]
    for chunk in agent.execute_stream(messages):
        print(chunk, end="", flush=True)
"""

import re
from typing import Iterable

from langchain.agents import create_agent
from model.factory import get_chat_model
from utils.prompt_loader import load_system_prompts
from agent.tools.agent_tools import (
    rag_summarize,
    get_weather,
    get_user_location,
    get_user_id,
    get_current_month,
    list_report_months,
    fetch_latest_external_data,
    get_user_profile,
    fetch_external_data,
    fill_context_for_report,
)
from agent.tools.middleware import monitor_tool, log_before_model, report_prompt_switch


class ReactAgent:
    """
    Agent主入口，负责组装模型、工具和会话级上下文
    
    这是整个ReAct Agent系统的核心类，封装了Agent的初始化和执行逻辑。
    
    Attributes:
        agent: LangGraph Agent实例
        COMMON_CITIES: 常见城市列表（用于事实提取）
        INVALID_CITY_VALUES: 无效城市值集合（避免误匹配）
        
    Example:
        >>> agent = ReactAgent()
        >>> messages = [
        ...     {"role": "user", "content": "北京今天天气怎么样"},
        ... ]
        >>> for chunk in agent.execute_stream(messages):
        ...     print(chunk, end="")
    """
    
    # 常见城市列表（用于从对话中提取城市信息）
    COMMON_CITIES = [
        "北京", "上海", "广州", "深圳", "杭州", "苏州", "南京", "成都", "重庆", "天津",
        "武汉", "西安", "长沙", "青岛", "宁波", "厦门", "郑州", "合肥", "福州", "济南",
    ]
    
    # 无效城市值集合（避免将疑问句中的词汇误认为城市）
    INVALID_CITY_VALUES = {"哪个城市", "什么城市", "哪座城市", "哪个市", "哪里", "哪儿"}

    def __init__(self):
        """
        初始化可流式执行的Agent
        
        创建LangGraph Agent实例，配置：
        1. 聊天模型（从model.factory获取）
        2. 系统提示词（从配置文件加载）
        3. 工具列表（9个Agent工具）
        4. 中间件（3个增强功能）
        
        Note:
            - 使用create_agent工厂函数创建Agent
            - middleware按顺序执行：monitor_tool -> log_before_model -> report_prompt_switch
            - Agent会自动管理工具调用和消息历史
        """
        self.agent = create_agent(
            model=get_chat_model(),  # 聊天模型（使用缓存）
            system_prompt=load_system_prompts(),  # 系统提示词
            tools=[
                rag_summarize,              # RAG知识库问答
                get_weather,                # 实时天气查询
                get_user_location,          # 获取用户城市
                get_user_id,                # 获取用户ID
                get_current_month,          # 获取当前月份
                list_report_months,         # 列出可用报告月份
                fetch_latest_external_data, # 获取最新使用记录
                get_user_profile,           # 获取用户画像
                fetch_external_data,        # 获取指定月份记录
                fill_context_for_report,    # 报告模式开关
            ],
            middleware=[
                monitor_tool,           # 工具调用监控
                log_before_model,       # 模型调用前日志
                report_prompt_switch,   # 动态提示词切换
            ],
        )

    @staticmethod
    def _normalize_messages(messages: Iterable[dict]) -> list[dict]:
        """
        过滤无效消息，只保留Agent能消费的user/assistant文本
        
        Args:
            messages: 原始消息列表（可能包含无效消息）
            
        Returns:
            list[dict]: 规范化后的消息列表
            
        过滤规则：
        1. 只保留role为"user"或"assistant"的消息
        2. 过滤空内容消息
        3. 去除首尾空白
        
        Example:
            >>> messages = [
            ...     {"role": "user", "content": "你好"},
            ...     {"role": "system", "content": "..."},  # 被过滤
            ...     {"role": "assistant", "content": ""},  # 被过滤
            ...     {"role": "user", "content": "  测试  "},
            ... ]
            >>> normalized = ReactAgent._normalize_messages(messages)
            >>> print(normalized)
            [{'role': 'user', 'content': '你好'}, {'role': 'user', 'content': '测试'}]
        """
        normalized = []
        for message in messages:
            role = message.get("role")
            content = (message.get("content") or "").strip()
            
            # 只保留user/assistant角色且有内容的消息
            if role not in {"user", "assistant"} or not content:
                continue
            
            normalized.append({"role": role, "content": content})
        
        return normalized

    @classmethod
    def _extract_session_facts(cls, messages: list[dict]) -> dict:
        """
        从历史消息里提取稳定事实
        
        这里优先抽取"城市""用户ID"这类对后续问答影响明显的信息，
        避免模型每次都重新向工具索取，提升多轮对话的一致性。
        
        Args:
            messages: 规范化后的消息列表
            
        Returns:
            dict: 提取的事实字典，如 {"city": "北京", "user_id": "U001"}
            
        提取策略：
        1. 直接匹配常见城市名
        2. 正则匹配"在/住在/来自/位于+城市名"模式
        3. 正则匹配"用户ID/ID/id+数字"模式
        
        Example:
            >>> messages = [
            ...     {"role": "user", "content": "我住在北京"},
            ...     {"role": "user", "content": "我的用户ID是U001"},
            ... ]
            >>> facts = ReactAgent._extract_session_facts(messages)
            >>> print(facts)
            {'city': '北京', 'user_id': 'U001'}
            
        Note:
            - 后提取的事实会覆盖先前提取的同类型事实
            - 避免将疑问句中的词汇误认为城市（如"哪个城市"）
        """
        facts = {}

        for message in messages:
            content = (message.get("content") or "").strip()
            if not content:
                continue

            # 策略1：直接匹配常见城市名
            for city in cls.COMMON_CITIES:
                if city in content:
                    facts["city"] = city

            # 策略2：正则匹配"在/住在/来自/位于+城市名"模式
            city_match = re.search(
                r"(?:在|住在|来自|位于)([^\s，。！？,.!?]{2,12}(?:市|县|区|北京|上海|广州|深圳|杭州|苏州|南京|成都|重庆|天津|武汉|西安|长沙|青岛|宁波|厦门|郑州|合肥|福州|济南))",
                content,
            )
            if city_match:
                candidate_city = city_match.group(1)
                # 排除无效城市值
                if candidate_city not in cls.INVALID_CITY_VALUES:
                    facts["city"] = candidate_city

            # 策略3：正则匹配"用户ID/ID/id+数字"模式
            user_id_match = re.search(r"(?:用户ID|ID|id)[：:\s]*([0-9]{3,})", content)
            if user_id_match:
                facts["user_id"] = user_id_match.group(1)

        return facts

    def execute_stream(self, messages: list[dict]):
        """
        执行一次带历史上下文的流式对话
        
        完整流程：
        1. 规范化消息（过滤无效消息）
        2. 提取会话事实（城市、用户ID等）
        3. 构建输入字典
        4. 设置runtime context（报告模式、会话事实）
        5. 流式执行Agent（逐token输出）
        6. 过滤非AIMessageChunk（不暴露工具调用等中间态）
        
        Args:
            messages: 原始消息列表，格式为 [{"role": "user", "content": "..."}]
            
        Yields:
            str: LLM生成的文本片段（逐token输出）
            
        Example:
            >>> agent = ReactAgent()
            >>> messages = [
            ...     {"role": "user", "content": "北京今天天气怎么样"},
            ... ]
            >>> for chunk in agent.execute_stream(messages):
            ...     print(chunk, end="", flush=True)
            北京今天的天气是...
            
        Runtime Context说明：
            - report: 是否为报告生成模式（默认False）
            - session_facts: 从历史消息中提取的事实字典
            
        输出过滤规则：
            1. 只输出AIMessageChunk类型（LLM生成的文本）
            2. 跳过包含tool_call_chunks或tool_calls的消息（工具调用参数）
            3. 只输出非空字符串内容
            
        Note:
            - 使用stream_mode="messages"实现逐token流式输出
            - values模式只在节点完成后输出完整状态（不适合前端实时显示）
            - 避免把工具调用参数等中间态暴露到UI
        """
        # 第1步：规范化消息
        normalized_messages = self._normalize_messages(messages)
        
        # 第2步：提取会话事实
        session_facts = self._extract_session_facts(normalized_messages)
        
        # 第3步：构建输入字典
        input_dict = {"messages": normalized_messages}

        # ====================================================================
        # 第4步：流式执行Agent
        # ====================================================================
        # runtime context用来传递"报告模式""会话事实"等跨轮共享信息
        # messages模式会按LLM token输出；values模式只在节点完成后输出完整状态
        for message_chunk, _metadata in self.agent.stream(
            input_dict,
            stream_mode="messages",  # 逐token流式输出
            context={
                "report": False,              # 默认非报告模式
                "session_facts": session_facts,  # 注入会话事实
            },
        ):
            # ====================================================================
            # 第5步：过滤输出（仅向前端输出自然语言token）
            # ====================================================================
            # 跳过非AIMessageChunk类型的消息
            if getattr(message_chunk, "type", "") != "AIMessageChunk":
                continue
            
            # 跳过包含工具调用的消息（避免暴露工具参数到UI）
            if getattr(message_chunk, "tool_call_chunks", None) or getattr(message_chunk, "tool_calls", None):
                continue
            
            # 提取文本内容
            content = message_chunk.content
            if isinstance(content, str) and content:
                yield content


if __name__ == '__main__':
    # 测试ReAct Agent
    agent = ReactAgent()
    
    # 测试问题
    test_messages = [
        {"role": "user", "content": "扫地机器人在我所在地区的气温下如何保养"},
    ]
    
    print("=" * 60)
    print("测试ReAct Agent流式输出:")
    print("=" * 60)
    
    # 流式输出
    for chunk in agent.execute_stream(test_messages):
        print(chunk, end="", flush=True)
    
    print("\n" + "=" * 60)
    print("测试完成")
