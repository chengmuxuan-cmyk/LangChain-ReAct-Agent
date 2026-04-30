import { type KeyboardEvent, useEffect, useMemo, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import remarkMath from "remark-math";
import rehypeKatex from "rehype-katex";
import rehypeHighlight from "rehype-highlight";
import {
  Bot,
  Database,
  FolderOpen,
  Loader2,
  MessageSquare,
  Plus,
  RefreshCcw,
  Send,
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

function mergeStreamText(current: string, incoming: string): string {
  if (!incoming) return current;
  if (!current) return incoming;

  // Full-content frame: replace current content directly.
  if (incoming.startsWith(current)) return incoming;
  // Replayed/duplicate frame.
  if (current.startsWith(incoming) || current.endsWith(incoming)) return current;

  // Delta frame with overlap on boundary.
  const maxOverlap = Math.min(current.length, incoming.length);
  for (let size = maxOverlap; size > 0; size -= 1) {
    if (current.slice(-size) === incoming.slice(0, size)) {
      return current + incoming.slice(size);
    }
  }
  return current + incoming;
}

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
  const [references, setReferences] = useState<ReferenceItem[]>([]);
  const [documents, setDocuments] = useState<DocumentInfo[]>([]);
  const [uploadFile, setUploadFile] = useState<File | null>(null);
  const [docBusy, setDocBusy] = useState(false);
  const scrollerRef = useRef<HTMLDivElement | null>(null);
  const pendingAssistantBySessionRef = useRef<Record<string, string>>({});
  const flushRafRef = useRef<number | null>(null);
  const [status, setStatus] = useState("系统已连接");

  const apiBaseUrl = settingsDraft.api_base_url || settings.api_base_url;
  const currentMessages = useMemo(() => messagesBySession[currentSessionId] || [], [messagesBySession, currentSessionId]);
  const isHome = page === "chat" && currentMessages.length === 0;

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
  }, [page, currentMessages, sending, references]);

  useEffect(() => {
    return () => {
      if (flushRafRef.current !== null) {
        window.cancelAnimationFrame(flushRafRef.current);
      }
    };
  }, []);

  function flushAssistantQueue() {
    flushRafRef.current = null;
    const pendingMap = pendingAssistantBySessionRef.current;
    if (!Object.keys(pendingMap).length) return;

    setMessagesBySession((prev) => {
      const next = { ...prev };
      for (const [sessionId, queued] of Object.entries(pendingMap)) {
        if (!queued) continue;
        const rows = [...(next[sessionId] || [])];
        const last = rows[rows.length - 1];
        if (last && last.role === "assistant") {
          last.content = mergeStreamText(last.content, queued);
          next[sessionId] = rows;
        }
      }
      return next;
    });

    pendingAssistantBySessionRef.current = {};
  }

  function queueAssistantChunk(sessionId: string, incoming: string) {
    const chunk = normalizeStreamChunk(incoming);
    if (!chunk) return;
    const pendingMap = pendingAssistantBySessionRef.current;
    pendingMap[sessionId] = mergeStreamText(pendingMap[sessionId] || "", chunk);

    if (flushRafRef.current === null) {
      flushRafRef.current = window.requestAnimationFrame(flushAssistantQueue);
    }
  }

  async function boot() {
    try {
      const loaded = await getSettings(DEFAULT_SETTINGS.api_base_url);
      setSettings(loaded);
      setSettingsDraft(loaded);
      setStatus("配置已加载");
    } catch {
      setSettings(DEFAULT_SETTINGS);
      setSettingsDraft(DEFAULT_SETTINGS);
      setStatus("使用默认配置");
    }
    await refreshSessions();
  }

  async function refreshSessions() {
    try {
      setSessions(await getSessions(apiBaseUrl));
    } catch (error) {
      setStatus(`会话加载失败: ${String(error)}`);
    }
  }

  async function refreshDocuments() {
    try {
      setDocuments(await getDocuments(apiBaseUrl));
    } catch (error) {
      setStatus(`文档加载失败: ${String(error)}`);
    }
  }

  function createSession() {
    const nextId = `session_${Date.now()}`;
    setCurrentSessionId(nextId);
    setMessagesBySession((prev) => ({ ...prev, [nextId]: [] }));
    setReferences([]);
    setInput("");
    setPage("chat");
    setStatus(`已创建会话: ${nextId}`);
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
      setReferences([]);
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

    setInput("");
    setSending(true);
    setReferences([]);
    setMessagesBySession((prev) => ({
      ...prev,
      [currentSessionId]: [...(prev[currentSessionId] || []), { role: "user", content: text }],
    }));
    setMessagesBySession((prev) => ({
      ...prev,
      [currentSessionId]: [...(prev[currentSessionId] || []), { role: "assistant", content: "" }],
    }));

    try {
      await streamChat({
        apiBaseUrl,
        message: text,
        sessionId: currentSessionId,
        scoreThreshold: settingsDraft.default_score_threshold,
        onChunk: (chunk: StreamChunk) => {
          if (chunk.type === "meta") {
            setReferences(((chunk.metadata?.references || []) as ReferenceItem[]) ?? []);
            return;
          }
          if (chunk.type === "token") {
            queueAssistantChunk(currentSessionId, chunk.content ?? "");
          }
        },
      });
      flushAssistantQueue();
      setStatus("回答完成");
      await refreshSessions();
    } catch (error) {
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
      setStatus(`上传成功: ${uploadFile.name}`);
      await refreshDocuments();
    } catch (error) {
      setStatus(`上传失败: ${String(error)}`);
    } finally {
      setDocBusy(false);
    }
  }

  async function handleRebuildDocuments() {
    try {
      setDocBusy(true);
      await rebuildDocuments(apiBaseUrl);
      setStatus("索引重建完成");
      await refreshDocuments();
    } catch (error) {
      setStatus(`重建失败: ${String(error)}`);
    } finally {
      setDocBusy(false);
    }
  }

  async function handleDeleteDocument(filename: string) {
    try {
      setDocBusy(true);
      await removeDocument(apiBaseUrl, filename);
      setStatus(`已删除: ${filename}`);
      await refreshDocuments();
    } catch (error) {
      setStatus(`删除失败: ${String(error)}`);
    } finally {
      setDocBusy(false);
    }
  }

  return (
    <div className="lobe-shell">
      <aside className="lobe-sidebar">
        <div className="lobe-logo">
          <div className="lobe-logo-icon">
            <Bot size={18} />
          </div>
          <div>
            <h1>LobeRAG</h1>
            <p>Chat Workspace</p>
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
          {sessions.map((session) => (
            <button
              key={session.session_id}
              className={session.session_id === currentSessionId ? "lobe-session-item active" : "lobe-session-item"}
              onClick={() => {
                setCurrentSessionId(session.session_id);
                setPage("chat");
              }}
              title={session.updated_at}
            >
              <span>{session.session_id}</span>
              <small>{session.message_count}</small>
            </button>
          ))}
        </div>

        <button className="lobe-btn lobe-btn-ghost danger" onClick={handleDeleteSession}>
          <Trash2 size={15} />
          删除当前会话
        </button>

        <div className="lobe-status">{status}</div>
      </aside>

      <main className="lobe-main">
        <header className="lobe-topbar">
          <div>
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
                  <h3>你今天想完成什么？</h3>
                  <p>聊天框固定、Markdown 增强（LaTeX / Mermaid / 代码高亮）已接入。</p>
                </div>
              ) : (
                <div className="lobe-messages">
                  {currentMessages.map((message, index) => (
                    <div key={index} className={message.role === "user" ? "lobe-message user" : "lobe-message assistant"}>
                      <div className="lobe-avatar">{message.role === "user" ? "U" : "AI"}</div>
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
                    </div>
                  ))}
                  {settingsDraft.show_references && references.length > 0 && (
                    <section className="lobe-references">
                      <div className="lobe-ref-title">
                        <Database size={14} />
                        参考来源
                      </div>
                      {references.map((ref) => (
                        <article key={`${ref.source}-${ref.rank}`} className="lobe-reference-item">
                          <header>
                            <strong>#{ref.rank}</strong>
                            <span>{ref.source}</span>
                          </header>
                          <p>{ref.chunk_preview}</p>
                        </article>
                      ))}
                    </section>
                  )}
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
            <section className="lobe-panel">
              <h3>知识库管理</h3>
              <div className="lobe-toolbar">
                <input type="file" accept=".txt,.md" onChange={(event) => setUploadFile(event.target.files?.[0] || null)} />
                <button className="lobe-btn lobe-btn-primary" disabled={!uploadFile || docBusy} onClick={handleUploadDocument}>
                  上传
                </button>
                <button className="lobe-btn lobe-btn-ghost" disabled={docBusy} onClick={handleRebuildDocuments}>
                  重建索引
                </button>
                <button className="lobe-btn lobe-btn-ghost" disabled={docBusy} onClick={() => void refreshDocuments()}>
                  刷新
                </button>
              </div>
            </section>

            <section className="lobe-panel">
              <h3>文档列表</h3>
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
                    <button className="lobe-btn lobe-btn-ghost danger" disabled={docBusy} onClick={() => void handleDeleteDocument(doc.filename)}>
                      删除
                    </button>
                  </div>
                ))}
                {documents.length === 0 && <p className="lobe-empty">暂无文档，请先上传。</p>}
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




