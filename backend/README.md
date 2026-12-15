# Resume Updater backend

Python pipeline and FastAPI service. Install and run from this directory.

Technical documentation, written as plain text for someone new to the code, is in [doc/README.txt](doc/README.txt).

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
resume-updater-api
```

CLI:

```bash
resume-updater run --job examples/sample_job.md --resume examples/sample_resume.md --out output/
```

Tests:

```bash
pytest
```
