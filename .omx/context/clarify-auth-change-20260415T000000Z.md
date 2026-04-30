## 任务：clarify the auth change - 2026-04-15
### 目标
把“auth change”澄清成可执行规格，明确它到底是：
- 给 FastAPI 服务接口增加访问认证
- 调整上游 LLM / embedding API key 管理方式
- 或同时涉及两者

### 计划步骤
[x] 1. 代码库预检与事实收集
    - 完成时间：2026-04-15
    - 实际结果：确认 `api/` 路由当前无鉴权依赖；现有认证相关代码主要是 `rag/chat_model_service.py` 读取 `.env` 中的 `OPENAI_API_KEY`
[ ] 2. 用户意图澄清
    - 预期结果：明确变更目标、范围、非目标、可自行决策边界
    - 风险评估：如果不澄清，容易把“服务接口认证”和“上游 API key 配置”混为一谈
[ ] 3. 形成 deep-interview 规格
    - 预期结果：产出 `.omx/specs/deep-interview-clarify-auth-change.md`
    - 风险评估：若验收标准不明确，后续计划和实现会偏航

### 问题记录
1. “auth change” 指向不明确
   - 原因：仓库中没有现成的 HTTP 鉴权实现，只有外部模型 API key 配置
   - 解决方案：先用一轮 intent-first 问题确认变更对象与目标
   - 经验总结：对 brownfield 仓库，先用代码证据缩小语义空间，再提问

### 里程碑
- [x] 已确认当前 API 路由默认裸开
- [x] 已确认上游模型调用依赖环境变量 API key
- [ ] 已确认本次 auth change 的真实目标
- [ ] 已形成执行前规格

### 已知事实
- `api/main.py` 注册了 `chat`、`documents`、`health` 路由，没有看到鉴权中间件
- `api/routes/chat.py`、`api/routes/documents.py`、`api/routes/health.py` 都未使用 `Depends` 或 token 校验
- `rag/chat_model_service.py` 通过 `OPENAI_API_KEY`、`OPENAI_BASE_URL`、`OPENAI_MODEL` 初始化上游聊天模型

### 可能意图假设
- 保护本地 FastAPI 接口，避免任意人访问上传/问答接口
- 规范或抽象上游模型供应商认证配置
- 两者一起做，但优先级未知

### 约束
- Windows 环境
- 输出语言使用中文
- 当前仍处于 requirements 澄清阶段，不直接实施修改

### 未知项
- 变更对象：服务接口、上游 API key、还是两者
- 认证方式：静态 Bearer Token、API Key Header、Basic Auth、会话制、或仅内网信任
- 保护范围：所有接口还是仅 `/documents/*`、`/chat/*`
- 非目标：哪些内容明确不改
- 决策边界：哪些细节可由代理自行决定
