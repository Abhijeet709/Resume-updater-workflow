"""Resume / job I/O tests."""

from pathlib import Path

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
