from app.core.config import get_settings
from app.rag.tokenizer import tokenize


def chunk_text(text: str, max_chars: int | None = None, overlap_chars: int | None = None) -> list[str]:
    settings = get_settings()
    max_chars = max_chars or settings.max_chunk_chars
    overlap_chars = overlap_chars or settings.chunk_overlap_chars

    normalized = "\n".join(line.strip() for line in (text or "").splitlines() if line.strip())
    if not normalized:
        return []

    chunks: list[str] = []
    start = 0
    length = len(normalized)
    while start < length:
        end = min(start + max_chars, length)
        if end < length:
            # Prefer breaking at paragraph / sentence boundaries.
            boundary_candidates = [
                normalized.rfind("\n", start, end),
                normalized.rfind("。", start, end),
                normalized.rfind(".", start, end),
                normalized.rfind("；", start, end),
                normalized.rfind(";", start, end),
            ]
            boundary = max(boundary_candidates)
            if boundary > start + max_chars // 2:
                end = boundary + 1
        chunk = normalized[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= length:
            break
        start = max(0, end - overlap_chars)
    return chunks


def count_tokens_rough(text: str) -> int:
    return len(tokenize(text))
