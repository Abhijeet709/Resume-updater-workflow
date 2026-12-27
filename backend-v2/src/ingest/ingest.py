from __future__ import annotations

from pathlib import Path


SUPPORTED_RESUME = {".pdf", ".docx", ".txt", ".md"}


def load_resume_text(path: str | Path) -> str:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Resume not found: {path}")

    suffix = path.suffix.lower()
    if suffix not in SUPPORTED_RESUME:
        raise ValueError(f"Unsupported resume type {suffix}. Use PDF, DOCX, TXT, or MD.")

    if suffix in {".txt", ".md"}:
        text = path.read_text(encoding="utf-8")
    elif suffix == ".docx":
        text = _read_docx(path)
    else:
        text = _read_pdf(path)

    text = text.strip()
    if not text:
        raise ValueError("Resume file contained no extractable text.")
    return text


def load_job_text(job: str | Path) -> str:
    """First version: pasted text, or a local .txt/.md file. No URLs."""
    if isinstance(job, Path) or (isinstance(job, str) and Path(job).exists()):
        path = Path(job)
        if path.suffix.lower() not in {".txt", ".md"}:
            raise ValueError("Job description file must be .txt or .md")
        text = path.read_text(encoding="utf-8").strip()
    else:
        text = str(job).strip()

    if text.lower().startswith(("http://", "https://")):
        raise ValueError("Job posting URLs are not supported in this version. Paste the description.")
    if not text:
        raise ValueError("Job description is empty.")
    return text


def _read_docx(path: Path) -> str:
    from docx import Document

    doc = Document(path)
    return "\n".join(p.text.strip() for p in doc.paragraphs if p.text.strip())


def _read_pdf(path: Path) -> str:
    from pypdf import PdfReader

    reader = PdfReader(str(path))
    pages = [(page.extract_text() or "").strip() for page in reader.pages]
    return "\n\n".join(p for p in pages if p)