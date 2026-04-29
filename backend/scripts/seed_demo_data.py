from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.api.documents import seed_demo_documents
from app.db.session import SessionLocal, init_db


def main() -> None:
    init_db()
    db = SessionLocal()
    try:
        docs = seed_demo_documents(db)
        print(f"Seeded {len(docs)} demo documents")
    finally:
        db.close()


if __name__ == "__main__":
    main()
