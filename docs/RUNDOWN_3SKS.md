# Rundown Mengajar 3 SKS (100 Menit) — LibFlow AI

**Topik**: Bedah Tech Stack & Implementasi Nyata Agentic AI (Studi Kasus Perpustakaan Universitas Harkat Negeri)

| Waktu | Durasi | Aktivitas | File / Tab yang Dibuka |
| :--- | :--- | :--- | :--- |
| 00–15 | 15 mnt | Review konsep dari `Memahami Agentic AI.pdf` (Slide 1–10) | PDF materi |
| 15–35 | 20 mnt | **Bedah Tech Stack**: LangGraph, MCP, Pydantic v2, RAG BM25, Idempotency, HITL, Observability | `docs/TECH_STACK.md` |
| 35–55 | 20 mnt | **4 Live Demo** dengan DeepSeek SumoPod (lihat daftar skenario di bawah) | Web UI (`http://127.0.0.1:8000`) |
| 55–75 | 20 mnt | Tur kode singkat (hanya 3 titik integrasi utama) | `llm.py`, `mcp_server/server.py`, `graph.py` |
| 75–95 | 20 mnt | **Diskusi / Eksperimen Mahasiswa**: ubah aturan di `data/policy/aturan_ruang.md` atau bahas ekstensi ke sistem kampus nyata | `data/policy/`, Control Tower |
| 95–100 | 5 mnt | Evaluasi token, latensi, dan kapan **cukup** pakai workflow biasa | Tab Control Tower |

## 4 Skenario Live Demo Siap Klik

1. **Pinjam Buku Normal (`2301001` — Raka Pratama)**
   - Klik tombol *Pinjam Buku Normal* → stok `BK-001` berkurang di database + tombol **Unduh PDF Bukti Resmi** muncul.
2. **Buku Habis + Rekomendasi Alternatif (`2301001` — Raka Pratama)**
   - Klik *Buku Habis + Alternatif* (`BK-003` stok `0`) → agen mencari buku kategori **AI & ML** lain yang tersedia.
3. **Ruang Bentrok (`2301001` — Raka Pratama)**
   - Klik *Ruang Bentrok* (`RM-B` besok 13:00–15:00 sudah dipakai Bima) → agen mendeteksi konflik dan menawarkan ruang/slot alternatif.
4. **Human-in-the-Loop & Fault Injection**
   - Klik *HITL (> 2 jam)* (`RM-C` 09:00–12:00) → agen **tidak langsung booking**, tapi membuat antrian **PENDING** di tab **Control Tower** untuk di-Approve/Reject.
   - Nyalakan toggle **API Katalog Buku (503)** di Control Tower → ulangi pencarian buku → tunjukkan kolom **Retry Otomatis** bertambah dan agen tetap merespons dengan rapi.
