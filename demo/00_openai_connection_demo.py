"""
OpenAI API 连接示例

本文件演示如何使用 LangChain 连接和测试 OpenAI API（包括官方 OpenAI 和兼容接口）。
这是使用 LangChain 进行 AI 开发的第一步，确保 API 配置正确并能正常调用。

主要学习点：
1. 如何配置 OpenAI API 的环境变量
2. 如何使用 init_chat_model 初始化聊天模型
3. 如何测试官方 OpenAI API 连通性
4. 如何进行网络诊断（DNS、TCP、HTTP 等）
5. 如何处理常见的连接错误

前置准备：
- 在项目根目录创建 .env 文件
- 在 .env 文件中配置以下环境变量：
  OPENAI_API_KEY=your_api_key_here
  OPENAI_BASE_URL=https://api.openai.com/v1  # 或其他兼容接口的 URL
  OPENAI_MODEL=gpt-3.5-turbo  # 或 gpt-4, gpt-4o 等
"""

# 从 langchain.chat_models 导入 init_chat_model 函数
# 这是 LangChain 推荐的统一模型初始化接口，支持多种模型提供商
from langchain.chat_models import init_chat_model

# 导入操作系统相关模块，用于读取环境变量
import os
import time

# 从 dotenv 导入 load_dotenv，用于加载 .env 文件中的环境变量
from dotenv import load_dotenv

# 尝试导入 requests 库用于网络测试
try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False
    print("⚠️  警告：未安装 requests 库，网络诊断功能将不可用")
    print("   请运行: uv add requests\n")


def test_network_connectivity():
    """
    测试网络连通性，模拟 curl 的性能测试
    
    测试目标：
    1. 微软官网 (https://microsoft.com) - 验证基础网络是否正常
    2. ChatGPT 官网 (https://chatgpt.com) - 验证是否能访问 OpenAI 相关服务
    """
    if not HAS_REQUESTS:
        print("\n❌ 无法执行网络测试：缺少 requests 库")
        print("   请运行: uv add requests")
        return
    
    print("\n" + "=" * 60)
    print("🌐 网络连通性诊断")
    print("=" * 60)
    
    test_urls = [
        {
            "name": "谷歌官网",
            "url": "https://www.google.com",
            "description": "验证基础网络是否正常"
        },
        {
            "name": "ChatGPT 官网",
            "url": "https://chatgpt.com",
            "description": "验证是否能访问 OpenAI 相关服务"
        }
    ]
    
    for test in test_urls:
        print(f"\n{'─' * 60}")
        print(f"📍 测试目标: {test['name']}")
        print(f"   URL: {test['url']}")
        print(f"   说明: {test['description']}")
        print(f"{'─' * 60}")
        
        try:
            # 记录开始时间
            start_time = time.time()
            
            # 发送 GET 请求
            response = requests.get(
                test['url'],
                timeout=10,  # 10秒超时
                allow_redirects=True
            )
            
            # 计算总耗时
            total_time = time.time() - start_time
            
            # 显示结果
            print(f"\n✅ 连接成功！")
            print(f"   HTTP 状态码: {response.status_code}")
            print(f"   总耗时: {total_time:.3f}秒")
            
            if response.status_code == 200:
                print(f"   响应大小: {len(response.content)} bytes")
            else:
                print(f"   ⚠️  非 200 状态码，可能存在问题")
                
        except requests.exceptions.Timeout as e:
            print(f"\n❌ 连接超时")
            print(f"   错误类型: {type(e).__name__}")
            print(f"   错误信息: {str(e)[:200]}")
            print(f"   💡 可能原因:")
            print(f"      - 网络速度过慢或服务器响应缓慢")
            print(f"      - SSL 握手超时（可能需要代理）")
            print(f"      - 被防火墙拦截")
            print(f"      - 对于 chatgpt.com：在中国大陆需要科学上网")
            
        except requests.exceptions.ConnectionError as e:
            error_str = str(e).lower()
            print(f"\n❌ 连接失败")
            print(f"   错误类型: {type(e).__name__}")
            
            # 根据错误信息判断具体原因
            if 'dns' in error_str or 'name resolution' in error_str:
                print(f"   具体问题: DNS 解析失败")
                print(f"   💡 可能原因:")
                print(f"      - DNS 服务器配置问题")
                print(f"      - 域名不存在或被污染")
                print(f"      - 网络连接完全中断")
            elif 'proxy' in error_str or 'tunnel' in error_str:
                print(f"   具体问题: 代理连接失败")
                print(f"   💡 可能原因:")
                print(f"      - 代理服务器未启动或配置错误")
                print(f"      - 代理认证失败")
                print(f"      - 代理服务器无法访问目标网站")
            else:
                print(f"   错误信息: {str(e)[:200]}")
                print(f"   💡 可能原因:")
                print(f"      - 目标服务器无法访问")
                print(f"      - 防火墙/代理阻止连接")
                print(f"      - 需要科学上网（针对 chatgpt.com）")
            
        except Exception as e:
            print(f"\n❌ 未知错误")
            print(f"   错误类型: {type(e).__name__}")
            print(f"   错误信息: {str(e)[:200]}")