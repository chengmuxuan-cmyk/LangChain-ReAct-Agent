## 1. 开发环境规范

### 1.1 系统环境
- 当前为Windows系统环境
- 使用Windows命令行语法
- 注意路径分隔符使用 `\` 而非 `/`
- 所有输出请用中文
### 2.文档要求

#### 任务记录格式
```markdown
## 任务：[任务名称] - [日期]
### 目标
[任务目标描述]

### 计划步骤
[ ] 1. [具体步骤]
    - 预期结果：
    - 风险评估：
[x] 2. [已完成步骤]
    - 完成时间：
    - 实际结果：

### 问题记录
1. [问题描述]
   - 原因：
   - 解决方案：
   - 经验总结：

### 里程碑
- [x] [已完成里程碑]
- [ ] [待完成里程碑]
```

## 3. 代码规范

### 3.1 API集成规范
- 业务逻辑与API配置解耦
- 统一使用OpenAI兼容格式
- 独立管理提示词模板
- 敏感信息使用环境变量

## 4. 工作流程规范

### 4.1 新功能开发流程
1. 需求文档分析
2. 技术方案设计
3. 编写测试用例
4. 功能实现
5. 测试验证
6. 文档更新

### 4.2 Bug修复流程
1. 问题复现与分析
2. 制定修复方案
3. 编写测试用例
4. 实施修复
5. 验证修复效果
6. 更新经验文档

### 4.3 代码审查要点
1. 类型安全
2. 错误处理
3. 测试覆盖
4. 代码风格
5. 性能影响


# Repository Guidelines


## Project Structure & Module Organization
`api/` contains the FastAPI app entrypoint (`api/main.py`), route handlers in `api/routes/`, and request/response models in `api/schemas/`. `rag/` holds the RAG pipeline, vector store integration, settings, and local persistence helpers. `tests/` contains API-facing checks, while `demo/` includes numbered sample scripts and sample data for manual experiments. Keep reference material in `docs/` and startup helpers in `scripts/`.

## Build, Test, and Development Commands
- `uv sync`: install and lock project dependencies from `pyproject.toml` and `uv.lock`.
- `.\scripts\start.ps1`: bootstrap dependencies and start the FastAPI server on `http://localhost:8000`.
- `uv run python -m api.main`: run the API directly without the PowerShell wrapper.
- `uv run python tests/test_api.py`: run the end-to-end API smoke script against a running local server.
- `uv run python -m rag.upload_document`: ingest documents into the local vector store.
- `uv run python -m rag.test_rag`: exercise the RAG flow from the command line.

## Coding Style & Naming Conventions
Use Python 3.12, 4-space indentation, and module-level imports grouped by standard library, third-party, then local packages. Follow the existing naming pattern: `snake_case` for modules, functions, and variables; `PascalCase` for classes and Pydantic models; uppercase for constants in `rag/settings.py`. Keep route modules focused on HTTP concerns and move retrieval or storage logic into `rag/`.

## Testing Guidelines
Add tests under `tests/` for API behavior and near the module in `rag/` only when the test is tightly coupled to that component. Name test files `test_*.py` and test functions `test_*`. Prefer small, runnable checks over large fixtures. Before opening a PR, start the server and run `uv run python tests/test_api.py`; for retrieval changes, also run `uv run python -m rag.test_rag`.

## Commit & Pull Request Guidelines
This repository currently has no usable Git history, so there is no stable commit convention to copy yet. Use short, imperative commit subjects such as `Add streaming chat error handling`. Keep PRs scoped, describe the behavior change, list commands you ran, and note any `.env` or sample-data prerequisites. Include request/response examples or screenshots when API docs or demos change.

## Security & Configuration Tips
Store secrets in `.env`; do not hardcode API keys in source, demos, or tests. Treat `rag/chroma_db/`, `rag/history/`, and similar generated data as local artifacts, not reviewed source. When changing configuration defaults, document required environment variables in `README.md` alongside the code change.
