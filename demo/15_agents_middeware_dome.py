"""
LangChain Agent 中间件（Middleware）使用示例

学习目标：
- 理解 LangChain Agent 的中间件机制
- 掌握 before/after 钩子函数的使用方法
- 了解 middleware 的执行时机和顺序
- 学习如何监控和拦截 Agent 的执行流程

应用场景：
- 日志记录和调试
- 权限验证和访问控制
- 请求/响应预处理
- 性能监控和指标收集
- 自定义业务逻辑注入

核心概念：
1. **中间件（Middleware）**：在 Agent 执行的关键节点插入自定义逻辑
2. **钩子函数（Hooks）**：特定事件触发时自动执行的函数
3. **执行顺序**：before_agent → before_model → 模型调用 → after_model → after_agent

技术要点：
- ⚠️ before/after 钩子适合简单的日志记录和监控
- ⚠️ wrap_model_call/wrap_tool_call 需要复杂的实现，谨慎使用
- ⚠️ 中间件函数可以接收 state 和 runtime 参数
- ⚠️ 中间件按注册顺序依次执行

运行方式：
    uv run python demo/15_agents_middeware_dome.py
"""

from openai import OpenAI
from dotenv import load_dotenv
import os
from langchain.tools import tool
from langchain.agents import create_agent, AgentState
from langchain.chat_models import init_chat_model
from langchain.messages import HumanMessage, AIMessage, SystemMessage
from langchain_community.embeddings import DashScopeEmbeddings
from langgraph.runtime import Runtime
from langchain.agents.middleware import (
    before_agent,
    after_agent,
    before_model,
    after_model,
    wrap_model_call,
    wrap_tool_call
)

# ============================================================================
# 第一步：加载环境变量
# ============================================================================
load_dotenv()

# ============================================================================
# 第二步：初始化大语言模型
# ============================================================================
# 使用 init_chat_model 初始化聊天模型
# 支持多种模型提供商（OpenAI、DeepSeek、通义千问等）
model = init_chat_model(
    model=os.getenv("OPENAI_MODEL"),  # 模型名称，从环境变量读取
    # 如果是 LangChain 不支持的模型，需要指定模型提供者
    # 这里使用 "openai" 是因为 DeepSeek 兼容 OpenAI API 规范
    model_provider="openai",
    base_url=os.getenv("OPENAI_BASE_URL"),  # API 基础 URL
    api_key=os.getenv("OPENAI_API_KEY")  # API 密钥
)

# ============================================================================
# 第三步：初始化 Embeddings 模型（备用，本示例未使用）
# ============================================================================
# 使用阿里云 DashScope 的文本嵌入模型
embeddingsModel = DashScopeEmbeddings(
    model=os.getenv("DASHSCOPE_MODEL"),  # text-embedding-v2
    dashscope_api_key=os.getenv("DASHSCOPE_API_KEY")
)

# ============================================================================
# 第四步：定义工具函数（Tools）
# ============================================================================
# 使用 @tool 装饰器将普通函数转换为 LangChain 工具
# 工具是 Agent 可以调用的外部功能，扩展了 LLM 的能力

@tool(description="获取天气信息，传入城市名称，返回字符串信息")
def get_weather(name: str) -> str:
    """
    获取指定城市的天气信息
    
    Args:
        name: 城市名称
        
    Returns:
        包含天气信息的字符串
    """
    return f"城市{name}的天气是晴朗，温度是20度"


@tool(description="获取股票信息，传入股票名称，返回字符串信息")
def get_info(name: str) -> str:
    """
    获取公司基本信息
    
    Args:
        name: 股票名称
        
    Returns:
        包含公司信息的字符串
    """
    return f"股票{name}是一家A股上市公司，专注于IT职业教育。"

# ============================================================================
# 第五步：定义中间件函数（Middleware）
# ============================================================================
# 中间件是在 Agent 执行的关键节点插入的自定义逻辑
# 可以用于日志记录、权限验证、数据转换等

# ----------------------------------------------------------------------------
# 5.1 before_agent - Agent 执行前的钩子
# ----------------------------------------------------------------------------
@before_agent
def log_before_agent(state: AgentState, runtime: Runtime) -> None:
    """
    在 Agent 开始执行前被调用
    
    用途：
    - 记录请求开始时间
    - 验证输入参数
    - 初始化监控指标
    - 权限检查
    
    Args:
        state: Agent 的当前状态，包含消息历史等信息
        runtime: 运行时对象，包含执行上下文
    """
    print("=" * 50)
    print("[before agent] Agent启动前的中间件处理")
    
    # 检查状态中是否包含消息
    if 'messages' in state:
        print(f"[before agent] 附带{len(state['messages'])}条消息")
        print("当前的消息列表：")
        
        # 遍历所有消息并打印摘要
        for msg in state['messages']:
            if hasattr(msg, 'content') and msg.content:
                # 只显示前50个字符，避免输出过长
                print(f"  - {type(msg).__name__}: {msg.content[:50]}...")
    
    print("=" * 50)


# ----------------------------------------------------------------------------
# 5.2 after_agent - Agent 执行后的钩子
# ----------------------------------------------------------------------------
@after_agent
def log_after_agent(state: AgentState, runtime: Runtime) -> None:
    """
    在 Agent 完成执行后被调用
    
    用途：
    - 记录请求结束时间和耗时
    - 清理资源
    - 保存结果
    - 发送通知
    
    Args:
        state: Agent 的最终状态
        runtime: 运行时对象
    """
    print("=" * 50)
    print("[after agent] Agent执行后的中间件处理")
    
    if 'messages' in state:
        print(f"[after agent] 附带{len(state['messages'])}条消息")
        print("当前的消息列表：")
        
        for msg in state['messages']:
            if hasattr(msg, 'content') and msg.content:
                print(f"  - {type(msg).__name__}: {msg.content[:50]}...")
    
    print("=" * 50)


# ----------------------------------------------------------------------------
# 5.3 before_model - 模型调用前的钩子
# ----------------------------------------------------------------------------
@before_model
def log_before_model(state: AgentState, runtime: Runtime) -> None:
    """
    在每次调用 LLM 模型前被调用
    
    用途：
    - 记录模型调用次数
    - 检查 Token 限制
    - 修改或增强提示词
    - 缓存检查
    
    注意：
    - Agent 可能会多次调用模型（例如：思考→调用工具→再思考）
    - 每次调用都会触发此钩子
    
    Args:
        state: 当前状态
        runtime: 运行时对象
    """
    print("=" * 50)
    print("[before model] 模型启动前的中间件处理")
    
    if 'messages' in state:
        print(f"[before model] 附带{len(state['messages'])}条消息")
        print("当前的消息列表：")
        
        for msg in state['messages']:
            if hasattr(msg, 'content') and msg.content:
                print(f"  - {type(msg).__name__}: {msg.content[:50]}...")
    
    print("=" * 50)


# ----------------------------------------------------------------------------
# 5.4 after_model - 模型调用后的钩子
# ----------------------------------------------------------------------------
@after_model
def log_after_model(state: AgentState, runtime: Runtime) -> None:
    """
    在每次 LLM 模型调用完成后被调用
    
    用途：
    - 记录模型响应
    - 提取工具调用信息
    - 检查结果质量
    - 更新监控指标
    
    注意：
    - 可以检查模型是否决定调用工具
    - 可以访问工具调用的详细参数
    
    Args:
        state: 包含模型响应的状态
        runtime: 运行时对象
    """
    print("=" * 50)
    print("[after model] 模型执行后的中间件处理")
    
    if 'messages' in state:
        print(f"[after model] 附带{len(state['messages'])}条消息")
        print("当前的消息列表：")
        
        for msg in state['messages']:
            if hasattr(msg, 'content') and msg.content:
                print(f"  - {type(msg).__name__}: {msg.content[:50]}...")
                
                # 检查是否有工具调用
                if hasattr(msg, 'tool_calls') and msg.tool_calls:
                    print(f"    🔧 工具调用：{msg.tool_calls}")
    
    print("=" * 50)


# ----------------------------------------------------------------------------
# 5.5 wrap_model_call - 包装模型调用（高级，已注释）
# ----------------------------------------------------------------------------
# ⚠️ 注意：wrap_model_call 是高级中间件，需要正确实现
# 它需要返回 ModelResponse 对象，而不是简单地传递请求
# 对于简单的日志记录，建议使用 before_model 和 after_model

# @wrap_model_call
# def log_model_call(request, runtime: Runtime):
#     """
#     包装整个模型调用过程
#     
#     用途：
#     - 完全控制模型调用逻辑
#     - 实现自定义重试机制
#     - 添加超时控制
#     - 实现模型路由（根据请求选择不同的模型）
#     
#     ⚠️ 警告：
#     - 必须返回 ModelResponse 对象
#     - 需要手动调用实际的模型 API
#     - 实现复杂，容易出错
#     - 建议仅在有特殊需求时使用
#     
#     Args:
#         request: ModelRequest 对象，包含模型调用的所有参数
#         runtime: 运行时对象
#         
#     Returns:
#         ModelResponse 对象，必须包含 result 属性
#     """
#     print("=" * 50)
#     print("[wrap model call] 模型调用前的中间件处理")
#     print(f"[wrap model call] 消息数量: {len(request.messages)}")
#     
#     if request.messages:
#         last_msg = request.messages[-1]
#         if hasattr(last_msg, 'content'):
#             print(f"[wrap model call] 最后一条消息: {last_msg.content[:50]}...")
#     
#     if request.tools:
#         print(f"[wrap model call] 可用工具: {[t.name for t in request.tools]}")
#     
#     print("=" * 50)
#     
#     # ⚠️ 这里需要实际调用模型并返回 ModelResponse
#     # 简单返回 request 会导致错误
#     return request


# ----------------------------------------------------------------------------
# 5.6 wrap_tool_call - 包装工具调用（高级，已注释）
# ----------------------------------------------------------------------------
# ⚠️ 注意：wrap_tool_call 同样是高级中间件

# @wrap_tool_call
# def log_tool_call(result, runtime: Runtime):
#     """
#     包装工具调用过程
#     
#     用途：
#     - 验证工具参数
#     - 实现工具调用的权限控制
#     - 添加工具调用的缓存
#     - 记录工具调用统计
#     
#     ⚠️ 警告：
#     - 需要正确处理 ToolCallResult 对象
#     - 实现相对复杂
#     - 建议优先使用其他钩子
#     
#     Args:
#         result: 工具调用结果对象
#         runtime: 运行时对象
#         
#     Returns:
#         处理后的工具调用结果
#     """
#     print("=" * 50)
#     print(f"[wrap tool call] {result.tool_call.name} 传参 {result.tool_call.args} 工具调用结果：{result}")
#     print("=" * 50)
#     return result

# ============================================================================
# 第六步：创建 Agent 并注册中间件
# ============================================================================
# 使用 create_agent 创建 Agent，并通过 middleware 参数注册中间件
# 中间件会按照注册的顺序依次执行

agent = create_agent(
    model=model,  # 大语言模型
    tools=[get_weather],  # 可用的工具列表
    # 注册中间件（按顺序执行）
    middleware=[
        log_before_agent,   # 1. Agent 开始前
        log_after_agent,    # 5. Agent 结束后
        log_before_model,   # 2. 模型调用前（可能多次）
        log_after_model,    # 3. 模型调用后（可能多次）
        # 注意：wrap_model_call 和 wrap_tool_call 需要复杂实现，暂时不使用
    ],
    system_prompt="你是一个AI助手，你需要根据用户的输入给出专业简洁的回答。"
)

# ============================================================================
# 第七步：准备测试消息
# ============================================================================
# 创建一个包含用户问题的消息列表
# 格式：[("角色", "内容")]
massage = [
    ("human", "杭州的天气如何？")
]

# ============================================================================
# 第八步：流式执行 Agent 并观察中间件的触发
# ============================================================================
# 使用 stream() 方法以流式方式执行 Agent
# stream_mode="values" 返回完整的状态快照，适合调试

print("\n🚀 开始执行 Agent...\n")

for state in agent.stream(
    {"messages": massage},
    # stream_mode 说明：
    # - "values": 状态快照模式，每个 chunk 包含完整的历史
    #   ✅ 适合开发调试，能看到完整执行流程
    # - "messages": Token 流模式，每个 chunk 只包含当前生成的 token
    #   ✅ 适合生产环境，实现打字机效果
    stream_mode="values"
):
    # 在 values 模式下，state 是包含完整消息历史的字典
    latest_message = state["messages"][-1]
    
    # 打印消息内容
    if hasattr(latest_message, 'content') and latest_message.content:
        print(f"\n{type(latest_message).__name__}: {latest_message.content}")
    
    # 打印工具调用信息
    if hasattr(latest_message, 'tool_calls') and latest_message.tool_calls:
        print("\n🔧 检测到工具调用：")
        for tool_call in latest_message.tool_calls:
            print(f"  - 工具名: {tool_call['name']}")
            print(f"  - 参数: {tool_call['args']}")
            print(f"  - ID: {tool_call['id']}")

print("\n✅ Agent 执行完成！")
print("\n💡 学习要点：")
print("  1. 中间件按注册顺序执行")
print("  2. before/after 钩子适合简单的监控和日志")
print("  3. wrap_* 中间件需要复杂实现，谨慎使用")
print("  4. 可以通过 state 访问完整的执行状态")
print("  5. runtime 提供执行上下文信息")
