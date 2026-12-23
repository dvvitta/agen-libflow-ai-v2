from pydantic import BaseModel, Field


class SearchBooksInput(BaseModel):
    query: str = Field(default="", description="Kata kunci judul, penulis, kategori, atau kode buku")
    category: str = Field(default="", description="Filter kategori opsional")


class BorrowBookInput(BaseModel):
    nim: str = Field(description="NIM mahasiswa")
    book_id: str = Field(description="Kode buku, contoh BK-001")


class RenewLoanInput(BaseModel):
    loan_id: str = Field(description="Kode transaksi pinjam, contoh LN-SEED01")


class CheckRoomInput(BaseModel):
    booking_date: str = Field(description="Tanggal format YYYY-MM-DD")
    start_hour: int = Field(ge=8, le=19, description="Jam mulai (8-19)")
    end_hour: int = Field(ge=9, le=20, description="Jam selesai (9-20)")
    attendees: int = Field(default=1, ge=1, le=50, description="Jumlah peserta")
    room_id: str | None = Field(default=None, description="Kode ruang opsional, contoh RM-A")


class BookRoomInput(BaseModel):
    nim: str = Field(description="NIM mahasiswa penanggung jawab")
    room_id: str = Field(description="Kode ruang, contoh RM-A")
    booking_date: str = Field(description="Tanggal format YYYY-MM-DD")
    start_hour: int = Field(ge=8, le=19)
    end_hour: int = Field(ge=9, le=20)
    attendees: int = Field(ge=1, le=50)
    purpose: str = Field(min_length=3, max_length=200)


class MemberStatusInput(BaseModel):
    nim: str = Field(description="NIM mahasiswa")


class PolicySearchInput(BaseModel):
    query: str = Field(description="Pertanyaan kebijakan buku atau ruang rapat")
    

class MyLoansInput(BaseModel):
    nim: str = Field(description="NIM mahasiswa")
    

class RoomDetailInput(BaseModel):
    room_id: str = Field(..., description="Kode ruang rapat, misalnya RM-C")
