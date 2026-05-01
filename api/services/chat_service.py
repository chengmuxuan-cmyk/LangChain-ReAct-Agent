"""Chat adapter that keeps the existing API contract on top of ReactAgent."""
import time
from collections.abc import Iterator
from typing import Any

from api.services.session_store import append_exchange, load_messages


class ChatService:
    def __init__(self) -> None:
        self._agent: Any | None = None

    @property
    def agent(self) -> Any:
        if self._agent is None:
            from agent.react_agent import ReactAgent

            self._agent = ReactAgent()
        return self._agent

    @staticmethod
    def _map_reference(doc, rank: int) -> dict:
        metadata = doc.metadata or {}
        return {
            "rank": rank,
            "source": metadata.get("source", "unknown"),
            "chunk_preview": doc.page_content[:220].strip(),
            "metadata": metadata,
        }

    def build_context_metadata(self, message: str) -> dict:
        try:
            from agent.tools.agent_tools import rag as rag_service

            docs = rag_service.retriever_docs(message)
        except Exception:
            docs = []
        references = [self._map_reference(doc, index + 1) for index, doc in enumerate(docs)]
        return {
            "references": references,
            "source_snapshot": {"query": message, "retrieved_count": len(references)},
        }

    def stream_answer(self, message: str, session_id: str) -> Iterator[str]:
        history = load_messages(session_id)
        agent_history = [{"role": item["role"], "content": item["content"]} for item in history]
        yield from self.agent.execute_stream([*agent_history, {"role": "user", "content": message}])

    def hydrate_history_references(self, messages: list[dict]) -> list[dict]:
        hydrated = []
        last_user_message = ""

        for message in messages:
            current = dict(message)
            if current.get("role") == "user":
                last_user_message = str(current.get("content", ""))
            elif current.get("role") == "assistant" and last_user_message and not current.get("references"):
                current["references"] = self.build_context_metadata(last_user_message)["references"]
            hydrated.append(current)

        return hydrated

    @staticmethod
    def _merge_answer_chunks(chunks: Iterator[str]) -> str:
        answer = ""
        for chunk in chunks:
            if not chunk:
                continue
            if chunk.startswith(answer):
                answer = chunk
            elif answer.startswith(chunk) or answer.endswith(chunk):
                continue
            else:
                answer += chunk
        return answer.strip()

    def query(self, message: str, session_id: str) -> dict:
        started = time.time()
        answer = self._merge_answer_chunks(self.stream_answer(message, session_id))
        metadata = self.build_context_metadata(message)
        append_exchange(session_id, message, answer, metadata["references"])
        return {
            "answer": answer,
            "references": metadata["references"],
            "source_snapshot": metadata["source_snapshot"],
            "latency_ms": int((time.time() - started) * 1000),
        }


chat_service = ChatService()
