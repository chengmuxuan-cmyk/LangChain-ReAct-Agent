"""
Agent中间件模块

提供LangGraph Agent执行过程中的拦截和增强功能，包括：
- 工具调用监控（记录日志、处理异常）
- 模型调用前日志记录
- 动态提示词切换（根据上下文选择不同prompt模板）

核心概念：
- @wrap_tool_call: 包装工具调用，统一处理日志和错误
- @before_model: 在模型调用前执行钩子函数
- @dynamic_prompt: 动态生成提示词，支持运行时切换

使用场景：
- 报告生成模式切换
- 会话事实注入
- 工具调用审计

配置来源：config/prompt.yaml（系统提示词、报告提示词）
"""

from typing import Callable
from utils.prompt_loader import load_system_prompts, load_report_prompts
from langchain.agents import AgentState
from langchain.agents.middleware import wrap_tool_call, before_model, dynamic_prompt, ModelRequest
from langchain.tools.tool_node import ToolCallRequest
from langchain_core.messages import ToolMessage
from langgraph.runtime import Runtime
from langgraph.types import Command
from utils.logger_handler import logger


@wrap_tool_call
def monitor_tool(
        # 请求的数据封装
        request: ToolCallRequest,
        # 执行的函数本身
        handler: Callable[[ToolCallRequest], ToolMessage | Command],
) -> ToolMessage | Command:
    """
    统一记录工具调用日志，并在必要时修改runtime context
    
    这是工具调用的监控中间件，所有Agent调用的工具都会经过此函数。
    
    Args:
        request: 工具调用请求对象，包含工具名称、参数等信息
        handler: 实际的工具处理函数
        
    Returns:
        ToolMessage | Command: 工具执行结果或命令
        
    工作流程：
    1. 记录工具名称和参数到日志
    2. 执行工具函数
    3. 检查是否为特殊工具（如fill_context_for_report）
    4. 如果是报告模式开关，设置runtime context标记
    5. 返回执行结果或错误消息
    
    Example:
        # 当Agent调用rag_summarize工具时：
        # [tool monitor]执行工具：rag_summarize
        # [tool monitor]传入参数：{'query': '扫地机器人迷路怎么办'}
        # [tool monitor]工具rag_summarize调用成功
        
    Note:
        - 如果工具执行失败，会捕获异常并返回友好的错误消息
        - fill_context_for_report是特殊的上下文开关工具，用于切换到报告生成模式
    """
    # 提取工具名称和参数
    tool_name = request.tool_call.get("name", "unknown_tool")
    tool_args = request.tool_call.get("args", {})
    
    # 记录工具调用信息
    logger.info(f"[tool monitor]执行工具：{tool_name}")
    logger.info(f"[tool monitor]传入参数：{tool_args}")

    try:
        # 执行工具函数
        result = handler(request)
        logger.info(f"[tool monitor]工具{tool_name}调用成功")

        # ====================================================================
        # 特殊工具处理：报告模式开关
        # ====================================================================
        # 报告模式不靠模型自己记忆，而是由专门工具显式打开上下文开关
        if tool_name == "fill_context_for_report":
            # 设置runtime context中的report标记为True
            # 这会触发@dynamic_prompt切换到报告专用提示词
            request.runtime.context["report"] = True

        return result
    except Exception as e:
        # 如果工具执行失败，记录错误并返回友好消息
        logger.error(f"工具{tool_name}调用失败，原因：{str(e)}", exc_info=True)
        return ToolMessage(
            content=f"工具{tool_name}调用失败：{str(e)}",
            tool_call_id=request.tool_call.get("id", tool_name),
        )


@before_model
def log_before_model(
        state: AgentState,          # 整个Agent智能体中的状态记录
        runtime: Runtime,           # 记录了整个执行过程中的上下文信息
):
    """
    在每轮模型调用前输出简要日志，方便定位对话链路
    
    这是模型调用前的钩子函数，用于调试和追踪Agent的执行流程。
    
    Args:
        state: Agent的当前状态，包含消息历史等
        runtime: 运行时上下文，包含自定义数据
        
    Returns:
        None: 不修改状态，仅记录日志
        
    记录内容：
    1. 当前消息总数
    2. 最后一条消息的类型和内容
    
    Example:
        # 日志输出：
        # [log_before_model]即将调用模型，带有5条消息。
        # [log_before_model]HumanMessage | 扫地机器人迷路怎么办
        
    Note:
        - 使用logger.debug记录详细内容，避免生产环境日志过多
        - 可以帮助排查Agent为何做出某个决策
    """
    # 记录消息总数
    logger.info(f"[log_before_model]即将调用模型，带有{len(state['messages'])}条消息。")

    # 记录最后一条消息的类型和内容（便于理解Agent看到的最新输入）
    logger.debug(f"[log_before_model]{type(state['messages'][-1]).__name__} | {state['messages'][-1].content.strip()}")

    return None


@dynamic_prompt
def report_prompt_switch(request: ModelRequest):
    """
    根据runtime context动态拼接主提示词、报告提示词和会话事实
    
    这是动态提示词生成器，在每次模型调用前执行，决定使用哪个prompt模板。
    
    Args:
        request: 模型请求对象，包含runtime context等信息
        
    Returns:
        str: 最终使用的提示词文本
        
    决策逻辑：
    1. 检查runtime context中是否有report标记
    2. 如果有，使用报告专用提示词（load_report_prompts）
    3. 否则，使用系统通用提示词（load_system_prompts）
    4. 无论哪种模式，都附加会话事实（session_facts）
    
    会话事实的作用：
    - 从历史对话中提取的稳定信息（如用户ID、城市等）
    - 显式注入到提示词中，降低模型遗忘概率
    - 格式："- key: value"列表
    
    Example:
        # 普通对话模式：
        # 返回：系统提示词 + 会话事实
        
        # 报告生成模式：
        # 返回：报告提示词 + 会话事实
        
        # 会话事实示例：
        # 已知会话事实：
        # - 用户ID: U001
        # - 城市: 北京
        # 请优先使用这些历史事实回答，不要忽略用户之前已经明确提到的信息。
        
    Note:
        - @dynamic_prompt装饰器确保每次模型调用前都重新评估提示词
        - 这是实现多场景切换的关键机制
    """
    # 检查是否为报告生成模式
    is_report = request.runtime.context.get("report", False)
    
    # 获取会话事实（从历史对话中提取的稳定信息）
    session_facts = request.runtime.context.get("session_facts", {})
    
    # 构建事实提示词
    facts_prompt = ""
    if session_facts:
        # 把历史中抽取出的稳定事实显式塞进提示词，降低模型遗忘概率
        fact_lines = [f"- {key}: {value}" for key, value in session_facts.items()]
        facts_prompt = "\n\n已知会话事实：\n" + "\n".join(fact_lines) + "\n请优先使用这些历史事实回答，不要忽略用户之前已经明确提到的信息。"
    
    # 根据模式选择提示词
    if is_report:
        # 报告生成场景，返回报告专用提示词
        return load_report_prompts() + facts_prompt

    # 普通对话场景，返回系统通用提示词
    return load_system_prompts() + facts_prompt
