import time
from typing import Any
from app.config import get_settings


class ExecutionTracer:
    """Pencatat jejak eksekusi agen untuk dashboard observability + hook opsional Langfuse."""

    def __init__(self, thread_id: str) -> None:
        self.thread_id = thread_id
        self.start_time = time.perf_counter()
        self.steps: list[dict[str, Any]] = []
        self.prompt_tokens = 0
        self.completion_tokens = 0
        self.tool_calls_count = 0
        self.retries_count = 0
        self._langfuse_trace = None

        settings = get_settings()
        if settings.langfuse_enabled and settings.langfuse_public_key and settings.langfuse_secret_key:
            try:
                from langfuse import Langfuse  # type: ignore

                client = Langfuse(
                    public_key=settings.langfuse_public_key,
                    secret_key=settings.langfuse_secret_key,
                    host=settings.langfuse_host,
                )
                self._langfuse_trace = client.trace(name="libflow-agent", session_id=thread_id)
            except Exception:
                self._langfuse_trace = None

    def add_step(self, phase: str, title: str, detail: Any, duration_ms: float | None = None, status: str = "ok") -> None:
        entry = {
            "step": len(self.steps) + 1,
            "phase": phase,
            "title": title,
            "detail": detail,
            "duration_ms": round(duration_ms, 1) if duration_ms is not None else None,
            "status": status,
        }
        self.steps.append(entry)
        if self._langfuse_trace:
            try:
                self._langfuse_trace.event(name=f"{phase}:{title}", metadata=entry)
            except Exception:
                pass

    def add_usage(self, prompt_tokens: int, completion_tokens: int) -> None:
        self.prompt_tokens += prompt_tokens or 0
        self.completion_tokens += completion_tokens or 0

    def summary(self) -> dict[str, Any]:
        total_ms = (time.perf_counter() - self.start_time) * 1000
        return {
            "thread_id": self.thread_id,
            "total_latency_ms": round(total_ms, 1),
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "total_tokens": self.prompt_tokens + self.completion_tokens,
            "tool_calls": self.tool_calls_count,
            "retries": self.retries_count,
            "steps": self.steps,
        }
