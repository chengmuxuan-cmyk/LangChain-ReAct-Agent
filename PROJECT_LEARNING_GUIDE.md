# LangChain-ReAct-Agent 项目学习指南

> 📚 本文档是 LangChain-ReAct-Agent 项目的完整学习资料，帮助你理解项目架构、核心组件和工作流程。

---

## 📋 目录

- [1. 项目概述](#1-项目概述)
- [2. 技术栈](#2-技术栈)
- [3. 项目架构](#3-项目架构)
- [4. 核心模块详解](#4-核心模块详解)
- [5. 数据流与工作流程](#5-数据流与工作流程)
- [6. 关键概念解析](#6-关键概念解析)
- [7. 配置说明](#7-配置说明)
- [8. 开发指南](#8-开发指南)
- [9. 常见问题](#9-常见问题)

---

## 1. 项目概述

### 1.1 项目简介

**LangChain-ReAct-Agent** 是一个基于 RAG（检索增强生成）和 ReAct（推理+行动）模式的智能问答系统。它结合了知识库检索和外部工具调用能力，能够回答关于扫地机器人的专业问题，并生成个性化使用报告。

### 1.2 核心价值

- **🎯 精准问答**：基于向量检索的知识库问答，避免LLM幻觉
- **🔧 工具扩展**：支持天气查询、用户数据检索等外部工具
- **📊 报告生成**：根据用户使用记录生成个性化月度报告
- **💬 多轮对话**：支持上下文记忆和会话事实提取
- **⚡ 流式响应**：逐token输出，提升用户体验

### 1.3 应用场景

1. **客服问答**：回答用户关于产品功能、故障排除的问题
2. **使用指导**：提供个性化的使用建议和维护方案
3. **数据分析**：生成用户使用报告和对比分析
4. **智能助手**：结合实时信息（如天气）提供综合建议

---

## 2. 技术栈

### 2.1 核心技术

| 技术 | 版本/说明 | 用途 |
|------|----------|------|
| **Python** | 3.10+ | 后端开发语言 |
| **FastAPI** | 最新稳定版 | Web API框架 |
| **LangChain** | 最新稳定版 | LLM应用开发框架 |
| **LangGraph** | 最新稳定版 | Agent工作流编排 |
| **ChromaDB** | 最新稳定版 | 向量数据库 |
| **DashScope** | 阿里云服务 | Embedding模型（text-embedding-v2） |
| **OpenAI兼容接口** | DeepSeek/通义千问 | LLM聊天模型 |

### 2.2 辅助工具

| 工具 | 用途 |
|------|------|
| **uv** | Python包管理和运行工具（替代pip） |
| **PyYAML** | YAML配置文件解析 |
| **python-dotenv** | 环境变量管理 |
| **Vite + React** | 前端开发（可选） |

### 2.3 依赖管理

`ash
# 安装依赖
uv sync

# 添加新依赖
uv add <package-name>

# 运行项目
uv run python -m api.main
`

---

## 3. 项目架构

### 3.1 整体架构

`
前端层 (React) 
    ↓ HTTP/WebSocket
API层 (FastAPI)
    ↓
业务逻辑层 (Services)
    ↓
RAG & Agent 核心层
    ├─ VectorStore Service (ChromaDB)
    └─ ReAct Agent (LangGraph + 9个工具)
    ↓
数据存储层
    ├─ chroma_db/ (向量索引)
    ├─ data/ (知识库文档)
    ├─ history/ (会话历史)
    └─ external_data.csv (用户记录)
`

### 3.2 目录结构说明

`
LangChain-ReAct-Agent/
├── agent/                      # Agent核心模块
│   ├── react_agent.py          # ReAct Agent主入口
│   └── tools/
│       ├── agent_tools.py      # 9个Agent工具定义
│       └── middleware.py       # Agent中间件
│
├── api/                        # FastAPI应用
│   ├── main.py                 # 应用入口
│   ├── routes/                 # 路由模块
│   ├── services/               # 业务逻辑层
│   └── schemas/                # 数据模型
│
├── rag/                        # RAG核心模块
│   ├── vector_store.py         # 向量存储服务
│   └── rag_service.py          # RAG总结服务
│
├── model/                      # 模型工厂
│   └── factory.py              # LLM和Embedding模型创建
│
├── utils/                      # 工具模块
│   ├── config_handler.py       # 配置加载器
│   ├── path_tool.py            # 路径工具
│   ├── logger_handler.py       # 日志处理器
│   ├── file_handler.py         # 文件处理
│   └── prompt_loader.py        # 提示词加载器
│
├── config/                     # 配置文件(YAML)
├── prompts/                    # 提示词模板(TXT)
├── data/                       # 数据目录
├── storage/                    # 存储目录(向量库)
├── demo/                       # 学习示例(20+个)
└── frontend/                   # 前端工程
`

---

## 4. 核心模块详解

### 4.1 Utils 工具模块

#### config_handler.py - 配置加载器
- 从YAML文件读取配置
- 全局对象：rag_conf, chroma_conf, prompts_conf, agent_conf

#### path_tool.py - 路径工具
- get_project_root(): 获取项目根目录
- get_abs_path(relative_path): 转换为绝对路径

#### logger_handler.py - 日志处理器
- 双输出：控制台(INFO) + 文件(DEBUG)
- 自动创建logs目录
- 防重复添加处理器

#### file_handler.py - 文件处理
- get_file_md5_hex(): 计算MD5(去重)
- pdf_loader() / txt_loader(): 文档加载
- clean_text(): 文本清洗
- split_qa_documents(): FAQ拆分

#### prompt_loader.py - 提示词加载器
- load_system_prompts(): 系统提示词
- load_rag_prompts(): RAG总结提示词
- load_report_prompts(): 报告生成提示词

### 4.2 Model 模型模块

#### factory.py - 模型工厂
- ChatModelFactory: 聊天模型(OpenAI兼容接口)
- EmbeddingsFactory: 嵌入模型(DashScope)
- get_chat_model(): 带LRU缓存
- get_embedding_model(): 带LRU缓存

### 4.3 RAG 核心模块

#### vector_store.py - 向量存储服务
**核心功能**：
1. 文档加载流程：扫描→MD5→加载→清洗→切块→写入
2. 文本切块：为不同文件类型配置独立参数
3. 去重机制：MD5哈希 + Manifest清单
4. Chunk ID：{source}:{index}:{content_hash}

**使用示例**：
`python
vs = VectorStoreService()
vs.load_document()  # 加载文档
retriever = vs.get_retriever()
results = retriever.invoke("问题")
`

#### rag_service.py - RAG总结服务
**核心流程**：
`
用户提问 → 查询扩展 → 向量检索 → 轻量重排 
→ 格式化上下文 → LLM总结 → 附加引用 → 返回答案
`

**关键特性**：
- 查询扩展：同义词映射(迷路→定位异常/建图异常)
- 停用词过滤：提升检索精度
- 轻量重排：向量分数70% + 关键词覆盖率30%
- 索引损坏自动修复

**使用示例**：
`python
rag = RagSummarizeService()
answer = rag.rag_summarize("扫地机器人迷路怎么办？")
`

### 4.4 Agent 模块

#### agent_tools.py - 9个Agent工具
1. rag_summarize: 知识库问答
2. get_weather: 实时天气查询
3. get_user_location: 获取用户城市
4. get_user_id: 获取用户ID
5. get_current_month: 获取当前月份
6. list_report_months: 列出可用月份
7. fetch_latest_external_data: 获取最新记录
8. get_user_profile: 获取用户画像
9. fetch_external_data: 获取指定月份记录
10. fill_context_for_report: 报告模式开关

#### middleware.py - 3个中间件
1. @wrap_tool_call - monitor_tool: 工具调用监控
2. @before_model - log_before_model: 模型调用前日志
3. @dynamic_prompt - report_prompt_switch: 动态prompt切换

#### react_agent.py - ReAct Agent主入口
**核心功能**：
- 会话事实提取(城市、用户ID)
- 消息规范化
- 流式执行
- Runtime Context管理

**使用示例**：
`python
agent = ReactAgent()
for chunk in agent.execute_stream(messages):
    print(chunk, end="", flush=True)
`

---

## 5. 数据流与工作流程

### 5.1 文档入库流程
`
用户上传 → 计算MD5 → 检查变化 → 加载文档 
→ 文本清洗 → FAQ拆分 → 添加metadata → 文本切块 
→ 删除旧向量 → 批量写入 → 更新Manifest
`

### 5.2 RAG问答流程
`
用户提问 → 查询扩展 → 向量检索(candidate_k) 
→ 过滤低相关 → 轻量重排 → 截取top_k 
→ 格式化上下文 → LLM总结 → 附加引用 → 返回
`

### 5.3 ReAct Agent执行流程
`
用户消息 → 规范化 → 提取事实 → 设置Context 
→ Agent思考(是否调用工具?) 
→ 是: 选择工具 → 执行 → 获取结果 → 继续思考
→ 否: 生成答案 → 流式输出
`

---

## 6. 关键概念解析

### 6.1 RAG (检索增强生成)
- **为什么需要**：避免LLM幻觉，基于真实文档生成
- **实现**：用户提问 → 向量检索 → 相关文档 → LLM总结 → 带引用答案

### 6.2 ReAct (推理+行动)
- **定义**：Reasoning + Acting交替进行
- **循环**：Thought → Action → Observation → Thought → Final Answer

### 6.3 向量检索原理
- **文本向量化**："扫地机器人迷路" → [0.1, -0.5, 0.8, ...] (1536维)
- **相似度**：余弦相似度 cosine_similarity(A, B)
- **检索**：问题向量化 → 搜索最相似K个文档 → 返回

### 6.4 LangChain LCEL
- **定义**：LangChain Expression Language
- **语法**：chain = prompt | model | parser
- **应用**：RAG链 = prompt_template | chat_model | StrOutputParser()

### 6.5 LangGraph
- **定义**：基于图的Agent工作流编排
- **核心**：State(状态) + Node(节点) + Edge(边)
- **应用**：create_agent(model, tools, middleware)

---

## 7. 配置说明

### 7.1 环境变量 (.env)
`ash
OPENAI_BASE_URL=https://api.deepseek.com/v1
OPENAI_API_KEY=sk-xxx
DASHSCOPE_API_KEY=sk-xxx
AGENT_USER_CITY=北京
AGENT_USER_ID=U001
`

### 7.2 config/chroma.yaml
`yaml
collection_name: "knowledge_base"
persist_directory: "storage/chroma_db"
chunk_size: 500
chunk_overlap: 50
k: 3
candidate_k: 6
min_relevance_score: 0.5
allow_knowledge_file_type: [".pdf", ".txt", ".md"]
`

### 7.3 config/prompt.yaml
`yaml
main_prompt_path: "prompts/system_prompt.txt"
rag_summarize_prompt_path: "prompts/rag_prompt.txt"
report_prompt_path: "prompts/report_prompt.txt"
`

---

## 8. 开发指南

### 8.1 环境搭建
`ash
git clone <repo-url>
cd LangChain-ReAct-Agent
uv sync
cp .env.example .env  # 编辑填入API Key
uv run python -m api.main
`

### 8.2 添加新工具
1. 在agent_tools.py中定义：@tool(description="...")
2. 在react_agent.py中注册：tools=[..., new_tool]
3. 在系统提示词中说明使用时机

### 8.3 调试技巧
`ash
# 查看日志
tail -f logs/agent_*.log

# 检查向量库
vs = VectorStoreService()
print(vs.get_collection_count())

# 访问API文档
http://localhost:8000/docs
`

### 8.4 性能优化
- 调整candidate_k和k平衡召回率和精度
- 使用@lru_cache缓存模型实例
- 外部数据懒加载
- 批处理写入(batch_size=10)

---

## 9. 常见问题

### Q1: 遇到ModuleNotFoundError?
A: 确保使用uv管理依赖：uv sync && uv run python -m api.main

### Q2: 检索结果为空?
A: 检查vs.get_collection_count()，调整min_relevance_score

### Q3: 向量库索引损坏?
A: 自动修复，或手动：vs.reset_store() && vs.load_document()

### Q4: Agent不调用工具?
A: 检查系统提示词和工具description是否清晰

### Q5: 首次响应很慢?
A: 正常现象(模型初始化)，后续调用会使用缓存

---

## 附录

### A. 学习资源
- [LangChain Docs](https://python.langchain.com/)
- [LangGraph Docs](https://langchain-ai.github.io/langgraph/)
- [FastAPI Docs](https://fastapi.tiangolo.com/)
- Demo目录：按01-15顺序学习

### B. 术语表
- RAG: Retrieval-Augmented Generation (检索增强生成)
- ReAct: Reasoning + Acting (推理+行动)
- LCEL: LangChain Expression Language
- Embedding: 文本向量化表示
- Middleware: 中间件

---
