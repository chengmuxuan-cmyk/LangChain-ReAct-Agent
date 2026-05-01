import { type DragEvent, type KeyboardEvent, useEffect, useMemo, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import remarkMath from "remark-math";
import rehypeKatex from "rehype-katex";
import rehypeHighlight from "rehype-highlight";
import {
  Bot,
  Database,
  FileUp,
  FolderOpen,
  Loader2,
  MessageSquare,
  MoreHorizontal,
  Pencil,
  Pin,
  Plus,
  RefreshCcw,
  Send,
  Sparkles,
  Settings2,
  Trash2,
} from "lucide-react";
import "katex/dist/katex.min.css";
import "highlight.js/styles/github.css";
import MermaidBlock from "./MermaidBlock";
import {
  DEFAULT_SETTINGS,
  deleteSession,
  getDocuments,
  getSessionMessages,
  getSessions,
  getSettings,
  rebuildDocuments,
  removeDocument,
  streamChat,
  updateSettings,
  uploadDocumentFile,
} from "./api";
import type { AppSettings, ChatMessage, DocumentInfo, PageKey, ReferenceItem, SessionInfo, StreamChunk } from "./types";

const PAGE_LABELS: Record<PageKey, string> = {
  chat: "聊天",
  documents: "知识库",
  settings: "设置",
};

const PAGE_ICONS = {
  chat: MessageSquare,
  documents: FolderOpen,
  settings: Settings2,
} as const;

function normalizeStreamChunk(text: string): string {
  return text.replace(/\r\n/g, "\n").replace(/\r/g, "\n");
}

function MessageMarkdown({ content }: { content: string }) {
  return (
    <ReactMarkdown
      className="markdown"
      remarkPlugins={[remarkGfm, remarkMath]}
      rehypePlugins={[rehypeKatex, rehypeHighlight]}
      components={{
        code({ className, children, ...props }) {
          const match = /language-(\w+)/.exec(className || "");
          const language = match?.[1]?.toLowerCase();
          const code = String(children || "").replace(/\n$/, "");

          if (language === "mermaid") {
            return <MermaidBlock code={code} />;
          }
          return (
            <code className={className} {...props}>
              {children}
            </code>
          );
        },
      }}
    >
      {content}
    </ReactMarkdown>
  );
}

function App() {
  const [page, setPage] = useState<PageKey>("chat");
  const [settings, setSettings] = useState<AppSettings>(DEFAULT_SETTINGS);
  const [settingsDraft, setSettingsDraft] = useState<AppSettings>(DEFAULT_SETTINGS);
  const [sessions, setSessions] = useState<SessionInfo[]>([]);
  const [currentSessionId, setCurrentSessionId] = useState("session_default");
  const [messagesBySession, setMessagesBySession] = useState<Record<string, ChatMessage[]>>({
    session_default: [],
  });
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [documents, setDocuments] = useState<DocumentInfo[]>([]);
  const [uploadFile, setUploadFile] = useState<File | null>(null);
  const [docBusy, setDocBusy] = useState(false);
  const [deletingDocumentName, setDeletingDocumentName] = useState<string | null>(null);
  const [openSessionMenuId, setOpenSessionMenuId] = useState<string | null>(null);
  const [pinnedSessionIds, setPinnedSessionIds] = useState<string[]>(() => {
    try {
      return JSON.parse(window.localStorage.getItem("rag:pinned-sessions") || "[]") as string[];
    } catch {
      return [];
    }
  });
  const [sessionTitleOverrides, setSessionTitleOverrides] = useState<Record<string, string>>(() => {
    try {
      return JSON.parse(window.localStorage.getItem("rag:session-titles") || "{}") as Record<string, string>;
    } catch {
      return {};
    }
  });
  const scrollerRef = useRef<HTMLDivElement | null>(null);
  const pendingAssistantBySessionRef = useRef<Record<string, string>>({});
  const pendingReferencesRef = useRef<ReferenceItem[]>([]);
  const typingTimerRef = useRef<number | null>(null);
  const toastTimerRef = useRef<number | null>(null);
  const [status, setStatus] = useState("正在连接后端服务");
  const [toast, setToast] = useState("");

  const apiBaseUrl = settingsDraft.api_base_url || settings.api_base_url;
  const currentMessages = useMemo(() => messagesBySession[currentSessionId] || [], [messagesBySession, currentSessionId]);
  const isHome = page === "chat" && currentMessages.length === 0;
  const sortedSessions = useMemo(() => {
    return [...sessions].sort((left, right) => {
      const leftPinned = pinnedSessionIds.includes(left.session_id);
      const rightPinned = pinnedSessionIds.includes(right.session_id);
      if (leftPinned === rightPinned) return 0;
      return leftPinned ? -1 : 1;
    });
  }, [sessions, pinnedSessionIds]);

  useEffect(() => {
    void boot();
  }, []);

  useEffect(() => {
    if (page === "chat") void refreshSessions();
    if (page === "documents") void refreshDocuments();
  }, [page, apiBaseUrl]);

  useEffect(() => {
    if (page !== "chat") return;
    const scroller = scrollerRef.current;
    if (!scroller) return;
    scroller.scrollTop = scroller.scrollHeight;
  }, [page, currentMessages, sending]);

  useEffect(() => {
    return () => {
      if (typingTimerRef.current !== null) {
        window.clearTimeout(typingTimerRef.current);
      }
      if (toastTimerRef.current !== null) {
        window.clearTimeout(toastTimerRef.current);
      }
    };
  }, []);

  useEffect(() => {
    window.localStorage.setItem("rag:pinned-sessions", JSON.stringify(pinnedSessionIds));
  }, [pinnedSessionIds]);

  useEffect(() => {
    window.localStorage.setItem("rag:session-titles", JSON.stringify(sessionTitleOverrides));
  }, [sessionTitleOverrides]);

  function getSessionTitle(session: SessionInfo): string {
    return sessionTitleOverrides[session.session_id] || session.title || session.session_id;
  }

  function notifyStatus(message: string) {
    setStatus(message);
    setToast(message);
    if (toastTimerRef.current !== null) {
      window.clearTimeout(toastTimerRef.current);
    }
    toastTimerRef.current = window.setTimeout(() => setToast(""), 3200);
  }

  function appendAssistantText(sessionId: string, text: string) {
    setMessagesBySession((prev) => {
      const rows = [...(prev[sessionId] || [])];
      const last = rows[rows.length - 1];
      if (!last || last.role !== "assistant") return prev;

      rows[rows.length - 1] = {
        ...last,
        content: last.content + text,
      };
      return { ...prev, [sessionId]: rows };
    });
  }

  function attachAssistantReferences(sessionId: string, references: ReferenceItem[]) {
    if (!references.length) return;

    setMessagesBySession((prev) => {
      const rows = [...(prev[sessionId] || [])];
      for (let index = rows.length - 1; index >= 0; index -= 1) {
        if (rows[index].role !== "assistant") continue;
        rows[index] = { ...rows[index], references };
        return { ...prev, [sessionId]: rows };
      }
      return prev;
    });
  }

  function pumpAssistantQueue() {
    typingTimerRef.current = null;
    const pendingMap = pendingAssistantBySessionRef.current;
    let hasMore = false;

    for (const [sessionId, queued] of Object.entries(pendingMap)) {
      if (!queued) continue;
      const sliceSize = Math.min(2, queued.length);
      const visibleChunk = queued.slice(0, sliceSize);
      pendingMap[sessionId] = queued.slice(sliceSize);
      appendAssistantText(sessionId, visibleChunk);
      if (pendingMap[sessionId]) {
        hasMore = true;
      }
    }

    if (hasMore) {
      typingTimerRef.current = window.setTimeout(pumpAssistantQueue, 32);
    }
  }

  function queueAssistantChunk(sessionId: string, incoming: string) {
    const chunk = normalizeStreamChunk(incoming);
    if (!chunk) return;
    const pendingMap = pendingAssistantBySessionRef.current;
    pendingMap[sessionId] = (pendingMap[sessionId] || "") + chunk;

    if (typingTimerRef.current === null) {
      typingTimerRef.current = window.setTimeout(pumpAssistantQueue, 0);
    }
  }

  function waitForAssistantQueueToDrain(): Promise<void> {
    return new Promise((resolve) => {
      const check = () => {
        const hasPendingText = Object.values(pendingAssistantBySessionRef.current).some(Boolean);
        if (!hasPendingText && typingTimerRef.current === null) {
          resolve();
          return;
        }
        window.setTimeout(check, 40);
      };
      check();
    });
  }

  async function boot() {
    try {
      const loaded = await getSettings(DEFAULT_SETTINGS.api_base_url);
      setSettings(loaded);
      setSettingsDraft(loaded);
      setStatus("后端配置已加载");
    } catch {
      setSettings(DEFAULT_SETTINGS);
      setSettingsDraft(DEFAULT_SETTINGS);
      setStatus(`后端未连接，已使用默认地址 ${DEFAULT_SETTINGS.api_base_url}`);
    }
    await refreshSessions();
  }

  async function refreshSessions() {
    try {
      setSessions(await getSessions(apiBaseUrl));
    } catch (error) {
      setStatus(`后端未连接，暂时无法加载会话（${apiBaseUrl}）`);
    }
  }

  async function refreshDocuments() {
    try {
      setDocuments(await getDocuments(apiBaseUrl));
    } catch (error) {
      setStatus(`后端未连接，暂时无法加载文档（${apiBaseUrl}）`);
    }
  }

  async function selectSession(sessionId: string) {
    setCurrentSessionId(sessionId);
    setPage("chat");
    setOpenSessionMenuId(null);

    try {
      const history = await getSessionMessages(apiBaseUrl, sessionId);
      setMessagesBySession((prev) => ({ ...prev, [sessionId]: history }));
      setStatus(history.length ? `已加载会话历史: ${sessionId}` : `会话暂无历史: ${sessionId}`);
    } catch (error) {
      setMessagesBySession((prev) => ({ ...prev, [sessionId]: prev[sessionId] || [] }));
      setStatus(`会话历史加载失败: ${String(error)}`);
    }
  }

  function createSession() {
    const nextId = `session_${Date.now()}`;
    pendingReferencesRef.current = [];
    setCurrentSessionId(nextId);
    setMessagesBySession((prev) => ({ ...prev, [nextId]: [] }));
    setInput("");
    setPage("chat");
    setStatus(`已创建会话: ${nextId}`);
  }

  function togglePinSession(sessionId: string) {
    setPinnedSessionIds((prev) => (prev.includes(sessionId) ? prev.filter((item) => item !== sessionId) : [sessionId, ...prev]));
    setOpenSessionMenuId(null);
  }

  function renameSession(session: SessionInfo) {
    const nextTitle = window.prompt("重命名会话", getSessionTitle(session));
    const normalized = nextTitle?.trim();
    if (!normalized) {
      setOpenSessionMenuId(null);
      return;
    }

    setSessionTitleOverrides((prev) => ({ ...prev, [session.session_id]: normalized }));
    setOpenSessionMenuId(null);
    setStatus(`会话已重命名为: ${normalized}`);
  }

  function requestDeleteSession(session: SessionInfo) {
    const title = getSessionTitle(session);
    const confirmed = window.confirm(`确定删除会话「${title}」吗？此操作会删除本地历史记录。`);
    if (!confirmed) return;
    void deleteSessionById(session.session_id);
  }

  async function deleteSessionById(sessionId: string) {
    try {
      await deleteSession(apiBaseUrl, sessionId);
      setMessagesBySession((prev) => {
        const clone = { ...prev };
        delete clone[sessionId];
        if (!clone.session_default) clone.session_default = [];
        return clone;
      });
      if (sessionId === currentSessionId) {
        setCurrentSessionId("session_default");
      }
      setSessionTitleOverrides((prev) => {
        const clone = { ...prev };
        delete clone[sessionId];
        return clone;
      });
      setPinnedSessionIds((prev) => prev.filter((item) => item !== sessionId));
      setOpenSessionMenuId(null);
      setStatus(`已删除会话: ${sessionId}`);
      await refreshSessions();
    } catch (error) {
      setStatus(`删除失败: ${String(error)}`);
    }
  }

  async function handleDeleteSession() {
    try {
      await deleteSession(apiBaseUrl, currentSessionId);
      setMessagesBySession((prev) => {
        const clone = { ...prev };
        delete clone[currentSessionId];
        if (!clone.session_default) clone.session_default = [];
        return clone;
      });
      setCurrentSessionId("session_default");
      setStatus(`已删除会话: ${currentSessionId}`);
      await refreshSessions();
    } catch (error) {
      setStatus(`删除失败: ${String(error)}`);
    }
  }

  function handleInputKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (sending) {
      event.preventDefault();
      return;
    }
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      void sendMessage();
    }
  }

  async function sendMessage() {
    const text = input.trim();
    if (!text || sending) return;

    const activeSessionId = currentSessionId;
    setInput("");
    setSending(true);
    pendingReferencesRef.current = [];
    setMessagesBySession((prev) => ({
      ...prev,
      [activeSessionId]: [...(prev[activeSessionId] || []), { role: "user", content: text }],
    }));
    setMessagesBySession((prev) => ({
      ...prev,
      [activeSessionId]: [...(prev[activeSessionId] || []), { role: "assistant", content: "" }],
    }));

    try {
      await streamChat({
        apiBaseUrl,
        message: text,
        sessionId: activeSessionId,
        scoreThreshold: settingsDraft.default_score_threshold,
        onChunk: (chunk: StreamChunk) => {
          if (chunk.type === "meta") {
            pendingReferencesRef.current = ((chunk.metadata?.references || []) as ReferenceItem[]) ?? [];
            return;
          }
          if (chunk.type === "token") {
            queueAssistantChunk(activeSessionId, chunk.content ?? "");
          }
        },
      });
      await waitForAssistantQueueToDrain();
      attachAssistantReferences(activeSessionId, pendingReferencesRef.current);
      setStatus("回答完成");
      await refreshSessions();
    } catch (error) {
      pendingReferencesRef.current = [];
      setStatus(`发送失败: ${String(error)}`);
    } finally {
      setSending(false);
    }
  }

  async function handleSaveSettings() {
    try {
      const saved = await updateSettings(apiBaseUrl, settingsDraft);
      setSettings(saved);
      setSettingsDraft(saved);
      setStatus("设置已保存");
    } catch (error) {
      setStatus(`设置保存失败: ${String(error)}`);
    }
  }

  async function handleUploadDocument() {
    if (!uploadFile) return;
    try {
      setDocBusy(true);
      await uploadDocumentFile(apiBaseUrl, uploadFile);
      setUploadFile(null);
      notifyStatus(`上传成功: ${uploadFile.name}`);
      await refreshDocuments();
    } catch (error) {
      notifyStatus(`上传失败: ${String(error)}`);
    } finally {
      setDocBusy(false);
    }
  }

  function handleUploadDrop(event: DragEvent<HTMLLabelElement>) {
    event.preventDefault();
    const file = event.dataTransfer.files?.[0];
    if (file) setUploadFile(file);
  }

  async function handleRebuildDocuments() {
    try {
      setDocBusy(true);
      await rebuildDocuments(apiBaseUrl);
      notifyStatus("索引重建完成");
      await refreshDocuments();
    } catch (error) {
      notifyStatus(`重建失败: ${String(error)}`);
    } finally {
      setDocBusy(false);
    }
  }

  async function handleDeleteDocument(filename: string) {
    try {
      setDeletingDocumentName(filename);
      await removeDocument(apiBaseUrl, filename);
      notifyStatus(`删除成功: ${filename}`);
      await refreshDocuments();
    } catch (error) {
      notifyStatus(`删除失败: ${String(error)}`);
    } finally {
      setDeletingDocumentName(null);
    }
  }

  return (
    <div className="lobe-shell">
      {toast && <div className="lobe-toast">{toast}</div>}
      <aside className="lobe-sidebar">
        <div className="lobe-logo">
          <img className="lobe-logo-icon" src="/assets/rag-app-icon.png" alt="" />
          <div>
            <h1>RAG</h1>
            <p>Knowledge Agent</p>
          </div>
        </div>

        <div className="lobe-side-card">
          <div className="lobe-side-card-icon">
            <Sparkles size={16} />
          </div>
          <div>
            <strong>RAG 工作台</strong>
            <span>知识检索与对话流已就绪</span>
          </div>
        </div>

        <button className="lobe-btn lobe-btn-primary" onClick={createSession}>
          <Plus size={16} />
          新建会话
        </button>

        <nav className="lobe-nav">
          {(["chat", "documents", "settings"] as PageKey[]).map((item) => {
            const Icon = PAGE_ICONS[item];
            return (
              <button key={item} className={item === page ? "lobe-nav-item active" : "lobe-nav-item"} onClick={() => setPage(item)}>
                <Icon size={16} />
                {PAGE_LABELS[item]}
              </button>
            );
          })}
        </nav>

        <div className="lobe-sidebar-title">会话列表</div>
        <div className="lobe-session-list">
          {sortedSessions.map((session) => {
            const sessionTitle = getSessionTitle(session);
            const isPinned = pinnedSessionIds.includes(session.session_id);
            return (
              <div
                key={session.session_id}
                className={session.session_id === currentSessionId ? "lobe-session-row active" : "lobe-session-row"}
              >
                <button
                  className="lobe-session-item"
                  onClick={() => {
                    void selectSession(session.session_id);
                  }}
                  title={sessionTitle}
                >
                  <span>{sessionTitle}</span>
                  <small>{session.message_count}</small>
                </button>
                <button
                  className="lobe-session-more"
                  aria-label="会话操作"
                  onClick={(event) => {
                    event.stopPropagation();
                    setOpenSessionMenuId((prev) => (prev === session.session_id ? null : session.session_id));
                  }}
                >
                  <MoreHorizontal size={16} />
                </button>
                {openSessionMenuId === session.session_id && (
                  <div className="lobe-session-menu">
                    <button onClick={() => togglePinSession(session.session_id)}>
                      <Pin size={14} />
                      {isPinned ? "取消置顶" : "置顶"}
                    </button>
                    <button onClick={() => renameSession(session)}>
                      <Pencil size={14} />
                      重命名
                    </button>
                    <button className="danger" onClick={() => requestDeleteSession(session)}>
                      <Trash2 size={14} />
                      删除
                    </button>
                  </div>
                )}
              </div>
            );
          })}
        </div>

        <button className="lobe-btn lobe-btn-ghost danger lobe-current-delete" onClick={handleDeleteSession}>
          <Trash2 size={15} />
          删除当前会话
        </button>

        <div className="lobe-status">
          <div className="lobe-status-icon">
            <Sparkles size={15} />
          </div>
          <div>
            <strong>RAG 工作台</strong>
            <span>{status}</span>
          </div>
        </div>
      </aside>

      <main className="lobe-main">
        <header className="lobe-topbar">
          <div>
            <span className="lobe-kicker">
              <Bot size={14} />
              LangChain ReAct Agent
            </span>
            <h2>{PAGE_LABELS[page]}</h2>
            <p>{apiBaseUrl}</p>
          </div>
          <button className="lobe-btn lobe-btn-ghost" onClick={() => void refreshSessions()}>
            <RefreshCcw size={15} />
            刷新
          </button>
        </header>

        {page === "chat" && (
          <section className="lobe-chat-layout">
            <div className="lobe-chat-scroller" ref={scrollerRef}>
              {isHome ? (
                <div className="lobe-welcome">
                  <div className="lobe-welcome-mark">
                    <img src="/assets/rag-app-icon.png" alt="" />
                  </div>
                  <span className="lobe-kicker">
                    <Database size={14} />
                    Knowledge Ready
                  </span>
                  <h3>把资料变成可对话的知识现场</h3>
                  <p>上传文档、追问细节、查看来源，让答案和你的知识库保持同频。</p>
                  <div className="lobe-prompt-grid">
                    {["总结最近上传的文档", "找出资料里的关键结论", "生成一份实现方案"].map((prompt) => (
                      <button key={prompt} onClick={() => setInput(prompt)}>
                        {prompt}
                      </button>
                    ))}
                  </div>
                </div>
              ) : (
                <div className="lobe-messages">
                  {currentMessages.map((message, index) => (
                    <div key={index} className={message.role === "user" ? "lobe-message user" : "lobe-message assistant"}>
                      <div className="lobe-avatar">{message.role === "user" ? "U" : "AI"}</div>
                      <div className="lobe-message-body">
                        <div className="lobe-bubble">
                        {message.role === "assistant" ? (
                          message.content.trim() ? (
                            <MessageMarkdown content={message.content} />
                          ) : (
                            <div className="lobe-thinking">
                              <Loader2 size={14} className="spin" />
                              <span>正在思考...</span>
                            </div>
                          )
                        ) : (
                          message.content
                        )}
                        </div>
                        {message.role === "assistant" && settingsDraft.show_references && (message.references?.length || 0) > 0 && (
                          <section className="lobe-references">
                            <div className="lobe-ref-title">
                              <Database size={14} />
                              参考来源
                            </div>
                            {message.references?.map((ref) => (
                              <article key={`${ref.source}-${ref.rank}`} className="lobe-reference-item">
                                <header>
                                  <strong>{ref.rank}</strong>
                                  <span>{ref.source}</span>
                                </header>
                                <p>{ref.chunk_preview}</p>
                              </article>
                            ))}
                          </section>
                        )}
                      </div>
                    </div>
                  ))}
                  {/* Legacy global references renderer removed after references moved onto assistant messages.
                    <section className="lobe-references">
                      <div className="lobe-ref-title">
                        <Database size={14} />
                        参考来源
                      </div>
                      {references.map((ref) => (
                        <article key={`${ref.source}-${ref.rank}`} className="lobe-reference-item">
                          <header>
                            <strong>{ref.rank}</strong>
                            <span>{ref.source}</span>
                          </header>
                          <p>{ref.chunk_preview}</p>
                        </article>
                      ))}
                    </section>
                  */}
                </div>
              )}
            </div>

            <div className="lobe-composer-wrap fixed-composer">
              <div className="lobe-composer">
                <textarea
                  value={input}
                  onChange={(event) => setInput(event.target.value)}
                  onKeyDown={handleInputKeyDown}
                  disabled={sending}
                  onInput={(event) => {
                    const target = event.currentTarget;
                    target.style.height = "";
                    target.style.height = `${Math.min(target.scrollHeight, 180)}px`;
                  }}
                  rows={1}
                  placeholder={sending ? "模型回复中，请稍候..." : "发送消息，Enter 发送，Shift+Enter 换行"}
                />
                <button className="lobe-btn lobe-btn-primary send" onClick={sendMessage} disabled={sending}>
                  {sending ? <Loader2 size={15} className="spin" /> : <Send size={15} />}
                  发送
                </button>
              </div>
            </div>
          </section>
        )}

        {page === "documents" && (
          <section className="lobe-panel-stack">
            <section className="lobe-panel lobe-upload-panel">
              <div className="lobe-panel-heading">
                <div>
                  <h3>知识库管理</h3>
                  <p>上传 Markdown 或文本资料，然后重建索引即可用于对话。</p>
                </div>
                <button className="lobe-btn lobe-btn-ghost" disabled={docBusy} onClick={() => void refreshDocuments()}>
                  刷新
                </button>
              </div>
              <div className="lobe-upload-row">
                <label
                  className={uploadFile ? "lobe-upload-drop has-file" : "lobe-upload-drop"}
                  htmlFor="document-upload"
                  onDragOver={(event) => event.preventDefault()}
                  onDrop={handleUploadDrop}
                >
                  <input
                    id="document-upload"
                    className="lobe-file-input"
                    type="file"
                    accept=".txt,.md"
                    onChange={(event) => setUploadFile(event.target.files?.[0] || null)}
                  />
                  <span className="lobe-upload-icon">
                    <FileUp size={22} />
                  </span>
                  <span className="lobe-upload-copy">
                    <strong>{uploadFile ? uploadFile.name : "点击选择文件，或拖入这里"}</strong>
                    <small>{uploadFile ? "文件已就绪，点击右侧上传后写入知识库" : "支持 .txt / .md，适合项目说明、笔记、需求文档"}</small>
                  </span>
                </label>
                <div className="lobe-upload-actions">
                  <button className="lobe-btn lobe-btn-primary" disabled={!uploadFile || docBusy} onClick={handleUploadDocument}>
                    {docBusy ? "处理中" : "上传到知识库"}
                  </button>
                  <button className="lobe-btn lobe-btn-ghost" disabled={docBusy} onClick={handleRebuildDocuments}>
                    重建索引
                  </button>
                </div>
              </div>
            </section>

            <section className="lobe-panel">
              <div className="lobe-panel-heading compact">
                <div>
                  <h3>文档列表</h3>
                  <p>当前已收录的知识文件和分片情况。</p>
                </div>
              </div>
              <div className="lobe-doc-table head">
                <span>文件</span>
                <span>分片</span>
                <span>操作</span>
              </div>
              <div className="lobe-doc-table-body">
                {documents.map((doc) => (
                  <div key={doc.filename} className="lobe-doc-table row">
                    <div>
                      <strong>{doc.filename}</strong>
                      <p>{doc.preview || "暂无预览"}</p>
                    </div>
                    <span>{doc.chunk_count}</span>
                    <button
                      className="lobe-btn lobe-btn-ghost danger"
                      disabled={deletingDocumentName !== null}
                      onClick={() => void handleDeleteDocument(doc.filename)}
                    >
                      {deletingDocumentName === doc.filename ? "删除中" : "删除"}
                    </button>
                  </div>
                ))}
                {documents.length === 0 && (
                  <div className="lobe-empty-state">
                    <Database size={24} />
                    <strong>还没有可检索的文档</strong>
                    <span>先上传一份 .txt 或 .md 文件，系统会将它分片并加入向量知识库。</span>
                  </div>
                )}
              </div>
            </section>
          </section>
        )}

        {page === "settings" && (
          <section className="lobe-panel-stack">
            <section className="lobe-panel">
              <h3>接口配置</h3>
              <label>
                API 地址
                <input
                  value={settingsDraft.api_base_url}
                  onChange={(event) => setSettingsDraft((prev) => ({ ...prev, api_base_url: event.target.value }))}
                />
              </label>
              <label>
                默认召回阈值
                <input
                  type="number"
                  min={0}
                  max={1}
                  step={0.05}
                  value={settingsDraft.default_score_threshold}
                  onChange={(event) =>
                    setSettingsDraft((prev) => ({ ...prev, default_score_threshold: Number(event.target.value) }))
                  }
                />
              </label>
            </section>

            <section className="lobe-panel">
              <h3>显示选项</h3>
              <label className="lobe-switch">
                <input
                  type="checkbox"
                  checked={settingsDraft.show_references}
                  onChange={(event) => setSettingsDraft((prev) => ({ ...prev, show_references: event.target.checked }))}
                />
                <span>显示参考来源</span>
              </label>
              <label className="lobe-switch">
                <input
                  type="checkbox"
                  checked={settingsDraft.show_debug}
                  onChange={(event) => setSettingsDraft((prev) => ({ ...prev, show_debug: event.target.checked }))}
                />
                <span>显示调试信息</span>
              </label>
              <div className="lobe-toolbar">
                <button className="lobe-btn lobe-btn-primary" onClick={handleSaveSettings}>
                  保存设置
                </button>
                <button className="lobe-btn lobe-btn-ghost" onClick={() => setSettingsDraft(settings)}>
                  回滚
                </button>
              </div>
            </section>
          </section>
        )}
      </main>
    </div>
  );
}

export default App;




