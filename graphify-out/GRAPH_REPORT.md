# Graph Report - .  (2026-04-18)

## Corpus Check
- Corpus is ~17,201 words - fits in a single context window. You may not need a graph.

## Summary
- 275 nodes · 384 edges · 40 communities detected
- Extraction: 75% EXTRACTED · 25% INFERRED · 0% AMBIGUOUS · INFERRED: 95 edges (avg confidence: 0.64)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- [[_COMMUNITY_MD5 Hashing|MD5 Hashing]]
- [[_COMMUNITY_RAG Chain Build|RAG Chain Build]]
- [[_COMMUNITY_Session Boot Flow|Session Boot Flow]]
- [[_COMMUNITY_Chat API Routes|Chat API Routes]]
- [[_COMMUNITY_API App Models|API App Models]]
- [[_COMMUNITY_Chat Memory Utils|Chat Memory Utils]]
- [[_COMMUNITY_Vector Store Init|Vector Store Init]]
- [[_COMMUNITY_Embedding Setup|Embedding Setup]]
- [[_COMMUNITY_Runtime Settings|Runtime Settings]]
- [[_COMMUNITY_Backend Guards|Backend Guards]]
- [[_COMMUNITY_FastAPI Lifespan|FastAPI Lifespan]]
- [[_COMMUNITY_History Parser Demo|History Parser Demo]]
- [[_COMMUNITY_CLI Args Docs|CLI Args Docs]]
- [[_COMMUNITY_Runnable Parser Demo|Runnable Parser Demo]]
- [[_COMMUNITY_Embeddings Demo|Embeddings Demo]]
- [[_COMMUNITY_DashScope Embeddings|DashScope Embeddings]]
- [[_COMMUNITY_LLM Service|LLM Service]]
- [[_COMMUNITY_Agent Tools Demo|Agent Tools Demo]]
- [[_COMMUNITY_Frontend Audit Data|Frontend Audit Data]]
- [[_COMMUNITY_Prompt Template Basics|Prompt Template Basics]]
- [[_COMMUNITY_Chat Prompt Demo|Chat Prompt Demo]]
- [[_COMMUNITY_Few-Shot Prompt Demo|Few-Shot Prompt Demo]]
- [[_COMMUNITY_LangChain Chain Basics|LangChain Chain Basics]]
- [[_COMMUNITY_JSON Output Parser|JSON Output Parser]]
- [[_COMMUNITY_CSV Document Loader|CSV Document Loader]]
- [[_COMMUNITY_Mermaid UI Block|Mermaid UI Block]]
- [[_COMMUNITY_Router Init Node|Router Init Node]]
- [[_COMMUNITY_Runnable With Message|Runnable With Message]]
- [[_COMMUNITY_Vite Config|Vite Config]]
- [[_COMMUNITY_Frontend TSX Node|Frontend TSX Node]]
- [[_COMMUNITY_Frontend Types|Frontend Types]]
- [[_COMMUNITY_Return Schema Node|Return Schema Node]]
- [[_COMMUNITY_Core Init Node|Core Init Node]]
- [[_COMMUNITY_Start Script|Start Script]]
- [[_COMMUNITY_Project Agent Rules|Project Agent Rules]]
- [[_COMMUNITY_Project Readme|Project Readme]]
- [[_COMMUNITY_Knowledge Base Text|Knowledge Base Text]]
- [[_COMMUNITY_PDF Sample Node|PDF Sample Node]]
- [[_COMMUNITY_Production Upgrade Plan|Production Upgrade Plan]]
- [[_COMMUNITY_Knowledge MD5 Record|Knowledge MD5 Record]]

## God Nodes (most connected - your core abstractions)
1. `RAGChainBuilder` - 23 edges
2. `DocumentProcessor` - 19 edges
3. `VectorStoreService` - 17 edges
4. `FileChatMessageHistory` - 16 edges
5. `Schemas module exports.` - 15 edges
6. `_print_header()` - 8 edges
7. `main()` - 8 edges
8. `generate_stream_response()` - 7 edges
9. `FileChatMessageHistory` - 7 edges
10. `upload_file()` - 6 edges

## Surprising Connections (you probably didn't know these)
- `generate_stream_response()` --calls--> `StreamChunk`  [INFERRED]
  api\routes\chat.py → api\schemas\response.py
- `chat()` --calls--> `ChatResponse`  [INFERRED]
  api\routes\chat.py → api\schemas\response.py
- `sessions()` --calls--> `SessionInfo`  [INFERRED]
  api\routes\chat.py → api\schemas\response.py
- `delete_session_route()` --calls--> `SessionClearResponse`  [INFERRED]
  api\routes\chat.py → api\schemas\response.py
- `clear_session()` --calls--> `SessionClearResponse`  [INFERRED]
  api\routes\chat.py → api\schemas\response.py

## Communities

### Community 0 - "MD5 Hashing"
Cohesion: 0.08
Nodes (30): 数据库管理工具  📌 核心功能： 提供向量数据库的重置、清理等管理功能  ⚠️ 警告：这些是破坏性操作，会删除所有数据！  💡 使用场景： 1. 测试环境需要清, 重置向量数据库          ⚠️ 警告：此操作会删除以下数据：     1. ChromaDB 中的所有向量数据     2. MD5 去重记录文件, reset_vector_database(), calculate_md5(), check_md5_exists(), DocumentProcessor, 文档处理器  📌 核心功能： 负责文档的上传、分块、向量化和存储管理  🔄 文档上传流程： 原始文本 → MD5 去重检查 → 文本分块 → 添加元数据 → 向, 上传文档到知识库                  🔄 完整流程：         1. 计算内容 MD5         2. 检查是否已存在（去重） (+22 more)

### Community 1 - "RAG Chain Build"
Cohesion: 0.1
Nodes (23): chat(), generate_stream_response(), get_rag_service(), 非流式聊天接口          📌 适用场景：     - 需要等待完整回答后再显示     - 简单的问答场景          🔄 处理流程：     1, 获取或创建 RAG 服务实例（单例模式）          📌 为什么使用单例？     - 避免每次请求都重新加载模型和向量数据库（耗时操作）     - 节, 生成流式响应的异步生成器          📌 SSE (Server-Sent Events) 格式：     data: {JSON数据}\n\n, RAGChainBuilder, RAG 链构建器  📌 核心功能： 这是整个 RAG 系统的"大脑"，负责： 1. 向量检索相关文档 2. 构建提示词（结合上下文和历史对话） 3. 调用 LL (+15 more)

### Community 2 - "Session Boot Flow"
Cohesion: 0.14
Nodes (24): deleteSession(), getDocuments(), getSessions(), getSettings(), rebuildDocuments(), removeDocument(), requestJson(), streamChat() (+16 more)

### Community 3 - "Chat API Routes"
Cohesion: 0.1
Nodes (21): chat_stream(), clear_session(), delete_session_route(), 聊天路由模块  📌 功能说明： 提供与 RAG 聊天相关的所有 API 端点，包括： 1. 普通聊天（非流式）- POST /chat/chat 2. 流式聊天, 流式聊天接口（Server-Sent Events）          📌 适用场景：     - 需要实时显示生成进度（类似打字机效果）     - 提升用户, 获取所有会话列表          Returns:         list[SessionInfo]: 会话信息列表（按更新时间倒序）, 删除指定会话（包括历史记录文件）          Args:         session_id: 要删除的会话 ID              Retur, 清空指定会话的历史记录（保留会话文件）          📌 与 delete_session_route 的区别：     - clear_session: (+13 more)

### Community 4 - "API App Models"
Cohesion: 0.19
Nodes (18): BaseModel, health_check(), 服务健康检查接口          用于监控服务是否正常运行, Schemas module exports., AppSettingsUpdateRequest, ChatRequest, DocumentUploadRequest, AppSettingsResponse (+10 more)

### Community 5 - "Chat Memory Utils"
Cohesion: 0.13
Nodes (11): FileChatMessageHistory, get_history(), print_prompt(), ===============================================================================, 初始化文件存储                  参数:             session_id: 会话唯一标识,用作文件名, 添加新消息到历史记录 (由框架自动调用)                  【调用时机】         当模型生成回复后,RunnableWithMes, 清空消息历史 (通常由开发者手动调用)                  【使用场景】         - 用户主动清除聊天记录         - 开, 打印完整的提示词内容(用于调试)          这个函数会被插入到 LCEL 链中,在发送给模型之前打印提示词,     方便我们观察历史消息是如何被 (+3 more)

### Community 6 - "Vector Store Init"
Cohesion: 0.17
Nodes (8): 初始化文档处理器                  🔄 初始化步骤：         1. 创建嵌入模型         2. 创建向量存储         3, create_embeddings_model(), 嵌入模型服务  📌 核心功能： 负责文本向量化模型的初始化和配置  💡 什么是嵌入模型？ 将文本转换为高维向量，使得语义相似的文本在向量空间中距离更近  🔢 示, 创建 Embeddings 模型实例          📌 为什么需要嵌入模型？     RAG 系统的核心组件之一，负责：     1. 文档上传时：将文本块, create_vector_store(), 向量存储服务  📌 核心功能： 封装 ChromaDB 向量数据库的创建、管理和检索操作  💡 设计模式： - 工厂函数：create_vector_store, 创建 Chroma 向量存储实例（工厂函数）          📌 为什么使用工厂函数？     - 避免在多处重复初始化逻辑     - 便于统一修改配置, 初始化向量数据库服务                  Args:             embedding: 向量嵌入模型实例

### Community 7 - "Embedding Setup"
Cohesion: 0.2
Nodes (9): integration_with_agent(), method_1_openai_embeddings(), method_2_compatible_api(), practical_example(), LangChain Embeddings 使用完整指南本文件是一个综合性的教程，演示如何在 LangChain 中使用 Embeddings（嵌入）技术。  什, 方法2: 使用兼容 OpenAI API 的服务          除了 OpenAI 官方 API，还有许多服务提供兼容 OpenAI 接口的 Embeddi, 实际应用示例：构建简单的语义搜索引擎          这个示例展示了 Embeddings 最经典的应用场景：语义搜索。     与传统关键词搜索不同，语义搜, 与 LangChain Agent 集成示例          展示如何在实际的 LangChain 应用中使用 Embeddings，     特别是与向量数 (+1 more)

### Community 8 - "Runtime Settings"
Cohesion: 0.27
Nodes (7): _ensure_settings_file(), Application settings persistence used by the frontend settings page., read_settings(), save_settings(), get_settings(), 中央配置模块  📌 核心功能： 集中管理所有配置参数，避免硬编码  💡 为什么需要集中配置？ 1. 便于统一修改（如调整分块大小） 2. 避免魔法数字（magi, update_settings()

### Community 9 - "Backend Guards"
Cohesion: 0.49
Nodes (9): main(), _print_header(), API smoke checks for local integration.  Run this script against a running backe, test_documents_list(), test_health(), test_optional_chat(), test_optional_document_upload(), test_sessions_list() (+1 more)

### Community 10 - "FastAPI Lifespan"
Cohesion: 0.33
Nodes (5): lifespan(), FastAPI 应用主入口文件  📌 这是整个 API 服务的启动点，负责： 1. 创建 FastAPI 应用实例 2. 配置中间件（如跨域支持） 3. 注册所, 应用生命周期管理器          📌 作用：在应用启动和关闭时执行特定操作     - yield 之前的代码：应用启动时执行     - yield 之后, 根路径欢迎接口          Returns:         dict: 包含 API 基本信息的字典, root()

### Community 11 - "History Parser Demo"
Cohesion: 0.33
Nodes (5): get_history(), print_prompt(), 09_memory_parser_demo.py - LangChain 对话记忆管理演示  【学习目标】 1. 掌握 RunnableWithMessa, 调试函数:打印完整的提示词内容          【作用】     - 在模型调用前,可视化最终发送给模型的完整提示词     - 帮助理解 Messa, 会话历史工厂函数:根据 session_id 获取或创建聊天历史          【作用】     - RunnableWithMessageHisto

### Community 12 - "CLI Args Docs"
Cohesion: 0.33
Nodes (5): format_documents(), print_prompt(), LangChain Prompt + 相似度搜索完整示例（RAG 基础）  📚 学习目标： 1. 掌握向量存储与语义搜索的结合使用 2. 学习如何构建, 打印完整的提示内容（包含上下文和用户输入）          Args:         full_prompt: 完整的提示对象, 将检索到的文档列表格式化为字符串          Args:         docs: 检索到的 Document 对象列表

### Community 13 - "Runnable Parser Demo"
Cohesion: 0.5
Nodes (3): process_and_calculate(), 自定义输出解析器（RunnableLambda）示例演示  本文件演示如何使用 LangChain 的 RunnableLambda 创建自定义的输出处理逻, 自定义处理函数：分析 AI 消息的内容          这个函数演示如何在 LCEL 链中添加自定义逻辑。     它可以执行任何 Python 操作，

### Community 14 - "Embeddings Demo"
Cohesion: 0.5
Nodes (3): main(), 简单的 Embeddings 使用示例  本文件提供了一个简洁的 Embeddings 入门示例，展示了从初始化到实际应用的完整流程。  学习目标： =====, 主函数：演示 Embeddings 的完整使用流程          流程概览：     1. 初始化 Embeddings 模型     2. 单个文本嵌入

### Community 15 - "DashScope Embeddings"
Cohesion: 0.5
Nodes (3): method_embeddings(), LangChain 向量存储（Vector Store）完整示例  学习目标： 1. 掌握向量存储的基本概念和使用方法 2. 学习 InMemoryVe, 创建 Embeddings 模型实例          Returns:         DashScopeEmbeddings: 阿里云通义千问的文本嵌

### Community 16 - "LLM Service"
Cohesion: 0.5
Nodes (3): create_chat_model(), 聊天模型服务  📌 核心功能： 负责 LLM（大语言模型）聊天模型的初始化和配置  🤖 什么是 LLM？ Large Language Model，大型语言模型, 创建 ChatModel 实例          📌 为什么需要聊天模型？     RAG 系统的"大脑"，负责：     1. 理解用户问题     2. 结

### Community 17 - "Agent Tools Demo"
Cohesion: 0.67
Nodes (2): getWeather(), Get the weather in a given location.     args:         location : city name or c

### Community 18 - "Frontend Audit Data"
Cohesion: 0.67
Nodes (0): 

### Community 19 - "Prompt Template Basics"
Cohesion: 1.0
Nodes (1): PromptTemplate 示例演示  本文件演示如何使用 LangChain 的 PromptTemplate 创建提示模板，并与模型结合使用。 Pr

### Community 20 - "Chat Prompt Demo"
Cohesion: 1.0
Nodes (1): ChatPromptTemplate 示例演示  本文件演示如何使用 LangChain 的 ChatPromptTemplate 创建聊天提示模板。 与

### Community 21 - "Few-Shot Prompt Demo"
Cohesion: 1.0
Nodes (1): FewShotPromptTemplate 示例演示  本文件演示如何使用 LangChain 的 FewShotPromptTemplate 实现少样本学

### Community 22 - "LangChain Chain Basics"
Cohesion: 1.0
Nodes (1): LangChain Chain 链式调用示例演示  本文件演示如何使用 LangChain 的 LCEL（LangChain Expression Lang

### Community 23 - "JSON Output Parser"
Cohesion: 1.0
Nodes (1): StrOutputParser 和 JsonOutputParser 示例演示  本文件演示如何使用 LangChain 的输出解析器（Output Par

### Community 24 - "CSV Document Loader"
Cohesion: 1.0
Nodes (1): LangChain 文档加载器（Document Loader）完整示例  学习目标： 1. 掌握各种文档加载器的使用方法（Text、CSV、JSON、PDF）

### Community 25 - "Mermaid UI Block"
Cohesion: 1.0
Nodes (0): 

### Community 26 - "Router Init Node"
Cohesion: 1.0
Nodes (0): 

### Community 27 - "Runnable With Message"
Cohesion: 1.0
Nodes (1): 从文件中读取历史消息 (由框架自动调用)                  【调用时机】         在每次对话开始前,RunnableWithMes

### Community 28 - "Vite Config"
Cohesion: 1.0
Nodes (0): 

### Community 29 - "Frontend TSX Node"
Cohesion: 1.0
Nodes (0): 

### Community 30 - "Frontend Types"
Cohesion: 1.0
Nodes (0): 

### Community 31 - "Return Schema Node"
Cohesion: 1.0
Nodes (1): 获取所有历史消息                  📌 属性装饰器：像访问属性一样调用方法                  Returns:

### Community 32 - "Core Init Node"
Cohesion: 1.0
Nodes (0): 

### Community 33 - "Start Script"
Cohesion: 1.0
Nodes (0): 

### Community 34 - "Project Agent Rules"
Cohesion: 1.0
Nodes (1): AGENTS

### Community 35 - "Project Readme"
Cohesion: 1.0
Nodes (1): README

### Community 36 - "Knowledge Base Text"
Cohesion: 1.0
Nodes (1): knowledge_base

### Community 37 - "PDF Sample Node"
Cohesion: 1.0
Nodes (1): sample

### Community 38 - "Production Upgrade Plan"
Cohesion: 1.0
Nodes (1): production_upgrade_plan

### Community 39 - "Knowledge MD5 Record"
Cohesion: 1.0
Nodes (1): knowledge_md5

## Knowledge Gaps
- **73 isolated node(s):** `FastAPI 应用主入口文件  📌 这是整个 API 服务的启动点，负责： 1. 创建 FastAPI 应用实例 2. 配置中间件（如跨域支持） 3. 注册所`, `应用生命周期管理器          📌 作用：在应用启动和关闭时执行特定操作     - yield 之前的代码：应用启动时执行     - yield 之后`, `根路径欢迎接口          Returns:         dict: 包含 API 基本信息的字典`, `服务健康检查接口          用于监控服务是否正常运行`, `PromptTemplate 示例演示  本文件演示如何使用 LangChain 的 PromptTemplate 创建提示模板，并与模型结合使用。 Pr` (+68 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **Thin community `Prompt Template Basics`** (2 nodes): `PromptTemplate 示例演示  本文件演示如何使用 LangChain 的 PromptTemplate 创建提示模板，并与模型结合使用。 Pr`, `01_prompt_template_demo.py`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Chat Prompt Demo`** (2 nodes): `ChatPromptTemplate 示例演示  本文件演示如何使用 LangChain 的 ChatPromptTemplate 创建聊天提示模板。 与`, `02_chat_prompt_template_demo.py`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Few-Shot Prompt Demo`** (2 nodes): `FewShotPromptTemplate 示例演示  本文件演示如何使用 LangChain 的 FewShotPromptTemplate 实现少样本学`, `03_few_shot_prompt_template_demo.py`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `LangChain Chain Basics`** (2 nodes): `LangChain Chain 链式调用示例演示  本文件演示如何使用 LangChain 的 LCEL（LangChain Expression Lang`, `04_chain_demo.py`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `JSON Output Parser`** (2 nodes): `StrOutputParser 和 JsonOutputParser 示例演示  本文件演示如何使用 LangChain 的输出解析器（Output Par`, `05_str_output_parser_demo.py`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `CSV Document Loader`** (2 nodes): `LangChain 文档加载器（Document Loader）完整示例  学习目标： 1. 掌握各种文档加载器的使用方法（Text、CSV、JSON、PDF）`, `11_document_loader_demo.py`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Mermaid UI Block`** (2 nodes): `MermaidBlock.tsx`, `MermaidBlock()`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Router Init Node`** (1 nodes): `__init__.py`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Runnable With Message`** (1 nodes): `从文件中读取历史消息 (由框架自动调用)                  【调用时机】         在每次对话开始前,RunnableWithMes`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Vite Config`** (1 nodes): `vite.config.ts`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Frontend TSX Node`** (1 nodes): `main.tsx`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Frontend Types`** (1 nodes): `types.ts`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Return Schema Node`** (1 nodes): `获取所有历史消息                  📌 属性装饰器：像访问属性一样调用方法                  Returns:`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Core Init Node`** (1 nodes): `__init__.py`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Start Script`** (1 nodes): `start.ps1`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Project Agent Rules`** (1 nodes): `AGENTS`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Project Readme`** (1 nodes): `README`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Knowledge Base Text`** (1 nodes): `knowledge_base`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `PDF Sample Node`** (1 nodes): `sample`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Production Upgrade Plan`** (1 nodes): `production_upgrade_plan`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Knowledge MD5 Record`** (1 nodes): `knowledge_md5`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `DocumentProcessor` connect `MD5 Hashing` to `Vector Store Init`?**
  _High betweenness centrality (0.112) - this node is a cross-community bridge._
- **Why does `RAGChainBuilder` connect `RAG Chain Build` to `Chat API Routes`?**
  _High betweenness centrality (0.110) - this node is a cross-community bridge._
- **Why does `FileChatMessageHistory` connect `Chat API Routes` to `RAG Chain Build`, `Chat Memory Utils`?**
  _High betweenness centrality (0.102) - this node is a cross-community bridge._
- **Are the 12 inferred relationships involving `RAGChainBuilder` (e.g. with `聊天路由模块  📌 功能说明： 提供与 RAG 聊天相关的所有 API 端点，包括： 1. 普通聊天（非流式）- POST /chat/chat 2. 流式聊天` and `获取或创建 RAG 服务实例（单例模式）          📌 为什么使用单例？     - 避免每次请求都重新加载模型和向量数据库（耗时操作）     - 节`) actually correct?**
  _`RAGChainBuilder` has 12 INFERRED edges - model-reasoned connections that need verification._
- **Are the 13 inferred relationships involving `DocumentProcessor` (e.g. with `文档管理路由模块  📌 功能说明： 提供知识库文档的上传、查询、删除和重建功能  🔄 文档处理流程： 用户上传文档 → DocumentProcessor 处理` and `解码文件内容为字符串（支持多种编码）          📌 尝试顺序：UTF-8 → GBK → Latin-1     - UTF-8: 国际标准，优先尝试`) actually correct?**
  _`DocumentProcessor` has 13 INFERRED edges - model-reasoned connections that need verification._
- **Are the 13 inferred relationships involving `VectorStoreService` (e.g. with `RAGChainBuilder` and `RAG 链构建器  📌 核心功能： 这是整个 RAG 系统的"大脑"，负责： 1. 向量检索相关文档 2. 构建提示词（结合上下文和历史对话） 3. 调用 LL`) actually correct?**
  _`VectorStoreService` has 13 INFERRED edges - model-reasoned connections that need verification._
- **Are the 9 inferred relationships involving `FileChatMessageHistory` (e.g. with `聊天路由模块  📌 功能说明： 提供与 RAG 聊天相关的所有 API 端点，包括： 1. 普通聊天（非流式）- POST /chat/chat 2. 流式聊天` and `获取或创建 RAG 服务实例（单例模式）          📌 为什么使用单例？     - 避免每次请求都重新加载模型和向量数据库（耗时操作）     - 节`) actually correct?**
  _`FileChatMessageHistory` has 9 INFERRED edges - model-reasoned connections that need verification._