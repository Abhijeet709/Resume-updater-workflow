"""Resume file read/write helpers (.txt, .md, .docx, .pdf)."""

from __future__ import annotations

from pathlib import Path

from docx import Document


SUPPORTED_READ = {".txt", ".md", ".markdown", ".docx", ".pdf"}


def read_resume(path: Path) -> str:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Resume not found: {path}")
    suffix = path.suffix.lower()
    if suffix not in SUPPORTED_READ:
        raise ValueError(f"Unsupported resume type '{suffix}'. Use .txt, .md, .docx, or .pdf")
    if suffix == ".docx":
        return _read_docx(path)
    if suffix == ".pdf":
        return _read_pdf(path)
    return path.read_text(encoding="utf-8")


def write_markdown(path: Path, markdown: str) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(markdown, encoding="utf-8")
    return path


def write_docx(path: Path, markdown: str) -> Path:
    """Write a simple DOCX from markdown-ish text (paragraphs by blank line / headings)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = Document()
    for block in markdown.replace("\r\n", "\n").split("\n"):
        line = block.rstrip()
        if not line:
            continue
        if line.startswith("# "):
            doc.add_heading(line[2:].strip(), level=1)
        elif line.startswith("## "):
            doc.add_heading(line[3:].strip(), level=2)
        elif line.startswith("### "):
            doc.add_heading(line[4:].strip(), level=3)
        elif line.startswith(("- ", "* ")):
            doc.add_paragraph(line[2:].strip(), style="List Bullet")
        else:
            doc.add_paragraph(line)
    doc.save(path)
    return path


def _read_docx(path: Path) -> str:
    doc = Document(path)
    parts: list[str] = []
    for para in doc.paragraphs:
        text = para.text.strip()
        if text:
            parts.append(text)
    return "\n".join(parts)


def _read_pdf(path: Path) -> str:
    from pypdf import PdfReader

    reader = PdfReader(str(path))
    parts: list[str] = []
    for page in reader.pages:
        text = (page.extract_text() or "").strip()
        if text:
            parts.append(text)
    joined = "\n\n".join(parts).strip()
    if not joined:
        raise ValueError(
            "Could not extract text from PDF. It may be scanned/image-only; "
            "upload a text-based PDF, .docx, .md, or .txt instead."
        )
    return joined


def load_job_text(job_input: str) -> tuple[str, str]:
    """
    Load job description text from a file path or URL.
    Returns (raw_text, source) where source is 'file' | 'url' | 'pasted'.
    """
    text = job_input.strip()
    if text.startswith("http://") or text.startswith("https://"):
        return _fetch_url_text(text), "url"

    path = Path(job_input)
    if path.exists() and path.is_file():
        return path.read_text(encoding="utf-8"), "file"

    # Treat as pasted JD text
    return job_input, "pasted"


def _fetch_url_text(url: str) -> str:
    import httpx
    from bs4 import BeautifulSoup

    with httpx.Client(follow_redirects=True, timeout=30.0) as client:
        response = client.get(url, headers={"User-Agent": "resume-updater/0.1"})
        response.raise_for_status()
        content_type = response.headers.get("content-type", "")
        body = response.text
        if "html" in content_type.lower() or body.lstrip().lower().startswith("<!"):
            soup = BeautifulSoup(body, "html.parser")
            for tag in soup(["script", "style", "nav", "footer", "header"]):
                tag.decompose()
            text = soup.get_text(separator="\n")
            lines = [ln.strip() for ln in text.splitlines()]
            return "\n".join(ln for ln in lines if ln)
        return body
