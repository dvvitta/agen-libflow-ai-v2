from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    sumopod_base_url: str = "https://ai.sumopod.com/v1"
    sumopod_api_key: str = ""
    deepseek_model: str = "deepseek-v4.1-flash-1017"

    app_host: str = "127.0.0.1"
    app_port: int = 8000

    campus_name: str = "Universitas Harkat Negeri"
    library_name: str = "Perpustakaan Universitas Harkat Negeri"
    kaprodi_title: str = "Ketua Program Studi"
    kaprodi_name: str = "Dyah Apriliani, S.T., M.Kom."
    kaprodi_nipy: str = "NIPY. 09.015.225"

    max_agent_steps: int = 8
    max_room_duration_hours: float = 2.0
    max_fine_auto_allow: int = 0
    max_booking_days_ahead: int = 7

    database_path: str = "data/libflow.db"
    pdf_output_dir: str = "output"

    langfuse_enabled: bool = False
    langfuse_host: str = "https://cloud.langfuse.com"
    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""

    @property
    def db_full_path(self) -> Path:
        p = Path(self.database_path)
        return p if p.is_absolute() else BASE_DIR / p

    @property
    def pdf_full_dir(self) -> Path:
        p = Path(self.pdf_output_dir)
        return p if p.is_absolute() else BASE_DIR / p

    @property
    def policy_dir(self) -> Path:
        return BASE_DIR / "data" / "policy"

    @property
    def logo_path(self) -> Path:
        return BASE_DIR / "app" / "web" / "assets" / "logo-uhn.png"

    @property
    def signature_path(self) -> Path:
        return BASE_DIR / "app" / "web" / "assets" / "ttd-kaprodi.png"


@lru_cache
def get_settings() -> Settings:
    return Settings()