"""
FastAPI 应用主入口文件

📌 这是整个 API 服务的启动点，负责：
1. 创建 FastAPI 应用实例
2. 配置中间件（如跨域支持）
3. 注册所有路由模块
4. 管理应用的生命周期（启动/关闭）

🔗 访问 http://localhost:8000/docs 可以查看自动生成的 API 文档
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from api.routes import chat, documents, health, settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    应用生命周期管理器
    
    📌 作用：在应用启动和关闭时执行特定操作
    - yield 之前的代码：应用启动时执行
    - yield 之后的代码：应用关闭时执行
    
    Args:
        app: FastAPI 应用实例
    """
    # ========== 应用启动阶段 ==========
    print("=" * 60)
    print("RAG API 服务正在启动...")
    print("=" * 60)
    
    # yield 表示将控制权交给 FastAPI，应用开始运行
    yield
    
    # ========== 应用关闭阶段 ==========
    print("=" * 60)
    print("RAG API 服务正在关闭...")
    print("=" * 60)


# 创建 FastAPI 应用实例
app = FastAPI(
    title="RAG 知识库 API",
    description="基于 FastAPI + LangChain + ChromaDB 构建的 RAG API 服务",
    version="1.0.0",
    docs_url="/docs",      # Swagger UI 文档地址
    redoc_url="/redoc",    # ReDoc 文档地址
    lifespan=lifespan,     # 绑定生命周期管理器
)

# 添加跨域中间件 (CORS)
# 📌 允许前端从不同域名访问 API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],           # 允许所有来源（生产环境建议指定具体域名）
    allow_credentials=True,        # 允许携带认证信息
    allow_methods=["*"],           # 允许所有 HTTP 方法
    allow_headers=["*"],           # 允许所有请求头
)

# 注册路由模块
# 📌 每个 router 对应一组相关的 API 端点
app.include_router(chat.router)        # 聊天相关接口
app.include_router(documents.router)   # 文档管理接口
app.include_router(settings.router)    # 设置管理接口
app.include_router(health.router)      # 健康检查接口


@app.get("/")
async def root():
    """
    根路径欢迎接口
    
    Returns:
        dict: 包含 API 基本信息的字典
    """
    return {
        "message": "欢迎使用 RAG 知识库 API",
        "version": "1.0.0",
        "docs": "/docs",
        "redoc": "/redoc",
    }


if __name__ == "__main__":
    """
    直接运行此文件时启动开发服务器
    
    💡 使用方式：
    python api/main.py
    
    📌 参数说明：
    - host="0.0.0.0": 监听所有网络接口
    - port=8000: 服务端口
    - reload=True: 开启热重载（代码修改后自动重启）
    - log_level="info": 日志级别
    """
    import uvicorn
    uvicorn.run("api.main:app", host="0.0.0.0", port=8000, reload=True, log_level="info")
