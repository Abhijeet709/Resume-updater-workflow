from __future__ import annotations

import json
from pathlib import Path

from embeddings.embeddings import get_embeddings
from ingest.ingest import load_job_text, load_resume_text
from llms.llm import get_llm
from models.models import Assessment, DomainContext, JobProfile, ResumeProfile
from search_reranker.reranker import get_reranker
from vector_engine.vector_engine import get_vector_store

PARSE_RESUME_PROMPT = """
Extract a resume profile from the text.
Return JSON only with keys: raw_text, skills, experience_summary.
skills must be skills that actually appear. Do not invent employers or skills.
"""
PARSE_JOB_PROMPT = """
Extract a job profile from the description.
Return JSON only with keys: raw_text, title, must_haves, nice_to_haves, responsibilities.
Do not invent requirements that are not in the text.
"""
SCORE_PROMPT = """
Score this resume against the job description.
The job description is the primary reference.
Domain context is background only. Do not add requirements the job did not state.
Never recommend inventing skills, employers, metrics, or experience.
Return JSON only matching:
{
  "score": 0-100,
  "strengths": [str],
  "gaps": [str],
  "summary": str,
  "recommendations": [
    {
      "id": "r1",
      "problem": str,
      "suggestion": str,
      "reason": str,
      "evidence_resume": str,
      "evidence_job": str,
      "priority": "high"|"medium"|"low"
    }
  ]
}
"""
def _llm_json(system: str, user: str) -> dict:
    llm = get_llm()
    message = llm.invoke(
        [
            ("system", system + "\nRespond with a single JSON object only."),
            ("user", user),
        ]
    )
    text = message.content if hasattr(message, "content") else str(message)
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        text = text.replace("json", "", 1).strip()
    return json.loads(text)
def _retrieve_domain_context(job: JobProfile) -> DomainContext:
    query = " ".join(
        part for part in [job.title, *job.must_haves[:8], *job.responsibilities[:4]] if part
    ) or job.raw_text[:500]
    try:
        vector = get_embeddings().embed_query(query)
        hits = get_vector_store().search(vector, limit=20)
        ranked = get_reranker().rerank(query, hits, top_k=5)
        chunks = [h.text for h in ranked]
    except Exception:
        # First version should still score if Qdrant is down or empty.
        chunks = []
    return DomainContext(
        industry="",
        role=job.title,
        seniority="",
        chunks=chunks,
    )
def score_resume(
    resume_path: str | Path,
    job_description: str,
    *,
    use_domain_context: bool = True,
) -> Assessment:
    resume_text = load_resume_text(resume_path)
    job_text = load_job_text(job_description)
    resume = ResumeProfile.model_validate(
        _llm_json(PARSE_RESUME_PROMPT, resume_text[:20000])
    )
    resume.raw_text = resume_text
    job = JobProfile.model_validate(_llm_json(PARSE_JOB_PROMPT, job_text[:20000]))
    job.raw_text = job_text
    domain = _retrieve_domain_context(job) if use_domain_context else DomainContext(role=job.title)
    payload = {
        "resume": resume.model_dump(),
        "job": job.model_dump(),
        "domain_context": domain.model_dump(),
    }
    data = _llm_json(SCORE_PROMPT, json.dumps(payload, indent=2))
    return Assessment.model_validate(data)