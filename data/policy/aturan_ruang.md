# Kebijakan Booking Ruang Rapat — Perpustakaan Universitas Harkat Negeri

## 1. Durasi dan Kapasitas
- Durasi booking standar otomatis disetujui adalah maksimal **2 jam** per pemesanan.
- Jumlah peserta tidak boleh melebihi **kapasitas maksimum** ruang rapat yang dipilih.
- Booking dengan durasi **lebih dari 2 jam** wajib masuk antrian **persetujuan Pustakawan (Human-in-the-Loop)**.

## 2. Pencegahan Konflik & Idempotency
- Satu ruang rapat tidak dapat dibooking oleh dua kelompok pada tanggal dan rentang jam yang bertumpuk.
- Permintaan berulang dengan data pemesan, ruang, tanggal, dan jam yang sama tidak boleh menciptakan booking ganda (*idempotency*).

## 3. Ruang Penuh / Bentrok Jadwal
- Apabila ruang yang diminta sudah terisi pada jam tersebut, agen wajib memeriksa **ruang alternatif** atau **slot jam lain** di tanggal yang sama sebelum menjawab pengguna.

## 4. Denda Anggota & Bukti Booking
- Anggota dengan tunggakan denda **> Rp0** yang mengajukan booking ruang rapat wajib diarahkan ke **persetujuan Pustakawan**.
- Setiap booking yang berhasil wajib menghasilkan **PDF Surat Bukti Booking Ruang Rapat** resmi Universitas Harkat Negeri.
