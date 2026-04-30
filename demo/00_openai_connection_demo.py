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
                
        except requests.exceptions.DNSLookupError as e:
            print(f"\n❌ DNS 解析失败")
            print(f"   错误: {e}")
            print(f"   💡 可能原因:")
            print(f"      - DNS 服务器配置问题")
            print(f"      - 域名不存在或被污染")
            print(f"      - 网络连接完全中断")
            
        except requests.exceptions.ConnectionError as e:
            print(f"\n❌ 连接失败")
            print(f"   错误: {str(e)[:200]}")
            print(f"   💡 可能原因:")
            print(f"      - 目标服务器无法访问")
            print(f"      - 防火墙/代理阻止连接")
            print(f"      - 需要科学上网（针对 chatgpt.com）")
            
        except requests.exceptions.Timeout as e:
            print(f"\n❌ 连接超时")
            print(f"   错误: {e}")
            print(f"   💡 可能原因:")
            print(f"      - 网络速度过慢")
            print(f"      - 服务器响应缓慢")
            print(f"      - 被防火墙拦截")
            
        except Exception as e:
            print(f"\n❌ 未知错误")
            print(f"   错误: {e}")


def test_official_openai_api(api_key: str):
    """
    专门测试官方 OpenAI API (https://api.openai.com/v1) 的连通性
    
    Args:
        api_key: OpenAI API Key
    """
    print("\n" + "=" * 60)
    print("🔍 测试官方 OpenAI API (https://api.openai.com/v1)")
    print("=" * 60)
    
    official_base_url = "https://api.openai.com/v1"
    official_model = "gpt-3.5-turbo"
    
    print(f"API URL: {official_base_url}")
    print(f"Model: {official_model}")
    print("-" * 60)
    
    try:
        print("🔧 正在初始化模型...")
        model = init_chat_model(
            model=official_model,
            model_provider="openai",
            base_url=official_base_url,
            api_key=api_key
        )
        print("✅ 模型初始化成功！")
        
        print("\n🧪 正在发送测试请求...")
        test_message = "Hello! Please respond with 'OK' if you can receive this message."
        response = model.invoke(test_message)
        
        print("\n" + "=" * 60)
        print("✅ 官方 OpenAI API 连接成功！")
        print("=" * 60)
        print(f"测试消息: {test_message}")
        print(f"AI 回复: {response.content}")
        print("=" * 60)
        
        return True
        
    except Exception as e:
        print(f"\n❌ 官方 OpenAI API 连接失败！")
        print(f"错误信息: {e}")
        print("\n💡 可能的原因：")
        print("  1. API Key 无效或已过期")
        print("  2. 网络连接问题（可能需要科学上网）")
        print("  3. OpenAI 账户余额不足")
        print("  4. API Key 权限不足")
        print("  5. 地区限制（中国大陆无法直接访问）")
        return False


def test_custom_openai_api(api_key: str, base_url: str, model_name: str):
    """
    测试自定义 OpenAI 兼容 API
    
    Args:
        api_key: API Key
        base_url: API 基础 URL
        model_name: 模型名称
    """
    print("\n" + "=" * 60)
    print(f"🔍 测试自定义 OpenAI 兼容 API")
    print("=" * 60)
    
    print(f"API URL: {base_url}")
    print(f"Model: {model_name}")
    print("-" * 60)
    
    try:
        print("🔧 正在初始化模型...")
        model = init_chat_model(
            model=model_name,
            model_provider="openai",
            base_url=base_url,
            api_key=api_key
        )
        print("✅ 模型初始化成功！")
        
        print("\n🧪 正在发送测试请求...")
        test_message = "你好，请用一句话介绍你自己。"
        response = model.invoke(test_message)
        
        print("\n" + "=" * 60)
        print("✅ 自定义 API 连接成功！")
        print("=" * 60)
        print(f"测试消息: {test_message}")
        print(f"AI 回复: {response.content}")
        print("=" * 60)
        
        return True
        
    except Exception as e:
        print(f"\n❌ 自定义 API 连接失败！")
        print(f"错误信息: {e}")
        print("\n💡 可能的原因：")
        print("  1. API Key 不正确")
        print("  2. Base URL 地址错误或不可访问")
        print("  3. 模型名称不支持")
        print("  4. 服务提供商账户异常")
        return False


# ==================== 主程序 ====================
if __name__ == "__main__":
    # 加载环境变量
    load_dotenv()
    
    # 从环境变量读取配置
    api_key = os.getenv("OPENAI_API_KEY")
    custom_base_url = os.getenv("OPENAI_BASE_URL", "")
    custom_model = os.getenv("OPENAI_MODEL", "gpt-3.5-turbo")
    
    # 检查必要的配置
    if not api_key:
        raise ValueError(
            "❌ 未找到 OPENAI_API_KEY 环境变量！\n"
            "请在项目根目录创建 .env 文件，并添加：\n"
            "OPENAI_API_KEY=your_api_key_here"
        )
    
    print("=" * 60)
    print("📋 当前配置信息")
    print("=" * 60)
    print(f"API Key: {api_key[:8]}...{api_key[-4:]}")
    print(f"自定义 Base URL: {custom_base_url if custom_base_url else '(未设置)'}")
    print(f"自定义 Model: {custom_model}")
    print("=" * 60)
    
    # 循环测试模式
    while True:
        print("\n" + "=" * 60)
        print("请选择测试模式：")
        print("=" * 60)
        print("0. 仅测试网络连通性（推荐先执行）")
        print("1. 仅测试官方 OpenAI API (https://api.openai.com/v1)")
        print("2. 仅测试自定义 API")
        print("3. 两者都测试")
        print("4. 完整诊断（网络 + API）")
        print("q. 退出程序")
        
        choice = input("\n请输入选项 (0/1/2/3/4/q，默认4): ").strip().lower() or "4"
        
        # 退出条件00
        if choice == 'q' or choice == 'quit' or choice == 'exit':
            print("\n👋 感谢使用，再见！")
            break
        
        print("\n" + "=" * 60)
        
        if choice == "0":
            # 仅测试网络连通性
            test_network_connectivity()
            
        elif choice == "1":
            # 仅测试官方 API
            test_official_openai_api(api_key)
            
        elif choice == "2":
            # 仅测试自定义 API
            if not custom_base_url:
                print("\n⚠️  警告：未设置 OPENAI_BASE_URL 环境变量")
                custom_base_url = input("请手动输入 Base URL: ").strip()
            if not custom_model:
                custom_model = input("请手动输入 Model 名称 (默认 gpt-3.5-turbo): ").strip() or "gpt-3.5-turbo"
            
            test_custom_openai_api(api_key, custom_base_url, custom_model)
            
        elif choice == "3":
            # 两者都测试
            print("开始全面测试...")
            print("=" * 60)
            
            # 测试官方 API
            official_success = test_official_openai_api(api_key)
            
            # 测试自定义 API
            if custom_base_url:
                custom_success = test_custom_openai_api(api_key, custom_base_url, custom_model)
            else:
                print("\n⚠️  跳过自定义 API 测试（未配置 OPENAI_BASE_URL）")
                custom_success = False
            
            # 总结
            print("\n\n" + "=" * 60)
            print("📊 测试结果总结")
            print("=" * 60)
            print(f"官方 OpenAI API: {'✅ 成功' if official_success else '❌ 失败'}")
            print(f"自定义 API: {'✅ 成功' if custom_success else '❌ 失败'}")
            print("=" * 60)
            
            if not official_success and not custom_success:
                print("\n⚠️  所有测试均失败，请检查：")
                print("  - API Key 是否正确")
                print("  - 网络连接是否正常")
                print("  - 是否需要代理/科学上网")
                
        elif choice == "4":
            # 完整诊断：先测试网络，再测试 API
            print("🔍 开始完整诊断流程")
            print("=" * 60)
            
            # 第一步：网络连通性测试
            print("\n【第一步】网络连通性测试")
            test_network_connectivity()
            
            # 第二步：API 测试
            print("\n\n【第二步】API 连接测试")
            print("-" * 60)
            
            official_success = test_official_openai_api(api_key)
            
            if custom_base_url:
                custom_success = test_custom_openai_api(api_key, custom_base_url, custom_model)
            else:
                print("\n⚠️  跳过自定义 API 测试（未配置 OPENAI_BASE_URL）")
                custom_success = False
            
            # 最终总结
            print("\n\n" + "=" * 60)
            print("📊 完整诊断结果")
            print("=" * 60)
            print(f"网络连通性: 已测试（见上方详细结果）")
            print(f"官方 OpenAI API: {'✅ 成功' if official_success else '❌ 失败'}")
            print(f"自定义 API: {'✅ 成功' if custom_success else '❌ 失败'}")
            print("=" * 60)
            
            # 给出建议
            print("\n💡 诊断建议：")
            if not official_success:
                print("  - 如果谷歌官网能访问但 OpenAI API 失败 → 需要科学上网")
                print("  - 如果所有网站都无法访问 → 检查网络连接")
                print("  - 如果 ChatGPT 官网能访问但 API 失败 → 检查 API Key 或账户状态")
        
        else:
            print("\n⚠️  无效选项，请重新输入！")
        
        # 提示用户可以继续测试
        print("\n" + "-" * 60)
        print("💡 提示：您可以继续选择其他测试模式，或输入 'q' 退出")
