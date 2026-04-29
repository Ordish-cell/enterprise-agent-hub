from sqlalchemy.orm import Session
from app.core.json_utils import dumps, loads
from app.db.models import AuditLog, Document, DocumentChunk, TaskRun


def create_audit_log(
    db: Session,
    *,
    actor: str,
    action: str,
    entity_type: str,
    entity_id: str | int,
    detail: dict | list | str | None = None,
) -> AuditLog:
    log = AuditLog(
        actor=actor,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id),
        detail_json=dumps(detail or {}),
    )
    db.add(log)
    db.commit()
    db.refresh(log)
    return log


def task_to_dict(task: TaskRun) -> dict:
    return {
        "id": task.id,
        "prompt": task.prompt,
        "task_type": task.task_type,
        "status": task.status,
        "intent": loads(task.intent_json, {}),
        "plan": loads(task.plan_json, []),
        "retrieval": loads(task.retrieval_json, []),
        "tool_results": loads(task.tool_results_json, {}),
        "output": loads(task.output_json, {}),
        "review": loads(task.review_json, {}),
        "created_by": task.created_by,
        "department": task.department,
        "created_at": task.created_at.isoformat() if task.created_at else None,
        "updated_at": task.updated_at.isoformat() if task.updated_at else None,
    }


def document_to_dict(document: Document, include_content: bool = False) -> dict:
    data = {
        "id": document.id,
        "title": document.title,
        "source_type": document.source_type,
        "department": document.department,
        "metadata": loads(document.metadata_json, {}),
        "created_at": document.created_at.isoformat() if document.created_at else None,
        "chunk_count": len(document.chunks or []),
    }
    if include_content:
        data["content"] = document.content
    return data


def chunk_to_dict(chunk: DocumentChunk) -> dict:
    return {
        "id": chunk.id,
        "document_id": chunk.document_id,
        "chunk_index": chunk.chunk_index,
        "content": chunk.content,
        "token_count": chunk.token_count,
        "keywords": loads(chunk.keywords_json, []),
    }
