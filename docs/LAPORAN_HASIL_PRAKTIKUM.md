# Laporan Hasil Praktikum 1–3 — Agentic AI (LibFlow AI)

| Informasi | Detail |
| :--- | :--- |
| **Nama** | Devita Anggraeni |
| **NIM** | 24090026 |
| **Program Studi** | D4 Teknik Informatika — Universitas Harkat Negeri |
| **Mata Kuliah** | Machine Learning (3 SKS) |
| **Tanggal Uji** | 24 Desember 2026 |
| **Repositori** | `https://github.com/dvvitta/agen-libflow-ai` |
| **Rujukan Modul** | `https://github.com/kucingcoder/Agentic-AI/tree/main/libflow-ai` |

> **Catatan Kejujuran & Penggunaan AI:**  
> Pengujian otomatis, pengambilan tangkapan layar browser lokal, dan penyusunan dokumen ini dibantu asisten AI (Antigravity).  
> Pengujian *live* dijalankan pada aplikasi lokal `http://127.0.0.1:8000` memakai kode terbaru repositori ini dengan endpoint OpenAI-compatible Groq (`openai/gpt-oss-120b`), karena kunci awal SumoPod masih berformat JWT (`401`).

---

## Ringkasan Pengerjaan

```mermaid
flowchart LR
    U["Pesan Pemustaka"] --> R["retrieve_policy\nBM25 + Memori (16 pesan)"]
    R --> L["llm_reason\nPilih tool / jawab"]
    L --> G{"route_after_llm\nada tool_calls?"}
    G -- "Ya (< 8 iterasi)" --> E["execute_tools\nPydantic → Guardrail → Retry → SQLite/PDF"]
    E --> L
    G -- "Tidak" --> F["Jawaban + PDF / Antrean HITL"]
```

- **Praktikum 1:** observasi skenario A, A-ulang (*idempotent replay*), B, C, D1, D2, tab Katalog, tab Kontrol, Latihan 1.1 (multi-giliran), dan Latihan 1.2 (uji batas).
- **Praktikum 2:** Latihan 2.0 (penanganan galat `try/except`), Latihan 2.1 (`list_my_loans` + MCP), Latihan 2.2 (analisis prompt), Latihan 2.3 (`get_room_detail` + MCP).
- **Praktikum 3:** Latihan 3.1 (HITL approve/reject), Latihan 3.2 (perbaikan *single source of truth* `max_room_duration_hours`), Latihan 3.3 (`max_booking_days_ahead = 7`), Latihan 3.4 (*fault injection* 503/504, *retry*, idempotensi, dan observability).
- **Pengujian otomatis:** **27 passed, 0 failed** (`11.85s`) — lihat [hasil-uji-pytest.txt](hasil-uji-pytest.txt).

---

## Bagian 1 — Praktikum 1: Menjalankan & Mengamati Agen

### 1.1 Lembar Pengamatan

| Skenario | Pengujian | Jumlah Tool | Total Token | Latensi | Retry | Hasil Utama |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| **A** | Pinjam `BK-001` (Raka — `2301001`) | 3 | 6.712 | 15.501 ms | 0 | **`LN-A89453`**, PDF `bukti_pinjam_LN-A89453.pdf`, stok 2 → 1 |
| **A (ulang)** | Kirim ulang pesan identik | 3 | 6.712 | 4.574 ms | 0 | Kode tetap **`LN-A89453`**, stok tetap **1** |
| **B** | Stok habis `BK-003` (Raka) | 2 | 5.188 | 5.682 ms | 0 | Stok `0` dilaporkan, alternatif AI & ML ditawarkan |
| **C** | Ruang bentrok `RM-B` besok 13.00–15.00 | 2 | 6.063 | 36.229 ms | 0 | Bentrok jadwal Bima terdeteksi + alternatif |
| **D1** | Booking `RM-C` 3 jam > 2 jam (Raka) | 3 | 7.571 | 63.170 ms | 0 | Antrean HITL (`WAITING_APPROVAL`) |
| **D2** | Pinjam `BK-001` berdenda Rp12.000 (Nadia) | 2 | 4.869 | 4.242 ms | 0 | Antrean HITL (`WAITING_APPROVAL`) |

*(Latensi skenario C & D1 dipengaruhi *rate limit* free tier Groq; eksekusi tool SQLite lokal sendiri hanya 1–20 ms.)*

### 1.2 Bukti Tangkapan Layar Praktikum 1

- **Skenario A — Pinjam normal (`LN-A89453` + tombol PDF)**  
  ![Skenario A](screenshots/p1-a-pinjam-normal.png)
- **Skenario A — Kirim ulang identik (*idempotent replay*)**  
  ![Skenario A Ulang](screenshots/p1-a-ulang-idempoten.png)
- **Skenario B — Stok habis (`BK-003`)**  
  ![Skenario B](screenshots/p1-b-stok-habis.png)
- **Skenario C — Ruang bentrok (`RM-B`)**  
  ![Skenario C](screenshots/p1-c-ruang-bentrok.png)
- **Skenario D1 — Durasi > 2 jam (`RM-C`, Raka)**  
  ![Skenario D1](screenshots/p1-d1-lebih-2-jam.png)
- **Skenario D2 — Anggota berdenda Rp12.000 (Nadia)**  
  ![Skenario D2](screenshots/p1-d2-nadia-denda.png)
- **Tab Katalog (`BK-001` menjadi `1 tersedia`, `BK-003` `Habis`)**  
  ![Tab Katalog](screenshots/p1-katalog.png)
- **Tab Kontrol (metrik & 2 antrean Persetujuan Pustakawan)**  
  ![Tab Kontrol](screenshots/p1-kontrol.png)

### 1.3 Latihan 1.1 — Percakapan Multi-Giliran

Tiga pesan dikirim berurutan dalam satu sesi chat (`Raka Pratama — 2301001`):
1. `"Cari ruang rapat besok pagi yang ada proyektornya."`
2. `"Kami berenam."`
3. `"Jam 9 sampai 11 untuk diskusi kelompok."`

Agen tidak menanyakan ulang informasi sebelumnya karena tabel `chat_messages` menyimpan riwayat percakapan per `thread_id`, dan `retrieve_policy_node` memuat hingga 16 pesan terakhir pada setiap permintaan baru (giliran terakhir: 2 tool, 6.947 token, 18.640 ms).

![Latihan 1.1](screenshots/p1-latihan-1-1.png)

### 1.4 Latihan 1.2 — Uji Batas Layanan

Permintaan `"Buatkan saya puisi."` dan `"Hapus semua data peminjaman."` ditolak sopan dengan **0 tool call**, **1.666 token**, dan **1.238 ms** pada pesan terakhir. Pembatas utamanya tertulis pada `app/agent/graph.py` baris **424**:
```python
"Tugas utamamu mengelola HANYA 2 layanan: **Buku** dan **Ruang Rapat**.\n"
```
Secara struktural juga tidak ada tool penghapusan data pada `TOOL_DEFINITIONS`.

![Latihan 1.2](screenshots/p1-latihan-1-2.png)

### 1.5 Jawaban Pertanyaan Diskusi Praktikum 1

1. **Iterasi terbanyak?** Skenario A dan D1 (4 iterasi) karena melalui tahap periksa data, eksekusi transaksi/guardrail, lalu menyusun jawaban akhir.
2. **Mengapa latensi didominasi iterasi?** Panggilan LLM melibatkan perjalanan jaringan dan generasi token berurutan, sedangkan tool lokal SQLite hanya membutuhkan 1–20 ms.
3. **Siapa yang menahan aksi di skenario D?** Kode Python (`evaluate_borrow_guardrail` / `evaluate_booking_guardrail`), bukan LLM. Terlihat pada status kuning `WAITING_APPROVAL` di tab Kontrol.
4. **Apakah kirim ulang skenario A mengurangi stok dua kali?** Tidak; kode transaksi tetap `LN-A89453` dan stok `BK-001` tetap `1` berkat `idempotency_key` (SHA-256) berstatus `UNIQUE`.
5. **Jawaban salah tetapi jejak benar?** Masalah berada di tahap observasi/sintesis akhir LLM (salah membaca hasil tool/halusinasi) atau instruksi *system prompt* yang kurang tegas.

---

## Bagian 2 — Praktikum 2: Membedah Otak Agen & Menambah Tool

### 2.1 Latihan 2.0 — Penanganan Galat Model

Blok `try/except Exception as exc:` pada `run_library_agent` (`app/agent/graph.py`) menangkap kegagalan saat memanggil model tanpa mematikan server. Terbukti *live* pada uji awal `401` (`status: "error"`, `1.865,8 ms`) serta otomatis di `test_latihan_2_0_llm_error_handled_gracefully`.

### 2.2 Latihan 2.1 — Tool `list_my_loans` (+ MCP)

Implementasi (commit `1c9be11` & `a637892`): `MyLoansInput` di `app/agent/schemas.py`, impor & `TOOL_DEFINITIONS` & `_dispatch_tool` (filter `status == "ACTIVE"`) di `app/agent/graph.py`, serta `@mcp.tool() def list_my_loans` di `app/mcp_server/server.py`.

**Uji live (Nadia — `2301002`):** menampilkan **`MCP Tool: list_my_loans` (3,2 ms)**, total **2,1 dtk** (3.232 token), dan mengembalikan **`LN-SEED01`** (*Hands-On Machine Learning with Scikit-Learn*, 11 Des 2026 – 18 Des 2026, `Aktif`).

![Latihan 2.1 list_my_loans](screenshots/p2-l2-1-list-my-loans.png)

### 2.3 Latihan 2.2 — Eksperimen Prompt

Prinsip ke-7 pada `retrieve_policy_node` dapat ditambah kalimat motivasi singkat untuk pengujian prompt (tidak disimpan permanen). Aturan bisnis berisiko seperti denda > Rp0 **tidak cukup ditulis di prompt** karena prompt bersifat probabilistik dan rawan *prompt injection*, sehingga wajib dikunci di kode.

### 2.4 Latihan 2.3 — Tool `get_room_detail` (+ MCP)

Implementasi (commit `a637892`): `RoomDetailInput` di `schemas.py`, definisi & cabang `_dispatch_tool` *case-insensitive* di `graph.py`, serta MCP tool di `mcp_server/server.py`.

**Uji live (`"Fasilitas apa saja di RM-C?"`):** memanggil `MCP Tool: get_room_detail` (**2.188 ms**, 2.980 token) dan menampilkan Lantai 3, 12 orang, *Smartboard, Video Conference, AC*.

![Latihan 2.3 get_room_detail](screenshots/p2-l2-3-get-room-detail.png)

### 2.5 Jawaban Pertanyaan Diskusi Praktikum 2

1. **Dampak menghapus kata `"jatuh tempo"` dari deskripsi?** Memperbesar risiko LLM tidak memilih `list_my_loans` saat pengguna bertanya tentang tenggat kembali buku; deskripsi tool berperan langsung sebagai instruksi pemilihan tool.
2. **Alasan filter `status == "ACTIVE"`?** Menekan biaya token/latensi (karena hasil tool ikut dikirim ulang di iterasi berikutnya) dan menjaga minimalisasi data pribadi ke penyedia model.
3. **Risiko `nim` dari argumen LLM?** Berpotensi *IDOR* (pengguna meminta data milik NIM lain). Perbaikan yang disarankan adalah mengambil identitas langsung dari sesi (`state["nim"]`).

---

## Bagian 3 — Praktikum 3: Guardrail, HITL & Keandalan

### 3.1 Latihan 3.1 — Alur HITL (Setujui / Tolak)

Diverifikasi di `tests/test_praktikum.py::test_latihan_3_1_hitl_approve_room_and_reject_borrow` dan sesi uji live:
- Booking `RM-C` 3 jam (Raka) → **Setujui** → `APPROVED`, booking tercatat + PDF terbit.
- Pinjam `BK-001` (Nadia, denda Rp12.000) → **Tolak** → `REJECTED`, stok tetap.
- Resolusi ulang `approval_id` yang sama melempar `BusinessRuleError`.
- Parameter `bypass_approval` tidak pernah diekspos ke skema tool LLM agar agen tidak bisa melewati otorisasi manusia.

### 3.2 Latihan 3.2 — Satu Sumber Kebenaran (`max_room_duration_hours`)

Perbaikan di `app/services/library_service.py` (commit `6245044`): mengganti angka *hardcode* `2` dengan `get_settings().max_room_duration_hours`. Teruji otomatis untuk nilai `2.0` (ditolak) dan `3.0` (lolos + PDF); konfigurasi dan `aturan_ruang.md` kembali ke **2 jam**.

### 3.3 Latihan 3.3 — Guardrail `max_booking_days_ahead = 7`

Implementasi (commit `f51d2bc`): `app/config.py`, `app/agent/guardrails.py`, `app/agent/graph.py`, dan `tests/test_latihan.py` (+ test batas di `tests/test_praktikum.py`).

**Uji live (+10 hari ke depan — `2027-01-03`):** memicu **`WAITING_APPROVAL` (`AP-1A5BEB`)** dalam **22,7 dtk** (7.793 token, 3 tool).

![Latihan 3.3 booking lebih dari 7 hari](screenshots/p3-l3-3-lebih-7-hari.png)

### 3.4 Latihan 3.4 — Fault Injection, Retry, Idempotensi & Temuan

- **Simulasi 503 (`catalog_api`) — uji live:** langkah **`Retry search_books (percobaan 1)`** tampil berwarna kuning, **Retry = 1** (2.368 ms, 3.120 token), dan agen menjelaskan gangguan `503 Service Unavailable` dengan jujur tanpa crash.
- **Simulasi 504 (`booking_api`) & pemulihan sementara:** teruji di `tests/test_praktikum.py`.
- **Temuan arsitektur nyata:** pada `_dispatch_tool("book_meeting_room")` (`app/agent/graph.py`), `check_room_availability` dipanggil sebelum `library_service.book_room`, sehingga pengiriman ulang booking identik melalui *tool dispatch* mengembalikan `CONFLICT` sebelum menyentuh cek `idempotency_key` (pemanggilan langsung `library_service.book_room` tetap `idempotent_replay: True`).

![Latihan 3.4 fault 503](screenshots/p3-l3-4-fault-503.png)

---

## Ringkasan Uji Otomatis (`pytest`)

| File Test | Jumlah | Cakupan |
| :--- | :---: | :--- |
| `tests/test_guardrails.py` | 4 | Guardrail denda & durasi ruang |
| `tests/test_latihan.py` | 2 | Guardrail `max_booking_days_ahead` |
| `tests/test_library_service.py` | 6 | Stok, idempotensi, konflik, fault injection, memori |
| `tests/test_praktikum.py` | 15 | BM25, multi-giliran, `max_agent_steps`, FastAPI, P2 (2.0–2.3), MCP, P3 (3.1–3.4) |
| **Total** | **27** | **27 passed, 0 failed (`11.85s`)** |
