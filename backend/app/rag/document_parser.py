from pathlib import Path
from typing import BinaryIO


def parse_text_file(filename: str, raw: bytes) -> str:
    suffix = Path(filename).suffix.lower()
    if suffix in {".txt", ".md", ".csv", ".json", ".log"}:
        return raw.decode("utf-8", errors="ignore")
    if suffix == ".pdf":
        try:
            from pypdf import PdfReader
            import io

            reader = PdfReader(io.BytesIO(raw))
            pages = []
            for page in reader.pages:
                pages.append(page.extract_text() or "")
            return "\n".join(pages).strip()
        except Exception as exc:  # pragma: no cover - depends on optional parsing edge cases
            raise ValueError(f"PDF 解析失败: {exc}") from exc
    if suffix == ".docx":
        try:
            from docx import Document
            import io

            doc = Document(io.BytesIO(raw))
            return "\n".join(p.text for p in doc.paragraphs if p.text.strip())
        except Exception as exc:  # pragma: no cover
            raise ValueError(f"DOCX 解析失败: {exc}") from exc
    return raw.decode("utf-8", errors="ignore")
