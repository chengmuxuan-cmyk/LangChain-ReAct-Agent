# LangChain ReAct Agent

这是一个基于 FastAPI、LangChain、ChromaDB 和 React 的知识库 Agent 项目。后端提供聊天、文档管理、设置和健康检查 API；前端提供可视化聊天、知识库上传和配置页面；`demo/` 目录保留为示例实验区，不参与主应用运行链路。

## 项目结构

```text
LangChain-ReAct-Agent\
├── api\                 # FastAPI 应用、路由、Schema 和 API 适配服务
│   ├── main.py
│   ├── routes\
│   ├── schemas\
│   └── services\
├── agent\               # ReAct Agent 入口、工具和中间件
├── rag\                 # RAG 检索、向量库加载和摘要服务
├── model\               # Chat / Embedding 模型工厂
├── config\              # Agent、RAG、Chroma、Prompt 配置
├── prompts\             # 系统提示词和 RAG 提示词模板
├── utils\               # 配置、文件、日志、路径等通用工具
├── frontend\            # React + Vite 前端
├── data\                # 默认知识库文件和外部 CSV 数据
├── tests\               # API smoke 测试脚本
├── demo\                # 示例脚本和历史 demo，主项目不依赖此目录
├── pyproject.toml
└── uv.lock
```

运行时生成内容会放到 `storage/`、`logs/`、`rag/chroma_db/` 等目录，这些目录已加入 `.gitignore`，可以随时重建，不应作为源码提交。前端依赖目录 `frontend\node_modules\` 和构建产物 `frontend\dist\` 也不提交。

## 环境准备

后端使用 Python 3.12 和 `uv`：

```powershell
uv sync
```

在项目根目录创建 `.env`：

```env
OPENAI_API_KEY=your_api_key_here
OPENAI_BASE_URL=https://api.deepseek.com/v1
DASHSCOPE_API_KEY=your_dashscope_key_here
```

模型名称在 `config\rag.yaml` 和 `config\agent.yaml` 中配置。默认聊天接口使用 OpenAI 兼容格式，Embedding 使用 DashScope。

前端依赖在 `frontend\` 目录安装：

```powershell
cd frontend
npm ci
```

## 启动方式

启动后端 API：

```powershell
uv run python -m api.main
```

后端默认地址：

- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`
- 健康检查: `http://127.0.0.1:8000/health/`

启动前端开发服务器：

```powershell
cd frontend
npm run dev
```

前端默认通过设置页连接 `http://127.0.0.1:8000`。

## 常用命令

后端编译检查：

```powershell
.\.venv\Scripts\python.exe -m compileall api agent rag model utils
```

API smoke 测试，需要先启动后端：

```powershell
uv run python tests\test_api.py
```

重建知识库索引可以通过前端“知识库”页面操作，也可以调用 API：

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/documents/rebuild
```

前端构建检查：

```powershell
cd frontend
npm run build
```

## 主要 API

- `GET /health/`：健康检查
- `GET /settings/`：读取前端应用设置
- `PUT /settings/`：更新前端应用设置
- `GET /chat/sessions`：获取会话列表
- `DELETE /chat/sessions/{session_id}`：删除会话
- `DELETE /chat/session/{session_id}`：清空会话
- `POST /chat/chat`：非流式聊天
- `POST /chat/chat/stream`：SSE 流式聊天
- `GET /documents/`：获取知识库文档列表
- `POST /documents/upload`：通过 JSON 上传文本
- `POST /documents/upload-file`：上传 `.txt` / `.md` 文件
- `DELETE /documents/{filename}`：删除知识库文档
- `POST /documents/rebuild`：重建知识库索引

## 注意事项

- `.env` 中的 API Key 不要提交。
- `storage/`、`logs/`、`frontend\node_modules\`、`frontend\dist\` 是本地运行产物。
