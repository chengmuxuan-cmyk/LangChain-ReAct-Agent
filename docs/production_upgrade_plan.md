# LangChain-ReAct-Agent 生产化改造规划与差距分析

## 1. 目标与结论

本规划面向你提出的 8 个方向，先给出可执行顺序，再给出现状与改造清单。  
当前项目已经具备「最小可用 RAG + API + 简易前端演示」，但离生产可用还有明显差距，核心短板集中在：

1. 前端仍是单页 Demo，不具备完整的文档管理与会话管理体验。
2. RAG 仍是单路向量检索，缺少清洗、结构化切块、查询改写、扩召回、重排与质量评估闭环。
3. 会话历史虽持久化到文件，但缺少会话列表/元数据/权限/审计等生产能力。
4. 缺少数据库层（业务数据、会话索引、文档清单、任务状态）与可观测性。

## 2. 当前实现（已具备）

### 2.1 前后端

1. FastAPI 服务已可运行，包含健康检查、文档上传、聊天、流式聊天、清空会话接口。
2. 前端为 `docs/chat-demo.html`，支持基础聊天、SSE 接收、手动输入 `session_id`。
3. 文档接口当前以文本内容上传为主，`/documents/upload-file` 还是占位（未实现）。

### 2.2 RAG 主链路

1. 使用 `RecursiveCharacterTextSplitter` 按固定参数分块（`chunk_size/chunk_overlap`）。
2. 使用 ChromaDB 做向量存储与阈值检索（`similarity_score_threshold`）。
3. 支持多轮历史注入（`RunnableWithMessageHistory` + 文件存储）。
4. 支持基本去重（基于全文 MD5，文件级别）。

### 2.3 会话与存储

1. 会话消息落盘在 `rag/history/<session_id>` JSON 文件中。
2. 可通过 `DELETE /chat/session/{session_id}` 清空指定会话。
3. 向量库在 `rag/chroma_db`，MD5 记录在 `rag/md5/knowledge_md5.txt`。

## 3. 差距分析（对应你的 8 点）

### 3.1 前端项目化（你提到的 1、3、4）

现状：单 HTML Demo。  
差距：缺少工程化前端、页面路由、组件体系、状态管理、上传管理、会话侧栏、来源预览、操作反馈。  
建议：新建独立前端工程（`frontend/`），React + TypeScript + Vite，按模块拆分。

### 3.2 RAG 流程升级（你提到的 2、6）

现状：简单切块 + 单路向量检索 + 阈值过滤。  
差距：缺少清洗、FAQ切分、按类型分块、查询改写、扩召回、轻量重排、来源展示、片段预览、manifest 增量同步、陈旧切片清理。  
建议：升级为可配置的「检索编排流水线」，引入混合检索 + 重排 + 索引治理。

### 3.3 会话持久化管理与真实多轮（你提到的 4、5）

现状：已能把历史消息传给链路，但仅文件存储，前端无会话管理能力。  
差距：无会话列表、标题、最近访问、删除/归档、跨设备同步。  
建议：引入数据库会话模型，前端支持会话侧栏与本地缓存双层存储。

### 3.4 记忆能力（你提到的 7）

现状：只有短期会话历史（message history）。  
差距：无长期记忆抽取、无事实存储、无记忆召回策略。  
建议：在会话后处理增加 memory pipeline（事实抽取 -> 去重 -> 存储 -> 检索注入）。

### 3.5 数据库集成（你提到的 8）

现状：向量库和聊天历史都以本地文件为主。  
差距：无关系型库承载业务数据和管理数据。  
建议：接入 PostgreSQL，承载用户/会话/文档/任务/审计等核心表。

## 4. 先改哪些，再改哪些（推荐顺序）

## 阶段 A（先做，1-2 周）：稳定基础与接口契约

1. 固化 API 响应模型：聊天返回中加入 `references`、`retrieval_debug`、`latency_ms`。
2. 把 `/documents/upload-file` 做成可用接口（multipart、文件类型校验、大小限制）。
3. 增加文档管理 API：文档列表、删除、重建知识库、同步状态查询。
4. 把当前“伪流式”改为真实流式（`astream`）或明确改名为 chunk-stream。
5. 加入基础观测：请求日志、错误日志、检索命中统计、trace_id。

## 阶段 B（第二步，2-3 周）：前端项目落地

1. 新建 `frontend/`（React + TS + Vite + TanStack Query + Zustand/Redux）。
2. 页面模块：聊天页、文档管理页、系统设置页。
3. 聊天页能力：会话侧栏、新建会话、切换会话、删除会话、清空会话、来源卡片、片段展开预览。
4. 文档管理：上传、进度、状态、删除、重建知识库按钮、失败重试。
5. 本地持久化：会话草稿、本地最近会话、UI 状态恢复。

## 阶段 C（第三步，3-5 周）：RAG 精度专项

1. 文本清洗：编码修复、噪声清理、标题层级恢复、表格/FAQ 结构化。
2. 分块升级：按文档类型策略切块（FAQ、技术文档、长段落、表格）。
3. 查询改写：拼写纠错、术语扩展、意图改写、子问题拆分。
4. 扩召回：向量检索 + 关键词/BM25 + HyDE + MQE 多路召回。
5. 合并去重与重排：RRF/加权融合 + 轻量 Cross-Encoder 重排。
6. 来源展示：返回 chunk_id、source、section、offset、score、preview。
7. 索引治理：manifest 增量同步、陈旧切片清理、版本化重建。

## 阶段 D（第四步，2-4 周）：记忆与数据库

1. 引入 PostgreSQL：会话、消息、文档、索引任务、用户配置、审计日志。
2. 记忆模块（memory1 思路）：事实抽取、冲突消解、长期记忆检索注入。
3. 会话策略：短期窗口 + 长期记忆 + 检索上下文三层组合。
4. 数据安全：租户隔离、权限控制、敏感信息脱敏、删除策略。

## 阶段 E（第五步，持续）：生产保障

1. 评测集与离线评估：召回率、MRR、nDCG、答案可归因率。
2. 在线监控：时延、错误率、空召回率、重排命中率、成本监控。
3. 灰度与回滚：索引版本切换、模型路由策略、配置中心化。

## 5. 你关心的“切块和召回不精确”专项建议

1. 切块不要只靠固定长度：按标题层级和语义边界切，FAQ 单问单答切块。
2. chunk 增加结构元数据：`doc_id`、`section_path`、`chunk_type`、`updated_at`、`token_len`。
3. 查询侧做 Query Rewrite：原问题 + 同义扩展 + HyDE 假设答案并行检索。
4. 召回从单路改多路：向量 + BM25 + phrase 检索，再做融合。
5. 加轻量重排模型：先召回 30-80 条，再重排到 top-5/top-8 给 LLM。
6. 对 low-confidence 问题返回“证据不足”分支，减少幻觉回答。

## 6. 数据库与服务建议（生产形态）

1. PostgreSQL：会话、消息、文档清单、任务队列状态、用户配置。
2. Chroma/PGVector（二选一或并存）：向量检索主存。
3. Redis：会话热点缓存、短期上下文缓存、限流计数。
4. 对象存储（MinIO/S3）：原始文件与解析产物。
5. 后台任务队列（Celery/RQ/Arq）：异步入库、重建索引、增量同步。

## 7. 功能清单：现有 vs 待补全

| 模块 | 当前状态 | 生产目标 |
|---|---|---|
| 聊天 UI | 基础聊天框 | 会话侧栏、来源展示、片段预览、状态反馈 |
| 文档上传 | 文本上传可用 | 文件上传、批量管理、进度与失败重试 |
| 文档管理 | 基本缺失 | 列表、删除、重建、同步状态 |
| 会话管理 | 仅 `session_id` 手输 | 新建/切换/删除/持久化/跨端 |
| 多轮能力 | 已传历史消息 | 历史压缩 + 长期记忆融合 |
| 检索策略 | 单路向量检索 | 多路召回 + 重排 + 评测闭环 |
| 来源可解释 | 未结构化返回 | 引用来源 + 高亮片段 + 元数据 |
| 数据层 | 文件为主 | PostgreSQL + 向量库 + 缓存 |
| 生产运维 | 基础日志 | 监控告警、灰度、回滚、审计 |

## 8. 建议先落地的 MVP-Production 范围

如果希望最快进入可上线试运行，建议先做：

1. 前端工程化 + 会话侧栏 + 文档上传管理。
2. 后端增加文档管理 API 与来源结构化返回。
3. 检索先做到「查询改写 + 混合召回 + 轻量重排」。
4. 会话与文档元数据先落 PostgreSQL。
5. 加基础监控和错误追踪后再对外开放。

---

此文档基于当前代码现状生成，后续可以继续补一版「接口清单草案（OpenAPI）+ 数据库表结构草案 + 前端页面信息架构图」作为下一步实施输入。

## 9. 外部项目吸收（新增）

本节基于以下项目的公开 README/目录信息提炼：

1. `raga-ai-hub/RagaAI-Catalyst`
2. `Shubhamsaboo/awesome-llm-apps` 下 `rag_tutorials/knowledge_graph_rag_citations`
3. `infiniflow/ragflow`（`README_zh.md`）
4. `datawhalechina/all-in-rag`（重点）

### 9.1 从 all-in-rag 吸收（重点）

`all-in-rag` 的核心优势不是某一个“单点技巧”，而是完整知识体系和工程路线。对我们最有价值的是：

1. 端到端分层：数据准备 -> 索引构建 -> 检索优化 -> 生成集成 -> 系统评估。
2. 检索优化体系化：Hybrid Search、Query Construction、Query Rewriting/Routing、Advanced Retrieval。
3. 评测前置：明确把评估章节作为系统能力的一部分，而不是后补。
4. 高阶架构演进：包含 KG-RAG 与路由策略，适合你后续做 Agentic RAG。
5. 工程导向：强调性能调优、评测与生产实践，而非只停留在 demo。

对我们的落地动作（直接可执行）：

1. 在 `阶段 C` 增加 `检索策略配置中心`：把分块、召回、重排参数全部配置化。
2. 在 `阶段 E` 增加 `评测基线`：每次改检索必须跑固定评测集，禁止“拍脑袋”调参。
3. 增加 `Query Routing`：区分 FAQ、文档检索、数据库检索（Text2SQL）三种路径。
4. 为 KG-RAG 预留接口：先定义统一 `Retriever Protocol`，后面可插入图检索通道。

### 9.2 从 RAGFlow 吸收

`RAGFlow` 的价值在于“生产级 RAG 平台化能力”：

1. 文档理解和多格式处理能力强，支持复杂文档解析和多源同步。
2. 工作流可编排、支持多路召回与融合重排序。
3. 强调可解释性：引用快照与可追溯来源，降低幻觉。
4. 工程配套完整：Docker 化、依赖服务拆分、配置体系清晰。

对我们的落地动作：

1. 文档接入层从单文本扩展到多源同步（本地文件、S3/Notion 等）和统一 `connector` 抽象。
2. 检索链改成可编排 DAG：`clean -> chunk -> index -> retrieve -> rerank -> answer`。
3. 返回结构加入 `source_snapshot` 与 `source_path`，支持前端“来源片段展开预览”。
4. 部署层补齐：`docker-compose`（API + DB + Redis + Vector + Worker）。

### 9.3 从 knowledge_graph_rag_citations 吸收

该示例强调三点：多跳推理、可验证引用、推理链可视化。

对我们的落地动作：

1. 先做“轻量版可验证引用”：每条回答句子可映射到 chunk/source（不是只给文档名）。
2. 在 `retrieval_debug` 中返回 `reasoning_trace`：包括命中 chunk、重排前后位置、引用映射。
3. 增加 `Graph Retriever` 扩展位：
   当前先保留接口，不强行落 Neo4j；在“关系型问答占比高”的业务场景再开启。

### 9.4 从 RagaAI-Catalyst 吸收

`RagaAI-Catalyst` 更像“评测与观测平台”思路，亮点是：

1. Trace Management / Agentic Tracing：把复杂链路执行可视化。
2. Evaluation Management：基于数据集和指标做实验管理。
3. Guardrail / Red-teaming：把安全与稳健性前置。

对我们的落地动作：

1. 建立 `offline eval dataset`（问题、期望答案、证据）并固化指标（Faithfulness/Context Relevance/Recall）。
2. 记录每次回答的 trace：query rewrite 结果、召回列表、重排结果、最终引用。
3. 把 guardrail 纳入网关：敏感词、越权、注入检测、低置信拒答策略。

## 10. 更新后的优先级（结合外部项目后）

在原阶段 A-E 基础上，优先级微调如下：

1. `A0（新增）` 评测与观测先行（1 周）
   - 建立最小评测集 + trace 字段，不等功能全做完才评测。
2. `A` 接口契约与文档管理（1-2 周）
   - 先把引用结构、文档管理接口、重建接口稳定下来。
3. `B` 前端工程化（2-3 周）
   - 会话侧栏、来源卡片、片段预览、文档管理页一次打通。
4. `C` 检索精度（3-5 周）
   - 混合召回 + 重排 + 路由优先；KG-RAG 先预留接口。
5. `D` 记忆与数据库（2-4 周）
   - PostgreSQL + memory pipeline + 审计。
6. `E` 生产保障（持续）
   - 灰度、监控、成本、回滚。

## 11. 立即可补充到实施清单的新增项

1. API 响应新增字段：
   `references[]`, `source_snapshot`, `retrieval_debug`, `trace_id`, `latency_ms`, `confidence`.
2. 新增评测目录：
   `eval/datasets/`, `eval/metrics/`, `eval/reports/`。
3. 新增检索配置：
   `configs/retrieval.yaml`（chunk, recall, rerank, routing 阈值集中管理）。
4. 新增追踪日志模型：
   `query_trace`, `retrieval_trace`, `citation_trace` 三类落库。
5. 前端新增页面与组件：
   `sessions sidebar`, `sources panel`, `snippet preview drawer`, `knowledge rebuild action`.

## 12. 参考仓库链接

1. https://github.com/raga-ai-hub/RagaAI-Catalyst
2. https://github.com/Shubhamsaboo/awesome-llm-apps/tree/main/rag_tutorials/knowledge_graph_rag_citations
3. https://github.com/infiniflow/ragflow/blob/main/README_zh.md
4. https://github.com/datawhalechina/all-in-rag

## 13. 会话存储选型（新增）

针对“会话记录存 Redis 或 MySQL/PostgreSQL，还是本地文件”的判断，结论如下：

### 13.1 本地文件方案（当前实现）

优点：
1. 实现简单，开发成本低。
2. 单机小流量下可用，调试直观。
3. 单次读写可能很快（尤其在本机 SSD）。

限制：
1. 多实例部署难共享，扩容后会话不一致。
2. 并发写入存在竞争与覆盖风险。
3. 会话检索、统计、审计、权限控制能力弱。
4. 备份恢复、冷热分层、生命周期管理成本高。

适用场景：
1. 本地开发、Demo、单机试验环境。

### 13.2 Redis 方案

优点：
1. 低延迟，适合作为会话热数据存储。
2. 支持 TTL、过期策略，便于短期上下文管理。
3. 适合高并发读写和多实例共享。

限制：
1. 不适合作为唯一长期存档（合规、审计、复杂查询能力不足）。
2. 持久化策略需要额外治理（RDB/AOF、主从与故障切换）。

适用场景：
1. Prompt 组装时的最近 N 轮上下文缓存。
2. 会话状态、限流计数、短时临时数据。

### 13.3 MySQL/PostgreSQL 方案

优点：
1. 强持久化和事务一致性，适合生产主存。
2. 支持会话列表、筛选检索、统计分析、审计追踪。
3. 便于权限、租户隔离、数据治理与备份恢复。

限制：
1. 纯数据库直查直写在极高 QPS 下延迟可能高于 Redis。
2. 需要 schema 设计、索引调优和运维。

适用场景：
1. 会话与消息长期存储、审计与运营分析。

### 13.4 推荐方案（生产）

采用“Redis + MySQL/PostgreSQL”混合架构：

1. Redis：存会话热数据（最近 N 轮上下文、活跃会话状态）。
2. MySQL/PostgreSQL：存全量会话与消息（系统记录、审计、分析）。
3. 写入策略：优先写 Redis，异步批量落库；或关键路径双写并加幂等键。
4. 读取策略：优先读 Redis 热数据，miss 后回源数据库并回填缓存。

### 13.5 落地建议（与本项目对应）

1. 短期：保留文件方案用于开发环境，新增统一会话存储接口（`SessionStore`）。
2. 中期：实现 `RedisSessionStore` + `SqlSessionStore`，通过配置切换。
3. 生产：默认混合模式，关闭文件存储作为主路径，仅用于本地调试。
