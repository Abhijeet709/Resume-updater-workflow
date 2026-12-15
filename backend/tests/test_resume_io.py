"""Resume / job I/O tests."""

from pathlib import Path

import pytest
from pypdf import PdfWriter

from resume_updater.adapters.resume_io import load_job_text, read_resume, write_docx, write_markdown


def test_read_markdown_resume(tmp_path: Path) -> None:
    path = tmp_path / "r.md"
    path.write_text("# Name\n\nPython, SQL\n", encoding="utf-8")
    text = read_resume(path)
    assert "Python" in text


def test_write_markdown_and_docx(tmp_path: Path) -> None:
    md = "# Alex\n\n## Skills\n- Python\n\nBuilt APIs.\n"
    md_path = write_markdown(tmp_path / "out.md", md)
    docx_path = write_docx(tmp_path / "out.docx", md)
    assert md_path.exists()
    assert docx_path.exists()
    assert "Alex" in md_path.read_text(encoding="utf-8")


def test_load_job_from_file(tmp_path: Path) -> None:
    path = tmp_path / "job.md"
    path.write_text("Engineer at Acme\nMust have Python\n", encoding="utf-8")
    text, source = load_job_text(str(path))
    assert source == "file"
    assert "Python" in text


def test_read_pdf_resume(tmp_path: Path) -> None:
    path = tmp_path / "resume.pdf"
    path.write_bytes(_MINIMAL_TEXT_PDF)
    text = read_resume(path)
    assert "Python" in text
    assert "Alex" in text


def test_read_empty_pdf_raises(tmp_path: Path) -> None:
    path = tmp_path / "blank.pdf"
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    with path.open("wb") as fh:
        writer.write(fh)
    with pytest.raises(ValueError, match="Could not extract text"):
        read_resume(path)


# Minimal PDF with a Helvetica text stream ("Alex Rivera" / "Skills: Python, SQL, AWS")
_MINIMAL_TEXT_PDF = b"""%PDF-1.4
1 0 obj<< /Type /Catalog /Pages 2 0 R >>endobj
2 0 obj<< /Type /Pages /Kids [3 0 R] /Count 1 >>endobj
3 0 obj<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources<< /Font<< /F1 5 0 R >> >> >>endobj
4 0 obj<< /Length 78 >>stream
BT /F1 12 Tf 50 720 Td (Alex Rivera) Tj 0 -20 Td (Skills: Python, SQL, AWS) Tj ET
endstream
endobj
5 0 obj<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>endobj
xref
0 6
0000000000 65535 f 
0000000009 00000 n 
0000000058 00000 n 
0000000115 00000 n 
0000000266 00000 n 
0000000396 00000 n 
trailer<< /Size 6 /Root 1 0 R >>
startxref
475
%%EOF
"""
