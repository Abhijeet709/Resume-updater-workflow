"""Versioned fit-score weights (scorer v1)."""

SCORER_VERSION = "v1"

WEIGHTS = {
    "critical_must_have": 0.45,
    "nice_to_have": 0.15,
    "seniority_fit": 0.15,
    "domain_alignment": 0.15,
    "keyword_overlap": 0.10,
}

# Penalty subtracted from final 0-100 score
MISSING_CRITICAL_PENALTY_EACH = 5.0
THIN_EVIDENCE_PENALTY = 3.0
MAX_PENALTY = 25.0
