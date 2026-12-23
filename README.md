# LibFlow AI — Perpustakaan Universitas Harkat Negeri

Aplikasi **Agentic AI** pengelolaan **Buku** & **Ruang Rapat** menggunakan **DeepSeek (SumoPod)**, **LangGraph**, **MCP**, **Pydantic v2**, **FastAPI**, **SQLite**, dan **ReportLab PDF**.

## Prasyarat (Windows)
- **Python 3.11+** (centang **Add python.exe to PATH** saat install)
- **`uv`** *(disarankan)* — install lewat PowerShell:
  ```powershell
  powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
  ```
  *(Tutup lalu buka ulang PowerShell setelah selesai install.)*

## Cara Menjalankan di Windows (PowerShell)

### Opsi 1 — Pakai `uv` *(paling cepat)*
```powershell
cd libflow-ai
copy .env.example .env      # lalu buka .env & isi SUMOPOD_API_KEY
uv venv
uv pip install -e ".[dev]"
uv run python -m app.main
```

### Opsi 2 — Tanpa `uv` (pakai `pip` bawaan Python)
```powershell
cd libflow-ai
copy .env.example .env      # lalu buka .env & isi SUMOPOD_API_KEY
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
python -m app.main
```

> Jika PowerShell menolak `Activate.ps1` (error *execution policy*), jalankan sekali:
> ```powershell
> Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
> ```

Buka **`http://127.0.0.1:8000`** di browser. Database SQLite dan data awal otomatis dibuat saat server pertama kali menyala.

## Konfigurasi `.env`
```env
SUMOPOD_BASE_URL=https://ai.sumopod.com/v1
SUMOPOD_API_KEY=<isi-api-key-sumopod>
DEEPSEEK_MODEL=deepseek-v4.1-flash-1017
APP_HOST=127.0.0.1
APP_PORT=8000
```

## Fitur di Browser
- **Chat**: tanya/pinjam buku & booking ruang rapat dengan **live step checklist**, **memori percakapan (SQLite)**, dan **unduh PDF bukti resmi** bertanda tangan Kaprodi.
- **Katalog**: daftar buku, ruang rapat, dan jadwal terpakai real-time.
- **Kontrol**: pantau latensi/token/tool MCP dan **Persetujuan Pustakawan (HITL)**.

## Tips Demo di Kelas
- **Akses bersama lewat Wi-Fi kampus** (Windows):
  ```powershell
  uv run uvicorn app.main:app --host 0.0.0.0 --port 8000
  ```
  Cek IP laptop dengan `ipconfig`, lalu mahasiswa buka `http://<IPv4-laptop-dosen>:8000`.
- **Reset data demo**: klik tombol **Reset** di pojok kanan atas browser.
- **Unit test** (tanpa token API): `uv run pytest`
- **MCP Server** (opsional): `uv run python -m app.mcp_server.server`

---

<details>
<summary>Pengguna macOS / Linux</summary>

```bash
cd libflow-ai
cp .env.example .env      # lalu isi SUMOPOD_API_KEY
uv venv
uv pip install -e ".[dev]"
uv run python -m app.main
```
</details>

## Materi Ajar
- [docs/TECH_STACK.md](docs/TECH_STACK.md) — bedah teknologi & perbandingan framework
- [docs/RUNDOWN_2SKS.md](docs/RUNDOWN_2SKS.md) — panduan sesi 100 menit & skenario demo
