## Deep Interview Spec - clarify-frontend-ui-from-production-plan

### Metadata
- Profile：standard
- Rounds：7
- Final Ambiguity：0.18
- Threshold：0.20
- Context Type：brownfield
- Context Snapshot：`.omx/context/clarify-frontend-ui-from-production-plan-20260415T010000Z.md`
- Transcript：`.omx/interviews/clarify-frontend-ui-from-production-plan-20260415T011500Z.md`

### Clarity Breakdown
| 维度 | 分数 | 说明 |
|---|---:|---|
| Intent | 0.72 | 用户要先把前端从 Demo 升级为可实际联通使用的产品壳 |
| Outcome | 0.84 | 结果导向明确为“能跑起来并且和后端 API 接口连通” |
| Scope | 0.93 | 三页都进首版，且均需真实可用 |
| Constraints | 0.75 | 允许改 `api/` 和 `rag/`，以现有文档与项目结构为边界 |
| Success | 0.82 | 可运行、可访问、真实联通是核心验收标准 |
| Context | 0.90 | 已掌握现有 Demo、规划文档与后端缺口 |

### Intent
先基于 `docs/production_upgrade_plan.md` 把现有单页 Demo 升级为真正可运行的前端工程，并打通当前项目的核心使用流程，而不是继续停留在演示级界面。

### Desired Outcome
交付一个能运行的前端工程，至少包含聊天页面、文档管理页面、系统设置页面，并与后端 API 真正连通，用户可以直接完成核心操作，不依赖 UI 占位或假数据。

### In Scope
- 新建工程化前端，作为现有 `docs/chat-demo.html` 的升级形态
- 聊天页面：
  - 会话列表 / 新建 / 切换 / 删除 / 清空
  - 聊天发送与流式接收
  - 来源展示与片段预览的真实联动
- 文档管理页面：
  - 真实文件上传
  - 文档列表
  - 文档删除
  - 知识库重建或同步动作
- 系统设置页面：
  - 管理当前项目直接相关的设置项
  - 范围默认是当前分析出的设置：API 基础地址、默认检索阈值、是否显示来源/调试信息
- 为支撑三页真实可用，允许补齐必要的后端接口与底层逻辑
- 可修改范围包括 `api/` 与 `rag/`

### Out-of-Scope / Non-goals
- 只做 UI 骨架或纯静态页面
- 用假数据、假状态、假上传、假来源联动冒充真实能力
- 将系统设置页扩展成超出当前项目直接需要的大而全配置中心
- 一次性实现文档路线图中所有生产化阶段（数据库全面落地、评测平台、KG-RAG、完整运维体系等）

### Decision Boundaries
- OMX 可自行决定：
  - 前端具体组件拆分方式
  - 页面布局和交互细节
  - 为打通前端所需的 `api/` 与 `rag/` 层修改方案
  - 当前项目直接相关设置项的具体字段命名与存储方式
- OMX 不应自行扩大：
  - 不应把本轮扩成完整生产化改造
  - 不应把系统设置页扩成通用配置平台
  - 不应把可真实联通的要求降级成占位实现

### Constraints
- 需求来源以 `docs/production_upgrade_plan.md` 为主
- Windows 环境
- 输出语言为中文
- 现有后端并不完整，必须接受为前端补 API 与底层逻辑
- 验收核心是“能跑起来并且和后端 API 接口连通”

### Testable Acceptance Criteria
- `frontend/` 能独立启动运行
- 前端至少存在三个真实可访问页面：
  - 聊天页面
  - 文档管理页面
  - 系统设置页面
- 聊天页面与后端真实联通：
  - 能发起聊天请求
  - 能接收流式响应
  - 能管理会话
  - 能看到真实来源/片段联动
- 文档管理页面与后端真实联通：
  - 能上传文件
  - 能看到文档列表
  - 能删除文档
  - 能触发知识库重建或同步动作
- 系统设置页面与后端真实联通：
  - 能读取设置
  - 能保存设置
  - 设置项范围限定在当前项目直接相关项
- 为支撑上述能力，必要的 `api/` 与 `rag/` 改动已完成

### Assumptions Exposed + Resolutions
- 假设：用户可能只想先做聊天页
  - 结论：否，三页都进首版
- 假设：用户可接受 UI 先占位
  - 结论：否，关键能力都要真实可用
- 假设：后端不可动
  - 结论：否，允许修改 `api/`
- 假设：底层 `rag/` 不可动
  - 结论：否，允许修改 `rag/`
- 假设：系统设置页范围可能无限扩张
  - 结论：限定为当前项目直接相关设置项

### Pressure-pass Findings
- 用户最初对 non-goals 的表达存在歧义：`不接受确实项`
- 经追问后压实为：不接受缺失项，首版三页必须真实可用，不能用占位替代
- 这直接改变了执行约束：实现时必须同步补齐必要后端，而不是只做前端壳

### Brownfield Evidence vs Inference
- Evidence：
  - `docs/chat-demo.html` 是现有唯一前端
  - `docs/production_upgrade_plan.md` 的阶段 B 明确列出三页与关键交互
  - `/documents/upload-file` 当前仍是占位接口
- Inference：
  - 为满足“真实可用”，会话、文档、来源联动能力需要跨 `api/` 与 `rag/` 补齐
  - 推荐采用文档中已有建议的 `frontend/` 工程化方向，而不是继续扩 HTML Demo

### Technical Context Findings
- 当前前端：`docs/chat-demo.html`
- 当前后端：
  - 聊天接口存在，但来源结构化返回不足
  - 文档上传接口现为文本上传主路径，文件上传未完成
  - 会话历史基于文件存储
- 文档已建议的首选前端方向：`frontend/` + React + TypeScript + Vite

### Handoff Recommendation
推荐下一步使用：

`$ralplan --consensus --direct .omx/specs/deep-interview-clarify-frontend-ui-from-production-plan.md`

原因：
- 需求已足够清楚，适合进入架构与测试边界确认
- 当前任务涉及前端工程化、后端 API 补齐、`rag/` 逻辑联动，直接实现前先做计划能减少返工

### Condensed Transcript
1. 三页都进首版
2. 不接受只做 UI 占位
3. 允许修改 `api/` 与 `rag/`
4. 核心验收是前端能跑起来并与后端 API 真连通
5. 系统设置页只覆盖当前项目直接相关设置项
