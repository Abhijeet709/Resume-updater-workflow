# Resume Updater

Honestly tailor a resume to a job description: research the company and role, reframe existing experience without inventing skills, and produce a transparent fit score plus skill-gap recommendations.

```text
backend/        v1 linear pipeline (reference / prototype)
backend-v2/     v2 evaluation + approval platform (learn-by-building)
frontend/       Vite UI
Dockerfile.backend
Dockerfile.frontend
docker-compose.yml
```

For the new platform, start at [backend-v2/README.txt](backend-v2/README.txt).

## Requirements

- Python 3.11+
- Node.js 22+ (for the UI)
- **LLM:** `OPENAI_API_KEY`, or a local [Ollama](https://ollama.com) server
- **Research (optional):** `TAVILY_API_KEY` — without it, company intel is inferred from the job text

## Local setup

**Backend**

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
resume-updater-api
```

API: http://127.0.0.1:8000

**Frontend** (second terminal)

```bash
cd frontend
npm install
npm run dev
```

UI: http://localhost:5173 (proxies `/api` to the backend)

### Ollama fallback

If `OPENAI_API_KEY` is empty, the pipeline uses Ollama:

```bash
ollama serve
ollama pull llama3.2
```

Optional overrides in `backend/.env`: `OLLAMA_BASE_URL`, `OLLAMA_MODEL`.

## Docker

From the repository root, with `backend/.env` in place:

```bash
docker compose up --build
```

| Service | URL |
|---------|-----|
| Frontend | http://localhost:5173 |
| Backend API | http://localhost:8000 |

The frontend container proxies `/api` to the API container. Compose points Ollama at `http://host.docker.internal:11434/v1` unless `OLLAMA_BASE_URL` is set.

## CLI

From `backend/` after install:

```bash
resume-updater run \
  --job examples/sample_job.md \
  --resume examples/sample_resume.md \
  --out output/
```

Resume input: `.txt`, `.md`, `.docx`, `.pdf`.

| Flag | Description |
|------|-------------|
| `--job` | Path to a JD file, a job URL, or pasted text via a file |
| `--resume` | Resume file |
| `--out` | Output directory (default: `output/`) |
| `--model` | Override model name |
| `--skip-research` | Skip web research |
| `--format` | `md` or `docx` |

Each run writes `output/<run_id>/` with `tailored_resume.md`, `selection_report.md` / `.json`, and stage artifacts.

## API

- `GET /api/health`
- `POST /api/run` — multipart: `job`, `resume`, optional `skip_research`, `model`
- `GET /api/runs/{run_id}/tailored_resume.md`
- `GET /api/runs/{run_id}/selection_report.json`

## Tests

```bash
cd backend
pytest
```
