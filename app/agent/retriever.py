import re
from rank_bm25 import BM25Okapi
from app.config import get_settings


class PolicyRetriever:
    """RAG ringan berbasis BM25 untuk mencari aturan Perpustakaan Universitas Harkat Negeri."""

    def __init__(self) -> None:
        self.chunks: list[dict[str, str]] = []
        self.bm25: BM25Okapi | None = None
        self._load()

    def _tokenize(self, text: str) -> list[str]:
        return re.findall(r"[a-zA-Z0-9]+", text.lower())

    def _load(self) -> None:
        policy_dir = get_settings().policy_dir
        if not policy_dir.exists():
            return
        for md_file in sorted(policy_dir.glob("*.md")):
            content = md_file.read_text(encoding="utf-8")
            sections = re.split(r"\n(?=## )", content)
            for sec in sections:
                clean = sec.strip()
                if clean:
                    self.chunks.append({"source": md_file.name, "text": clean})
        if self.chunks:
            tokenized = [self._tokenize(c["text"]) for c in self.chunks]
            self.bm25 = BM25Okapi(tokenized)

    def search(self, query: str, top_k: int = 3) -> list[dict[str, str]]:
        if not self.bm25 or not self.chunks:
            return []
        tokens = self._tokenize(query)
        scores = self.bm25.get_scores(tokens)
        ranked = sorted(enumerate(scores), key=lambda x: x[1], reverse=True)[:top_k]
        return [self.chunks[idx] for idx, _ in ranked]
