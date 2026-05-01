export type PageKey = "chat" | "documents" | "settings";

export type AppSettings = {
  api_base_url: string;
  default_score_threshold: number;
  show_references: boolean;
  show_debug: boolean;
};

export type SessionInfo = {
  session_id: string;
  title?: string | null;
  message_count: number;
  updated_at: string;
};

export type ChatMessage = {
  role: "user" | "assistant";
  content: string;
  references?: ReferenceItem[];
};

export type ReferenceItem = {
  rank: number;
  source: string;
  chunk_preview: string;
  metadata: Record<string, unknown>;
};

export type StreamChunk = {
  type: "meta" | "token" | "error" | "done";
  content: string;
  session_id: string;
  metadata?: Record<string, unknown>;
};

export type DocumentInfo = {
  filename: string;
  chunk_count: number;
  preview: string;
  updated_at: string;
};

export type SessionMessagesResponse = {
  success: boolean;
  session_id: string;
  messages: ChatMessage[];
};
