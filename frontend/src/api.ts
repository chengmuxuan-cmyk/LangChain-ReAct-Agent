import type { AppSettings, ChatMessage, DocumentInfo, SessionInfo, SessionMessagesResponse, StreamChunk } from "./types";

export const DEFAULT_SETTINGS: AppSettings = {
  api_base_url: "http://127.0.0.1:8000",
  default_score_threshold: 0.5,
  show_references: true,
  show_debug: false,
};

export async function requestJson<T>(apiBaseUrl: string, path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${apiBaseUrl}${path}`, init);
  if (!response.ok) {
    throw new Error(await response.text());
  }
  return (await response.json()) as T;
}

function yieldToBrowser(): Promise<void> {
  return new Promise((resolve) => window.setTimeout(resolve, 0));
}

export async function getSettings(apiBaseUrl: string): Promise<AppSettings> {
  const data = await requestJson<{ settings: AppSettings }>(apiBaseUrl, "/settings/");
  return data.settings;
}

export async function updateSettings(apiBaseUrl: string, settings: AppSettings): Promise<AppSettings> {
  const data = await requestJson<{ settings: AppSettings }>(apiBaseUrl, "/settings/", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(settings),
  });
  return data.settings;
}

export async function getSessions(apiBaseUrl: string): Promise<SessionInfo[]> {
  return requestJson<SessionInfo[]>(apiBaseUrl, "/chat/sessions");
}

export async function getSessionMessages(apiBaseUrl: string, sessionId: string): Promise<ChatMessage[]> {
  const data = await requestJson<SessionMessagesResponse>(apiBaseUrl, `/chat/sessions/${encodeURIComponent(sessionId)}/messages`);
  return data.messages || [];
}

export async function deleteSession(apiBaseUrl: string, sessionId: string): Promise<void> {
  await requestJson(apiBaseUrl, `/chat/sessions/${encodeURIComponent(sessionId)}`, { method: "DELETE" });
}

export async function getDocuments(apiBaseUrl: string): Promise<DocumentInfo[]> {
  const data = await requestJson<{ documents: DocumentInfo[] }>(apiBaseUrl, "/documents/");
  return data.documents || [];
}

export async function uploadDocumentFile(apiBaseUrl: string, file: File): Promise<void> {
  const formData = new FormData();
  formData.append("file", file);
  await requestJson(apiBaseUrl, "/documents/upload-file", { method: "POST", body: formData });
}

export async function rebuildDocuments(apiBaseUrl: string): Promise<void> {
  await requestJson(apiBaseUrl, "/documents/rebuild", { method: "POST" });
}

export async function removeDocument(apiBaseUrl: string, filename: string): Promise<void> {
  await requestJson(apiBaseUrl, `/documents/${encodeURIComponent(filename)}`, { method: "DELETE" });
}

export async function streamChat(params: {
  apiBaseUrl: string;
  message: string;
  sessionId: string;
  scoreThreshold: number;
  onChunk: (chunk: StreamChunk) => void;
}): Promise<void> {
  const { apiBaseUrl, message, sessionId, scoreThreshold, onChunk } = params;
  const controller = new AbortController();
  const timeoutMs = 90000;
  const timeoutId = window.setTimeout(() => controller.abort(), timeoutMs);

  try {
    const response = await fetch(`${apiBaseUrl}/chat/chat/stream`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      signal: controller.signal,
      body: JSON.stringify({
        message,
        session_id: sessionId,
        score_threshold: scoreThreshold,
      }),
    });

    if (!response.ok || !response.body) {
      throw new Error("流式接口不可用");
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let pending = "";

    try {
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        pending += decoder.decode(value, { stream: true });
        const frames = pending.split("\n\n");
        pending = frames.pop() || "";

        for (const frame of frames) {
          const line = frame.trim();
          if (!line.startsWith("data: ")) continue;
          const payload = JSON.parse(line.slice(6)) as StreamChunk;
          onChunk(payload);

          if (payload.type === "token") {
            await yieldToBrowser();
          }

          if (payload.type === "error") {
            throw new Error(payload.content || "流式返回错误");
          }
          if (payload.type === "done") {
            return;
          }
        }
      }
    } finally {
      await reader.cancel().catch(() => undefined);
    }
  } catch (error) {
    if ((error as DOMException)?.name === "AbortError") {
      throw new Error("流式请求超时或被中断");
    }
    throw error;
  } finally {
    window.clearTimeout(timeoutId);
    controller.abort();
  }
}
