from datetime import date, datetime, timedelta
from pathlib import Path
import json
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.pdfgen import canvas
from app.config import get_settings


def _draw_header(c: canvas.Canvas, width: float, height: float, doc_title: str, doc_code: str) -> float:
    settings = get_settings()
    maroon = colors.HexColor("#6B1224")

    # Top accent bar
    c.setFillColor(maroon)
    c.rect(0, height - 0.35 * cm, width, 0.35 * cm, fill=1, stroke=0)

    y_top = height - 1.5 * cm
    logo_path = settings.logo_path
    text_x = 2.0 * cm
    if logo_path.exists():
        c.drawImage(
            str(logo_path),
            2.0 * cm,
            y_top - 1.5 * cm,
            width=1.45 * cm,
            height=1.75 * cm,
            preserveAspectRatio=True,
            mask="auto",
        )
        text_x = 3.9 * cm

    c.setFillColor(maroon)
    c.setFont("Helvetica-Bold", 15)
    c.drawString(text_x, y_top - 0.25 * cm, settings.campus_name.upper())

    c.setFillColor(colors.HexColor("#27272A"))
    c.setFont("Helvetica-Bold", 11)
    c.drawString(text_x, y_top - 0.85 * cm, "UNIT PELAKSANA TEKNIS PERPUSTAKAAN")

    c.setFillColor(colors.HexColor("#52525B"))
    c.setFont("Helvetica", 9)
    c.drawString(text_x, y_top - 1.35 * cm, "Dokumen Otomatis LibFlow AI • Sistem Layanan Buku & Ruang Rapat")

    # Divider line
    line_y = y_top - 1.95 * cm
    c.setStrokeColor(maroon)
    c.setLineWidth(1.5)
    c.line(2.0 * cm, line_y, width - 2.0 * cm, line_y)

    # Document Title
    c.setFillColor(colors.HexColor("#18181B"))
    c.setFont("Helvetica-Bold", 13)
    c.drawCentredString(width / 2, line_y - 1.0 * cm, doc_title)

    c.setFillColor(colors.HexColor("#52525B"))
    c.setFont("Helvetica", 9.5)
    c.drawCentredString(width / 2, line_y - 1.55 * cm, f"Nomor Dokumen: {doc_code}")

    return line_y - 2.4 * cm


def _draw_key_value_table(c: canvas.Canvas, y: float, rows: list[tuple[str, str]], width: float) -> float:
    x_left = 2.0 * cm
    label_w = 5.2 * cm
    box_w = width - 4.0 * cm
    row_h = 0.85 * cm

    for i, (label, value) in enumerate(rows):
        row_y = y - (i * row_h)
        bg = colors.HexColor("#F8F5F6") if i % 2 == 0 else colors.white
        c.setFillColor(bg)
        c.rect(x_left, row_y - row_h, box_w, row_h, fill=1, stroke=0)

        c.setStrokeColor(colors.HexColor("#E4E4E7"))
        c.setLineWidth(0.5)
        c.rect(x_left, row_y - row_h, box_w, row_h, fill=0, stroke=1)

        c.setFillColor(colors.HexColor("#52525B"))
        c.setFont("Helvetica-Bold", 9.5)
        c.drawString(x_left + 0.35 * cm, row_y - 0.56 * cm, label)

        c.setFillColor(colors.HexColor("#18181B"))
        c.setFont("Helvetica", 9.5)
        c.drawString(x_left + label_w, row_y - 0.56 * cm, str(value)[:72])

    return y - (len(rows) * row_h)


def _draw_signature_block(c: canvas.Canvas, width: float, y_top: float) -> None:
    settings = get_settings()
    x = width - 8.2 * cm
    sig_path = settings.signature_path

    c.setFillColor(colors.HexColor("#18181B"))
    c.setFont("Helvetica", 9.5)
    c.drawString(x, y_top, "Mengetahui,")
    c.setFont("Helvetica-Bold", 9.5)
    c.drawString(x, y_top - 0.5 * cm, settings.kaprodi_title)

    if sig_path.exists():
        c.drawImage(
            str(sig_path),
            x + 0.2 * cm,
            y_top - 3.65 * cm,
            width=3.2 * cm,
            height=3.0 * cm,
            preserveAspectRatio=True,
            mask="auto",
        )

    name_y = y_top - 4.05 * cm
    c.setFillColor(colors.HexColor("#18181B"))
    c.setFont("Helvetica-Bold", 9.5)
    c.drawString(x, name_y, settings.kaprodi_name)
    name_w = c.stringWidth(settings.kaprodi_name, "Helvetica-Bold", 9.5)
    c.setStrokeColor(colors.HexColor("#18181B"))
    c.setLineWidth(0.7)
    c.line(x, name_y - 0.1 * cm, x + name_w, name_y - 0.1 * cm)

    c.setFont("Helvetica", 9)
    c.setFillColor(colors.HexColor("#3F3F46"))
    c.drawString(x, name_y - 0.55 * cm, settings.kaprodi_nipy)


def _draw_footer(c: canvas.Canvas, width: float, note: str) -> None:
    c.setFillColor(colors.HexColor("#52525B"))
    c.setFont("Helvetica-Oblique", 8.5)
    c.drawString(2.0 * cm, 3.0 * cm, note)

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M WIB")
    c.setFont("Helvetica", 8)
    c.setFillColor(colors.HexColor("#71717A"))
    c.drawString(2.0 * cm, 1.8 * cm, f"Diterbitkan otomatis oleh LibFlow AI pada {now_str}")
    c.drawRightString(width - 2.0 * cm, 1.8 * cm, "Terverifikasi & tersimpan di Audit Log Perpustakaan")


def generate_loan_pdf(loan: dict, member: dict, book: dict) -> str:
    settings = get_settings()
    settings.pdf_full_dir.mkdir(parents=True, exist_ok=True)
    filename = f"bukti_pinjam_{loan['loan_id']}.pdf"
    file_path = settings.pdf_full_dir / filename

    c = canvas.Canvas(str(file_path), pagesize=A4)
    width, height = A4
    y = _draw_header(c, width, height, "BUKTI PEMINJAMAN BUKU", f"UHN/PERPUS/LN/{loan['loan_id']}")

    rows = [
        ("Kode Transaksi", loan["loan_id"]),
        ("NIM / Nama Pemustaka", f"{member['nim']} — {member['name']}"),
        ("Program Studi", member["program"]),
        ("Kode & Judul Buku", f"{book['book_id']} — {book['title']}"),
        ("Penulis", book["author"]),
        ("Lokasi Rak", book["shelf_code"]),
        ("Tanggal Pinjam", loan["loan_date"]),
        ("Batas Pengembalian", loan["due_date"]),
        ("Status Transaksi", loan["status"]),
    ]
    y_after = _draw_key_value_table(c, y, rows, width)

    c.setFillColor(colors.HexColor("#6B1224"))
    c.setFont("Helvetica-Bold", 9.5)
    c.drawString(2.0 * cm, y_after - 1.0 * cm, "Catatan Kebijakan:")
    c.setFillColor(colors.HexColor("#3F3F46"))
    c.setFont("Helvetica", 9)
    c.drawString(2.0 * cm, y_after - 1.5 * cm, "• Keterlambatan pengembalian dikenakan denda Rp2.000/buku/hari.")
    c.drawString(2.0 * cm, y_after - 2.0 * cm, "• Perpanjangan 1x (7 hari) dapat diajukan selama buku tidak direservasi.")

    _draw_signature_block(c, width, y_after - 3.6 * cm)
    _draw_footer(c, width, "Tunjukkan dokumen ini kepada petugas perpustakaan saat pengambilan buku.")
    c.save()
    return filename


def generate_booking_pdf(booking: dict, member: dict, room: dict) -> str:
    settings = get_settings()
    settings.pdf_full_dir.mkdir(parents=True, exist_ok=True)
    filename = f"bukti_booking_{booking['booking_id']}.pdf"
    file_path = settings.pdf_full_dir / filename

    c = canvas.Canvas(str(file_path), pagesize=A4)
    width, height = A4
    y = _draw_header(c, width, height, "SURAT BUKTI BOOKING RUANG RAPAT", f"UHN/PERPUS/RM/{booking['booking_id']}")

    rows = [
        ("Kode Booking", booking["booking_id"]),
        ("NIM / Penanggung Jawab", f"{member['nim']} — {member['name']}"),
        ("Program Studi", member["program"]),
        ("Ruang Rapat", f"{room['room_id']} — {room['name']} ({room['floor']})"),
        ("Tanggal Penggunaan", booking["booking_date"]),
        ("Waktu", f"{booking['start_hour']:02d}:00 – {booking['end_hour']:02d}:00 WIB ({booking['end_hour'] - booking['start_hour']} jam)"),
        ("Jumlah Peserta", f"{booking['attendees']} orang (kapasitas maks. {room['capacity']})"),
        ("Fasilitas", room["facilities"]),
        ("Keperluan", booking["purpose"]),
        ("Status", booking["status"]),
    ]
    y_after = _draw_key_value_table(c, y, rows, width)

    c.setFillColor(colors.HexColor("#6B1224"))
    c.setFont("Helvetica-Bold", 9.5)
    c.drawString(2.0 * cm, y_after - 1.0 * cm, "Tata Tertib Ruang Rapat:")
    c.setFillColor(colors.HexColor("#3F3F46"))
    c.setFont("Helvetica", 9)
    c.drawString(2.0 * cm, y_after - 1.5 * cm, "• Mohon check-in maksimal 15 menit setelah jadwal dimulai.")
    c.drawString(2.0 * cm, y_after - 2.0 * cm, "• Jaga kebersihan, ketenangan, dan kembalikan peralatan ke posisi semula.")

    _draw_signature_block(c, width, y_after - 3.6 * cm)
    _draw_footer(c, width, "Tunjukkan dokumen ini kepada petugas meja informasi saat memasuki ruang rapat.")
    c.save()
    return filename
