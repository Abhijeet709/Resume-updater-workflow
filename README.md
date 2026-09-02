# Resume Updater

Honestly tailor a resume to a job description: research the company/role, reframe existing experience without inventing skills, and produce a transparent fit score plus skill-gap recommendations.

## Requirements

- Python 3.11+
- **LLM:** `OPENAI_API_KEY`, **or** a local [Ollama](https://ollama.com) server (`ollama serve` + a pulled model)
- **Research (optional):** `TAVILY_API_KEY` — without it, company intel is inferred from the job text only (or use `--skip-research`)

## Setup

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate

pip install -e ".[dev]"
cp .env.example .env
# Edit .env with your API keys — or leave OPENAI_API_KEY empty to use Ollama
```

### Ollama fallback

If `OPENAI_API_KEY` is not set, the pipeline uses Ollama’s OpenAI-compatible API:

```bash
ollama serve
ollama pull llama3.2
# optional overrides in .env: OLLAMA_BASE_URL, OLLAMA_MODEL
```

## Usage

```bash
resume-updater run \
  --job examples/sample_job.md \
  --resume examples/sample_resume.md \
  --out output/
```

Job input can be a file path or a URL. Resume input supports `.txt`, `.md`, and `.docx`.

### Flags

| Flag | Description |
|------|-------------|
| `--job` | Path to JD file or job posting URL |
| `--resume` | Path to resume (`.txt` / `.md` / `.docx`) |
| `--out` | Output directory (default: `output/`) |
| `--model` | Override model name (OpenAI or Ollama) |
| `--skip-research` | Skip web research (offline/dev) |
| `--format` | Output format: `md` or `docx` (default: `md`) |

## Outputs

Each run writes `output/<run_id>/`:

- `tailored_resume.md` (and `.docx` if requested)
- `selection_report.json` / `selection_report.md`
- Intermediate artifacts: `job.json`, `company.json`, `resume_canonical.json`, `gaps.json`, `rewrite_plan.json`

## Pipeline

1. Normalize job → `JobSpec`
2. Research company/role → `CompanyIntel` (cited sources)
3. Parse resume → `ResumeCanonical`
4. Gap analysis → `GapReport` + `RewritePlan`
5. Constrained rewrite → `TailoredResume`
6. Verify no invented skills
7. Deterministic fit score (`scorer_version: v1`)

## Tests

```bash
pytest
```

## Smoke run

With keys in `.env`:

```bash
resume-updater run --job examples/sample_job.md --resume examples/sample_resume.md --out output/
```

Without research:

```bash
resume-updater run --job examples/sample_job.md --resume examples/sample_resume.md --skip-research
```

With local Ollama (no OpenAI/Tavily keys):

```bash
# ensure `ollama serve` is running and OLLAMA_MODEL is pulled
resume-updater run --job examples/sample_job.md --resume examples/sample_resume.md --skip-research
```
