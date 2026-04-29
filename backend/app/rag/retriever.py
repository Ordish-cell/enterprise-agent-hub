import math
from collections import Counter, defaultdict
from sqlalchemy.orm import Session, joinedload
from app.core.json_utils import loads
from app.core.permissions import RequestUser, can_access_department
from app.db.models import DocumentChunk
from app.rag.tokenizer import tokenize


def _snippet(text: str, max_chars: int = 260) -> str:
    cleaned = " ".join((text or "").split())
    if len(cleaned) <= max_chars:
        return cleaned
    return cleaned[: max_chars - 3] + "..."


def search_knowledge(
    db: Session,
    *,
    query: str,
    user: RequestUser,
    top_k: int = 6,
    department_filter: str | None = None,
) -> list[dict]:
    query_tokens = tokenize(query)
    if not query_tokens:
        return []

    chunks = (
        db.query(DocumentChunk)
        .options(joinedload(DocumentChunk.document))
        .all()
    )
    accessible_chunks = []
    for chunk in chunks:
        doc = chunk.document
        if department_filter and doc.department not in {department_filter, "public", "all"}:
            continue
        if can_access_department(user, doc.department):
            accessible_chunks.append(chunk)

    if not accessible_chunks:
        return []

    query_counter = Counter(query_tokens)
    doc_freq: dict[str, int] = defaultdict(int)
    chunk_counters: dict[int, Counter] = {}
    for chunk in accessible_chunks:
        counter = Counter(tokenize(chunk.content))
        chunk_counters[chunk.id] = counter
        for term in counter:
            doc_freq[term] += 1

    n = len(accessible_chunks)
    results: list[tuple[float, DocumentChunk]] = []
    avg_len = sum(sum(counter.values()) for counter in chunk_counters.values()) / max(n, 1)
    k1 = 1.4
    b = 0.75

    for chunk in accessible_chunks:
        counter = chunk_counters[chunk.id]
        chunk_len = sum(counter.values()) or 1
        score = 0.0
        for term, query_weight in query_counter.items():
            tf = counter.get(term, 0)
            if tf <= 0:
                continue
            idf = math.log(1 + (n - doc_freq[term] + 0.5) / (doc_freq[term] + 0.5))
            bm25 = idf * (tf * (k1 + 1)) / (tf + k1 * (1 - b + b * chunk_len / max(avg_len, 1)))
            score += bm25 * query_weight
        if score > 0:
            results.append((score, chunk))

    results.sort(key=lambda item: item[0], reverse=True)
    output: list[dict] = []
    for score, chunk in results[:top_k]:
        doc = chunk.document
        output.append(
            {
                "citation_id": f"D{doc.id}-C{chunk.chunk_index}",
                "score": round(score, 4),
                "document_id": doc.id,
                "document_title": doc.title,
                "chunk_index": chunk.chunk_index,
                "department": doc.department,
                "source_type": doc.source_type,
                "metadata": loads(doc.metadata_json, {}),
                "snippet": _snippet(chunk.content),
                "content": chunk.content,
            }
        )
    return output
