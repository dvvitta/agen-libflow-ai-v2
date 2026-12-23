import httpx
from openai import OpenAI
from app.config import get_settings


def get_llm_client() -> OpenAI:
    """Membuat client OpenAI-compatible untuk DeepSeek via SumoPod."""
    settings = get_settings()
    if not settings.sumopod_api_key:
        raise RuntimeError("SUMOPOD_API_KEY belum diisi di file .env")
    http_client = httpx.Client(
        timeout=45.0,
        limits=httpx.Limits(max_keepalive_connections=0, max_connections=10),
    )
    return OpenAI(
        api_key=settings.sumopod_api_key,
        base_url=settings.sumopod_base_url,
        timeout=45.0,
        max_retries=3,
        http_client=http_client,
    )


def get_model_name() -> str:
    return get_settings().deepseek_model
