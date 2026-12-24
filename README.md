# LibFlow AI — Dokumentasi & Kode Praktikum Agentic AI

**Devita Anggraeni** · NIM **24090026**  
D4 Teknik Informatika · Universitas Harkat Negeri · Mata Kuliah Machine Learning (3 SKS)

- **Laporan lengkap bergambar:** [docs/LAPORAN_HASIL_PRAKTIKUM.md](docs/LAPORAN_HASIL_PRAKTIKUM.md)
- **Bukti hasil `pytest` (27 passed):** [docs/hasil-uji-pytest.txt](docs/hasil-uji-pytest.txt)
- **Folder screenshot live:** [docs/screenshots/](docs/screenshots/)
- **Kode sumber rujukan:** [kucingcoder/Agentic-AI (`libflow-ai`)](https://github.com/kucingcoder/Agentic-AI/tree/main/libflow-ai)
- **Demo daring rujukan:** [https://agentic.nouren.web.id/](https://agentic.nouren.web.id/)

---

## Pengembangan yang Dikerjakan

- **Praktikum 1:** observasi skenario A–D, percakapan multi-giliran (`chat_messages`), uji batas layanan (`graph.py:424`), dan analisis metrik token/latensi.
- **Praktikum 2:** tool **`list_my_loans`** (filter `ACTIVE`) & **`get_room_detail`** (*case-insensitive*) pada LangGraph (`schemas.py`, `graph.py`) dan server MCP (`mcp_server/server.py`).
- **Praktikum 3:** perbaikan *single source of truth* **`max_room_duration_hours`** (`library_service.py`), guardrail baru **`max_booking_days_ahead = 7`** (`config.py`, `guardrails.py`, `graph.py`), serta 15 unit/integration test baru di `tests/test_praktikum.py`.

## Cara Menjalankan

```bash
cp .env.example .env       # isi SUMOPOD_API_KEY (atau endpoint OpenAI-compatible lain)
uv venv
uv pip install -e ".[dev]"
uv run pytest -v           # berjalan tanpa API key (27 passed)
uv run python -m app.main  # buka http://127.0.0.1:8000
```

> File `.env` sudah masuk `.gitignore` sehingga API key tidak pernah ikut ter-commit.
