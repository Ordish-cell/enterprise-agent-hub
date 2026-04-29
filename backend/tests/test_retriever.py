from app.core.permissions import RequestUser
from app.db.session import SessionLocal, init_db
from app.rag.indexer import add_document
from app.rag.retriever import search_knowledge


def test_retriever_finds_accessible_doc(tmp_path):
    init_db()
    db = SessionLocal()
    try:
        add_document(
            db,
            title="pytest 临时文档",
            content="A 客户 续约 风险 报表导出 工单",
            department="sales",
            source_type="test",
            metadata={"test": True},
        )
        results = search_knowledge(
            db,
            query="A 客户 续约 风险",
            user=RequestUser(user_id="u1", role="manager", department="sales"),
            top_k=3,
        )
        assert results
        assert "A 客户" in results[0]["content"]
    finally:
        db.close()
