from typing import Any, TypedDict


class AgentState(TypedDict, total=False):
    thread_id: str
    nim: str
    user_message: str
    policy_context: str
    messages: list[dict[str, Any]]
    iterations: int
    max_steps: int
    final_answer: str
    pending_approval: dict[str, Any] | None
    pdf_urls: list[str]
    status: str  # "completed" | "waiting_approval" | "error"
