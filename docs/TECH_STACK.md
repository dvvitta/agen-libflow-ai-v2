# Bedah Tech Stack — LibFlow AI (Universitas Harkat Negeri)

Dokumen ini menjadi panduan utama dosen saat membedah **teknologi, protokol, dan pola arsitektur industri** di kelas 2 SKS.

## 1. Kenapa Bukan `while` Loop + Chatbot Biasa?

| Kebutuhan Industri | Pendekatan Sederhana | Stack di LibFlow AI |
| :--- | :--- | :--- |
| Orkestrasi siklus otonom | `while True` manual | **LangGraph (`StateGraph`)** dengan *conditional routing* & batas `max_steps` |
| Standar koneksi ke tool/API | Fungsi acak di 1 file | **MCP (Model Context Protocol)** (`app/mcp_server/server.py`) |
| Keamanan argumen tool dari LLM | `json.loads` mentah | **Pydantic v2** (`app/agent/schemas.py`) |
| Kepatuhan kebijakan kampus | Prompt panjang di-hardcode | **RAG Ringan BM25** atas `data/policy/*.md` |
| Cegah double booking / double loan | Tidak ada | **Idempotency Key** (SHA-256) di SQLite |
| Error API sementara (503 / 504) | Aplikasi crash | **Retry + Fallback jujur** di `app/agent/graph.py` |
| Aksi berisiko (denda / > 2 jam) | Langsung dieksekusi | **Human-in-the-Loop Gate** (`pending_approvals`) |
| Pantau biaya & latensi | `print()` di terminal | **ExecutionTracer** + hook opsional **Langfuse** |
| Output bernilai nyata | Hanya teks chat | **ReportLab PDF** bukti resmi berlogo UHN |

## 2. Perbandingan Framework Agen (Diskusi Kelas)
- **LangGraph** *(dipakai di sini)*: paling cocok untuk **alur produksi terkontrol** (branching, retry, guardrail, HITL, observability).
- **CrewAI**: cocok untuk eksperimen *multi-agent roleplay* cepat.
- **OpenAI Agents SDK**: sangat ringkas bila ekosistemnya fokus ke OpenAI-compatible API.
- **Raw SDK Loop**: bagus untuk belajar dasar tool calling sebelum naik ke framework.

## 3. Kenapa SumoPod OpenAI-Compatible Penting?
Dengan memakai `openai` SDK standar (`base_url="https://ai.sumopod.com/v1"`), arsitektur menjadi **vendor-agnostic**: mengganti DeepSeek ke model lain cukup mengubah `.env` tanpa menyentuh kode agen.

## 4. File Kunci yang Ditampilkan di Kelas (Cukup 3 File)
1. `app/agent/llm.py` — koneksi provider-agnostic ke DeepSeek SumoPod.
2. `app/mcp_server/server.py` — cara mengekspos domain **Buku & Ruang Rapat** sebagai standar MCP.
3. `app/agent/graph.py` — siklus `retrieve_policy → llm_reason → execute_tools → observe` lengkap dengan retry & HITL.
