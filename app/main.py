from contextlib import asynccontextmanager
import json
from pathlib import Path
import queue
import threading
import uuid
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.agent.graph import run_library_agent
from app.config import get_settings
from app.db.seed import seed_db
from app.services import library_service

BASE_DIR = Path(__file__).resolve().parent
WEB_DIR = BASE_DIR / "web"


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    settings.pdf_full_dir.mkdir(parents=True, exist_ok=True)
    seed_db()
    yield


app = FastAPI(
    title="LibFlow AI — Perpustakaan Universitas Harkat Negeri",
    version="1.0.0",
    lifespan=lifespan,
)

settings = get_settings()
settings.pdf_full_dir.mkdir(parents=True, exist_ok=True)

app.mount("/static", StaticFiles(directory=str(WEB_DIR)), name="static")
app.mount("/pdfs", StaticFiles(directory=str(settings.pdf_full_dir)), name="pdfs")


class AgentRequest(BaseModel):
    nim: str = Field(default="2301001")
    message: str = Field(min_length=2)
    thread_id: str | None = None


class ApprovalDecision(BaseModel):
    approved: bool
    note: str = ""


class FaultToggle(BaseModel):
    enabled: bool


@app.get("/")
def serve_index():
    return FileResponse(WEB_DIR / "index.html")


@app.get("/api/meta")
def get_meta():
    s = get_settings()
    return {
        "campus_name": s.campus_name,
        "library_name": s.library_name,
        "model": s.deepseek_model,
        "endpoint": s.sumopod_base_url,
        "max_steps": s.max_agent_steps,
        "max_room_duration_hours": s.max_room_duration_hours,
        "langfuse_enabled": s.langfuse_enabled,
    }


@app.get("/api/state")
def get_dashboard_state():
    return {
        "members": library_service.list_members(),
        "books": library_service.search_books() if not _is_fault_on("catalog_api") else [],
        "catalog_fault": _is_fault_on("catalog_api"),
        "loans": library_service.list_loans(),
        "rooms": library_service.list_rooms(),
        "bookings": library_service.list_bookings(),
        "approvals": library_service.list_pending_approvals(),
        "faults": library_service.list_faults(),
        "audit_logs": library_service.list_audit_logs(limit=25),
    }


def _is_fault_on(service_name: str) -> bool:
    for f in library_service.list_faults():
        if f["service_name"] == service_name:
            return bool(f["enabled"])
    return False


@app.post("/api/agent/chat")
def chat_with_agent(req: AgentRequest):
    tid = req.thread_id or f"THR-{uuid.uuid4().hex[:8].upper()}"
    return run_library_agent(thread_id=tid, nim=req.nim, user_message=req.message)


@app.post("/api/agent/chat/stream")
def chat_with_agent_stream(req: AgentRequest):
    """Streaming langkah kerja agen secara live (SSE) mirip checklist Antigravity."""
    tid = req.thread_id or f"THR-{uuid.uuid4().hex[:8].upper()}"
    event_q: queue.Queue[dict | None] = queue.Queue()

    def worker():
        try:
            result = run_library_agent(
                thread_id=tid,
                nim=req.nim,
                user_message=req.message,
                on_event=lambda ev: event_q.put(ev),
            )
            event_q.put({"type": "final", "data": result})
        finally:
            event_q.put(None)

    threading.Thread(target=worker, daemon=True).start()

    def generate():
        while True:
            item = event_q.get()
            if item is None:
                break
            yield f"data: {json.dumps(item, ensure_ascii=False)}\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream")


@app.post("/api/approvals/{approval_id}/decision")
def decide_approval(approval_id: str, body: ApprovalDecision):
    try:
        res = library_service.resolve_pending_approval(
            approval_id=approval_id,
            approved=body.approved,
            note=body.note,
        )
        library_service.log_audit(
            actor="pustakawan",
            event=f"approval:{res['status'].lower()}",
            detail=res,
        )
        return res
    except library_service.BusinessRuleError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/faults/{service_name}")
def toggle_fault(service_name: str, body: FaultToggle):
    try:
        res = library_service.set_fault(service_name, body.enabled)
        library_service.log_audit(
            actor="control-tower",
            event="fault_toggle",
            detail=res,
        )
        return res
    except library_service.BusinessRuleError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@app.post("/api/reset-demo")
def reset_demo():
    s = get_settings()
    if s.db_full_path.exists():
        s.db_full_path.unlink()
    seed_db()
    return {"status": "ok", "message": "Database demo berhasil direset ke kondisi awal."}


if __name__ == "__main__":
    import uvicorn

    s = get_settings()
    uvicorn.run("app.main:app", host=s.app_host, port=s.app_port, reload=True)
