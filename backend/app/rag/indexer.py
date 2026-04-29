from sqlalchemy.orm import Session
from app.core.json_utils import dumps
from app.db.models import Document, DocumentChunk
from app.rag.chunker import chunk_text, count_tokens_rough
from app.rag.tokenizer import top_keywords


def add_document(
    db: Session,
    *,
    title: str,
    content: str,
    department: str = "public",
    source_type: str = "upload",
    metadata: dict | None = None,
) -> Document:
    document = Document(
        title=title,
        source_type=source_type,
        content=content,
        metadata_json=dumps(metadata or {}),
        department=department,
    )
    db.add(document)
    db.flush()

    for index, chunk in enumerate(chunk_text(content)):
        db.add(
            DocumentChunk(
                document_id=document.id,
                chunk_index=index,
                content=chunk,
                token_count=count_tokens_rough(chunk),
                keywords_json=dumps(top_keywords(chunk)),
            )
        )
    db.commit()
    db.refresh(document)
    return document
