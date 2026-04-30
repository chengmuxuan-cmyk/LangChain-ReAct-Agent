# LangChain RAG Demo

一个用于学习和练习的最小 RAG 项目：FastAPI 提供接口，`rag/` 负责文档入库、向量检索、对话历史和 RAG 链组装。

## 项目结构

```text
LangChain-ReAct-Agent/
├── api/                  # FastAPI 应用与路由
│   ├── main.py
│   ├── routes/
│   └── schemas/
├── rag/                  # RAG 核心代码
│   ├── settings.py
│   ├── embeddings_service.py
│   ├── chat_model_service.py
│   ├── vector_store_service.py
│   ├── document_processor.py
│   ├── message_history.py
│   ├── rag_chain.py
│   ├── database_manager.py
│   ├── upload_document.py
│   └── test_rag.py
├── demo/                 # 学习 demo，主项目运行不依赖
│   ├── data/             # demo 示例资料
│   ├── history/          # demo 文件记忆数据
│   └── chroma_db/        # demo ChromaDB 数据
├── docs/
│   └── chat-demo.html    # 简单前端调试页面
├── scripts/
│   └── start.ps1         # Windows 启动脚本
├── tests/
│   └── test_api.py       # API 快速测试脚本
├── pyproject.toml
└── uv.lock
```

主项目运行时数据会写到 `rag/chroma_db/`、`rag/history/`、`rag/md5/`；demo 运行时数据会写到 `demo/chroma_db/`、`demo/history/`。这些运行时目录已放入 `.gitignore`。

## 快速开始

安装依赖：

```bash
uv sync
```

在项目根目录创建 `.env`：

```env
DASHSCOPE_API_KEY=your_api_key_here
DASHSCOPE_MODEL=text-embedding-v2

OPENAI_API_KEY=your_api_key_here
OPENAI_BASE_URL=https://api.deepseek.com/v1
OPENAI_MODEL=deepseek-chat
```

启动 API：

```powershell
.\scripts\start.ps1
```

或直接运行：

```bash
uv run python -m api.main
```

访问：

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
- 前端调试页: `docs/chat-demo.html`

## 常用命令

上传示例文档：

```bash
uv run python -m rag.upload_document
```

测试 RAG 问答：

```bash
uv run python -m rag.test_rag
```

重置向量库：

```bash
uv run python -m rag.database_manager
```

测试 API：

```bash
uv run python tests/test_api.py
```

## API

- `GET /health/`：健康检查
- `POST /documents/upload`：上传文本到知识库
- `POST /chat/chat`：非流式聊天
- `POST /chat/chat/stream`：SSE 流式聊天
- `DELETE /chat/session/{session_id}`：清空会话历史
