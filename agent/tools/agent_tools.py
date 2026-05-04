"""
Agent工具模块

定义ReAct Agent可调用的各种工具函数，包括：
- RAG知识库问答
- 实时天气查询
- 用户信息管理
- 外部数据查询（CSV格式的用户使用记录）

每个工具都使用 @tool 装饰器标记，并附带详细描述，
供LLM理解工具的用途和调用时机。

配置来源：config/agent.yaml
数据文件：data/external_data.csv（用户使用记录）

使用示例：
    from agent.tools.agent_tools import rag_summarize, get_weather
    result = rag_summarize.invoke("扫地机器人迷路怎么办")
    weather = get_weather.invoke("北京")
"""

import os.path
import csv
from datetime import datetime
import json
from typing import Dict
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import urlopen

from langchain_core.tools import tool
from rag.rag_service import RagSummarizeService
from utils.config_handler import agent_conf
from utils.path_tool import get_abs_path
from utils.logger_handler import logger

# ============================================================================
# 全局对象初始化
# ============================================================================

# RAG服务实例（用于知识库问答）
rag = RagSummarizeService()

# 外部数据存储字典（懒加载，首次访问时从CSV读取）
# 结构：{user_id: {month: {特征, 效率, 耗材, 对比}}}
external_data: Dict[str, Dict[str, dict]] = {}


def _request_json(base_url: str, params: dict) -> dict:
    """
    发起HTTP GET请求并解析JSON响应
    
    Args:
        base_url: API基础URL
        params: URL参数字典
        
    Returns:
        dict: 解析后的JSON数据
        
    Example:
        >>> data = _request_json("https://api.example.com", {"key": "value"})
        >>> print(data["result"])
        
    Note:
        - 超时时间设置为10秒
        - 自动处理UTF-8编码
    """
    # 构建完整URL（基础URL + 查询参数）
    url = f"{base_url}?{urlencode(params)}"
    
    # 发起请求并解析JSON
    with urlopen(url, timeout=10) as response:
        return json.loads(response.read().decode("utf-8"))


def _format_record(user_id: str, month: str, record: dict) -> str:
    """
    将结构化用户记录转换为适合模型消费的纯文本格式
    
    Args:
        user_id: 用户ID
        month: 月份（YYYY-MM格式）
        record: 记录字典，包含特征、效率、耗材、对比等字段
        
    Returns:
        str: 格式化后的文本记录
        
    Example:
        >>> record = {"特征": "大户型", "效率": "95%", "耗材": "正常"}
        >>> text = _format_record("U001", "2024-01", record)
        >>> print(text)
        用户ID: U001
        月份: 2024-01
        特征: 大户型
        效率: 95%
        耗材: 正常
    """
    parts = [f"用户ID: {user_id}", f"月份: {month}"]
    
    # 遍历各个字段，只添加非空值
    for key in ("特征", "效率", "耗材", "对比"):
        value = (record.get(key) or "").strip()
        if value:
            parts.append(f"{key}: {value}")
    
    return "\n".join(parts)


# ============================================================================
# Agent工具定义
# 每个工具都使用 @tool 装饰器，并提供description供LLM理解
# ============================================================================

@tool(description="从本地知识库中检索与扫地机器人相关的参考资料并总结返回。")
def rag_summarize(query: str):
    """
    知识库问答工具，直接代理到RAG服务
    
    Args:
        query: 用户问题
        
    Returns:
        str: RAG生成的答案（含引用来源）
        
    Example:
        >>> result = rag_summarize.invoke("扫地机器人迷路怎么办")
        >>> print(result)
        
    Note:
        - 这是最核心的工具，用于回答产品相关问题
        - 底层调用 RagSummarizeService.rag_summarize()
    """
    return rag.rag_summarize(query)


@tool(description="获取指定城市的实时天气信息，返回温度、体感温度、降水、风速等数据。")
def get_weather(city: str):
    """
    实时天气查询工具，通过Open-Meteo API获取天气数据
    
    工作流程：
    1. 地理编码：将城市名称转换为经纬度坐标
    2. 天气查询：根据坐标获取当前天气信息
    
    Args:
        city: 城市名称（如"北京"、"Shanghai"）
        
    Returns:
        str: 格式化的天气信息字符串
        
    Example:
        >>> weather = get_weather.invoke("北京")
        >>> print(weather)
        '北京, 中国 当前天气：晴；温度 25°C，体感 27°C，相对湿度 60%，降水 0 mm，风速 10 km/h。'
        
    Note:
        - 使用免费的Open-Meteo API（无需API Key）
        - 支持中文城市名（通过language=zh参数）
        - 如果城市不存在会返回友好提示
    """
    city = city.strip()
    if not city:
        return "城市不能为空。"

    try:
        # 第1步：地理编码（城市名 -> 经纬度）
        geocode_data = _request_json(
            "https://geocoding-api.open-meteo.com/v1/search",
            {"name": city, "count": 1, "language": "zh", "format": "json"},
        )
        results = geocode_data.get("results") or []
        if not results:
            return f"未查询到城市 {city} 的地理信息，请确认城市名称。"

        # 提取位置信息
        location = results[0]
        latitude = location["latitude"]
        longitude = location["longitude"]
        resolved_name = location.get("name", city)
        admin1 = location.get("admin1", "")  # 省级行政区
        country = location.get("country", "")

        # 第2步：查询实时天气
        weather_data = _request_json(
            "https://api.open-meteo.com/v1/forecast",
            {
                "latitude": latitude,
                "longitude": longitude,
                "current": ",".join(
                    [
                        "temperature_2m",           # 2米高度温度
                        "apparent_temperature",     # 体感温度
                        "relative_humidity_2m",     # 2米高度相对湿度
                        "precipitation",            # 降水量
                        "wind_speed_10m",           # 10米高度风速
                        "weather_code",             # 天气代码
                    ]
                ),
                "timezone": "auto",  # 自动使用时区
            },
        )
        current = weather_data.get("current") or {}
        if not current:
            return f"已定位到 {resolved_name}，但未获取到实时天气数据。"

        # 天气代码映射表（WMO Weather interpretation codes）
        weather_code_map = {
            0: "晴",
            1: "大部晴朗",
            2: "局部多云",
            3: "阴",
            45: "雾",
            48: "冻雾",
            51: "小毛毛雨",
            53: "毛毛雨",
            55: "强毛毛雨",
            61: "小雨",
            63: "中雨",
            65: "大雨",
            71: "小雪",
            73: "中雪",
            75: "大雪",
            80: "阵雨",
            81: "较强阵雨",
            82: "强阵雨",
            95: "雷暴",
        }
        
        # 获取天气描述
        weather_text = weather_code_map.get(current.get("weather_code"), "未知天气")
        
        # 构建位置文本
        location_text = ", ".join(filter(None, [resolved_name, admin1, country]))
        
        # 格式化输出
        return (
            f"{location_text} 当前天气：{weather_text}；"
            f"温度 {current.get('temperature_2m')}°C，"
            f"体感 {current.get('apparent_temperature')}°C，"
            f"相对湿度 {current.get('relative_humidity_2m')}%，"
            f"降水 {current.get('precipitation')} mm，"
            f"风速 {current.get('wind_speed_10m')} km/h。"
        )
    except URLError as e:
        logger.warning(f"天气查询失败: {str(e)}")
        return f"天气服务当前不可用，无法获取 {city} 的实时天气。"
    except Exception as e:
        logger.error(f"天气查询异常: {str(e)}", exc_info=True)
        return f"获取 {city} 天气时发生异常。"


@tool(description="获取当前会话绑定的城市名称。未绑定时明确返回未知，不允许编造。")
def get_user_location():
    """
    从环境变量中读取当前会话绑定的城市
    
    Returns:
        str: 城市名称或提示信息
        
    Example:
        >>> location = get_user_location.invoke()
        >>> print(location)
        '北京' 或 '当前会话未绑定城市信息，请让用户明确提供所在城市。'
        
    Note:
        - 从环境变量 AGENT_USER_CITY 读取
        - 如果未设置，返回明确的提示信息（不编造）
    """
    city = os.getenv("AGENT_USER_CITY", "").strip()
    if city:
        return city
    return "当前会话未绑定城市信息，请让用户明确提供所在城市。"


@tool(description="获取当前会话绑定的用户ID。未绑定时明确返回未知，不允许随机生成。")
def get_user_id():
    """
    从环境变量中读取当前会话绑定的用户ID
    
    Returns:
        str: 用户ID或提示信息
        
    Example:
        >>> user_id = get_user_id.invoke()
        >>> print(user_id)
        'U001' 或 '当前会话未绑定用户ID，请让用户明确提供用户ID。'
        
    Note:
        - 从环境变量 AGENT_USER_ID 读取
        - 同时触发外部数据加载（generate_external_data）
        - 验证用户ID是否在外部数据中存在
    """
    generate_external_data()  # 确保外部数据已加载
    user_id = os.getenv("AGENT_USER_ID", "").strip()
    if user_id and user_id in external_data:
        return user_id
    return "当前会话未绑定用户ID，请让用户明确提供用户ID。"


@tool(description="获取当前月份，格式为 YYYY-MM。")
def get_current_month():
    """
    返回当前月份，给报告类工具补默认时间参数
    
    Returns:
        str: 当前月份（YYYY-MM格式）
        
    Example:
        >>> month = get_current_month.invoke()
        >>> print(month)
        '2024-01'
        
    Note:
        - 用于报告生成时确定时间范围
        - 格式与CSV中的"时间"列保持一致
    """
    return datetime.now().strftime("%Y-%m")


def generate_external_data():
    """
    懒加载外部用户记录，只在首次需要时读取CSV文件
    
    数据结构：
    external_data = {
        "U001": {
            "2024-01": {
                "特征": "大户型",
                "效率": "95%",
                "耗材": "正常",
                "对比": "优于上月"
            },
            "2024-02": {...}
        },
        "U002": {...}
    }
    
    CSV文件格式：
    用户ID,时间,特征,清洁效率,耗材,对比
    U001,2024-01,大户型,95%,正常,优于上月
    
    Raises:
        FileNotFoundError: 如果外部数据文件不存在
        
    Note:
        - 使用 utf-8-sig 编码（兼容Excel导出的CSV）
        - 跳过空行和无效记录
        - 全局缓存，避免重复读取
    """
    # 如果已加载，直接返回
    if external_data:
        return
    
    # 获取CSV文件路径
    external_data_path = get_abs_path(agent_conf["external_data_path"])
    if not os.path.exists(external_data_path):
        raise FileNotFoundError(f"外部数据文件{external_data_path}不存在")

    # 读取CSV文件
    with open(external_data_path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            user_id = (row.get("用户ID") or "").strip()
            month = (row.get("时间") or "").strip()
            
            # 跳过无效记录
            if not user_id or not month:
                continue

            # 初始化用户字典
            if user_id not in external_data:
                external_data[user_id] = {}

            # 存储该月份的记录
            external_data[user_id][month] = {
                "特征": (row.get("特征") or "").strip(),
                "效率": (row.get("清洁效率") or "").strip(),
                "耗材": (row.get("耗材") or "").strip(),
                "对比": (row.get("对比") or "").strip(),
            }


@tool(description="列出指定用户有哪些可查询的报告月份。")
def list_report_months(user_id: str):
    """
    返回某个用户有哪些可查询的月份
    
    Args:
        user_id: 用户ID
        
    Returns:
        str: 可用月份列表或提示信息
        
    Example:
        >>> months = list_report_months.invoke({"user_id": "U001"})
        >>> print(months)
        '用户 U001 可查询月份：2024-01, 2024-02, 2024-03'
    """
    generate_external_data()
    months = sorted(external_data.get(user_id, {}).keys())
    if not months:
        return f"未找到用户 {user_id} 的可用报告月份。"
    return f"用户 {user_id} 可查询月份：{', '.join(months)}"


@tool(description="获取指定用户最近一个月的使用记录。")
def fetch_latest_external_data(user_id: str):
    """
    返回某个用户最新一期的使用记录
    
    Args:
        user_id: 用户ID
        
    Returns:
        str: 格式化后的最新记录或提示信息
        
    Example:
        >>> record = fetch_latest_external_data.invoke({"user_id": "U001"})
        >>> print(record)
        用户ID: U001
        月份: 2024-03
        特征: 大户型
        效率: 96%
        耗材: 正常
        对比: 优于上月
    """
    generate_external_data()
    if user_id not in external_data:
        return f"未找到用户 {user_id} 的使用数据。"

    # 获取最新月份（按字母排序后取最后一个）
    latest_month = sorted(external_data[user_id].keys())[-1]
    return _format_record(user_id, latest_month, external_data[user_id][latest_month])


@tool(description="获取指定用户的基础画像和最近记录摘要。")
def get_user_profile(user_id: str):
    """
    返回用户画像和最近记录摘要，适合做报告前的概览
    
    Args:
        user_id: 用户ID
        
    Returns:
        str: 用户画像、可查询月份和最新记录摘要
        
    Example:
        >>> profile = get_user_profile.invoke({"user_id": "U001"})
        >>> print(profile)
        用户 U001 的基础画像：大户型。
        可查询月份：2024-01, 2024-02, 2024-03。
        最近一期记录摘要：
        用户ID: U001
        月份: 2024-03
        特征: 大户型
        ...
    """
    generate_external_data()
    user_records = external_data.get(user_id)
    if not user_records:
        return f"未找到用户 {user_id} 的画像信息。"

    # 获取所有月份和最新记录
    months = sorted(user_records.keys())
    latest_month = months[-1]
    latest_record = user_records[latest_month]
    feature = latest_record.get("特征") or "未知"
    
    return (
        f"用户 {user_id} 的基础画像：{feature}。\n"
        f"可查询月份：{', '.join(months)}。\n"
        f"最近一期记录摘要：\n{_format_record(user_id, latest_month, latest_record)}"
    )


@tool(description="获取指定用户在指定月份的使用记录。")
def fetch_external_data(user_id: str, month: str):
    """
    返回指定用户在指定月份的记录；如果没有该月份则降级到最近月份
    
    Args:
        user_id: 用户ID
        month: 月份（YYYY-MM格式）
        
    Returns:
        str: 格式化后的记录或降级提示
        
    Example:
        >>> record = fetch_external_data.invoke({"user_id": "U001", "month": "2024-02"})
        >>> print(record)
        用户ID: U001
        月份: 2024-02
        特征: 大户型
        ...
        
    Note:
        - 如果指定月份不存在，会自动降级到最新月份
        - 记录警告日志以便追踪降级行为
    """
    generate_external_data()
    if user_id not in external_data:
        logger.warning(f"未能检索到用户{user_id}的使用数据")
        return "未检索到该用户的使用数据。"

    try:
        # 尝试获取指定月份的记录
        return _format_record(user_id, month, external_data[user_id][month])
    except KeyError:
        # 如果月份不存在，降级到最新月份
        available_months = sorted(external_data[user_id].keys())
        if available_months:
            latest_month = available_months[-1]
            logger.warning(
                f"未能检索到用户{user_id}在{month}的使用数据，降级为最近月份{latest_month}"
            )
            return (
                f"未检索到 {month} 数据，以下为最近月份 {latest_month} 的数据：\n"
                f"{_format_record(user_id, latest_month, external_data[user_id][latest_month])}"
            )

        logger.warning(f"用户{user_id}暂无任何月份使用数据")
        return "该用户暂无可用使用数据。"


@tool(description="为报告生成场景注入上下文标记，仅在生成个人使用报告前调用。")
def fill_context_for_report():
    """
    报告场景的上下文开关工具，本身不查数据，只负责触发prompt切换
    
    Returns:
        str: 确认消息
        
    Example:
        >>> result = fill_context_for_report.invoke({})
        >>> print(result)
        'fill_context_for_report已调用'
        
    Note:
        - 这是一个标记工具，用于告知Agent当前处于报告生成模式
        - Middleware会根据此调用切换到报告专用的prompt模板
        - 通常在生成个人使用报告前调用
    """
    return "fill_context_for_report已调用"
