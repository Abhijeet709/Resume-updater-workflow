"""Deterministic fit scorer (v1)."""

from __future__ import annotations

from resume_updater.pipeline import PipelineContext
from resume_updater.schemas.report import FactorScore, SelectionReport, SkillImprovement
from resume_updater.scoring.weights import (
    MAX_PENALTY,
    MISSING_CRITICAL_PENALTY_EACH,
    SCORER_VERSION,
    THIN_EVIDENCE_PENALTY,
    WEIGHTS,
)


def run(ctx: PipelineContext) -> None:
    if ctx.gaps is None:
        raise RuntimeError("gaps required before score_fit")

    gaps = ctx.gaps
    must_total = len(gaps.strong_matches) + len(gaps.soft_matches) + len(gaps.missing_critical)
    # Prefer job must_haves length when available
    if ctx.job and ctx.job.must_haves:
        must_total = max(must_total, len(ctx.job.must_haves))

    critical_covered = len(gaps.strong_matches) + 0.5 * len(gaps.soft_matches)
    critical_raw = _clamp(critical_covered / must_total) if must_total else 0.5

    nice_hits = 0
    if ctx.job and ctx.job.nice_to_haves:
        resume_blob = " ".join(ctx.resume.skills).lower() if ctx.resume else ""
        for n in ctx.job.nice_to_haves:
            if n.lower() in resume_blob or any(
                n.lower() in m.requirement.lower() for m in gaps.strong_matches + gaps.soft_matches
            ):
                nice_hits += 1
        nice_raw = nice_hits / len(ctx.job.nice_to_haves)
    elif gaps.missing_nice:
        # No explicit nice list — invert missing_nice density softly
        nice_raw = _clamp(1.0 / (1.0 + len(gaps.missing_nice)))
    else:
        nice_raw = 0.5

    seniority_raw = _clamp(gaps.seniority_fit)
    domain_raw = _clamp(gaps.domain_alignment)
    keyword_raw = _clamp(gaps.keyword_overlap)

    factors = [
        _factor("critical_must_have", WEIGHTS["critical_must_have"], critical_raw, "Must-have coverage from evidence"),
        _factor("nice_to_have", WEIGHTS["nice_to_have"], nice_raw, "Nice-to-have coverage"),
        _factor("seniority_fit", WEIGHTS["seniority_fit"], seniority_raw, "Seniority / years alignment"),
        _factor("domain_alignment", WEIGHTS["domain_alignment"], domain_raw, "Domain / company theme alignment"),
        _factor("keyword_overlap", WEIGHTS["keyword_overlap"], keyword_raw, "Honest keyword overlap"),
    ]

    base = sum(f.weighted for f in factors) * 100.0

    penalty = 0.0
    risk_flags: list[str] = []
    if gaps.missing_critical:
        penalty += min(MAX_PENALTY, MISSING_CRITICAL_PENALTY_EACH * len(gaps.missing_critical))
        risk_flags.append(f"Missing critical requirements: {', '.join(gaps.missing_critical[:8])}")
    thin = [m for m in gaps.soft_matches if m.strength == "thin"] + [
        m for m in gaps.strong_matches if m.strength == "thin"
    ]
    if thin:
        penalty += THIN_EVIDENCE_PENALTY
        risk_flags.append(f"Thin evidence on {len(thin)} matched requirement(s)")

    confidence = _clamp((base - penalty) / 100.0) * 100.0

    improvements: list[SkillImprovement] = []
    for skill in gaps.missing_critical:
        improvements.append(
            SkillImprovement(
                skill=skill,
                priority="high",
                reason="Listed as critical/must-have with no honest resume evidence",
                impact_on_score="Improving this would raise critical_must_have and reduce missing-critical penalty",
            )
        )
    for skill in gaps.missing_nice:
        improvements.append(
            SkillImprovement(
                skill=skill,
                priority="medium",
                reason="Preferred qualification not evidenced on resume",
                impact_on_score="Would improve nice_to_have and keyword_overlap factors",
            )
        )

    summary = (
        f"Estimated selection confidence is {confidence:.0f}% using scorer {SCORER_VERSION}. "
        "This is a transparent heuristic, not a hiring guarantee. "
        "Improve missing critical skills outside the resume; the rewrite only reframes existing evidence."
    )

    ctx.report = SelectionReport(
        confidence_pct=round(confidence, 1),
        scorer_version=SCORER_VERSION,
        factors=factors,
        skill_improvements=improvements,
        risk_flags=risk_flags,
        summary=summary,
    )


def _factor(name: str, weight: float, raw: float, notes: str) -> FactorScore:
    raw = _clamp(raw)
    return FactorScore(name=name, weight=weight, raw=raw, weighted=round(weight * raw, 4), notes=notes)


def _clamp(x: float) -> float:
    return max(0.0, min(1.0, float(x)))
