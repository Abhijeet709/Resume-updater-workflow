BACKEND-V2 — LEARN BY BUILDING
==============================

This folder is a new codebase. We do not copy backend/ into here.
We rebuild the product from the product goals, and we learn each
technology as we need it.

How we will work together
-------------------------
1. You read a lesson in docs/lessons/.
2. You read the matching concept note in docs/concepts/ when a word
   feels fuzzy (Pydantic, graph, interrupt, checkpointer, ...).
3. You do a short exercise in docs/exercises/.
4. You tell me what you understood and what is still unclear.
5. Only then we add the next piece of code.

Do not skip ahead to LangGraph. The graph is useless without solid
state models and honesty rules.

What this product is (one sentence)
-----------------------------------
Upload a resume + a job, enrich with domain context, run several
specialist evaluators in parallel, show recommendations, wait for
human approval, then rewrite only what was approved — without inventing
experience.

What we will use (and when you will meet each piece)
----------------------------------------------------
Phase 0  Python package layout, typing, mental model of the workflow
Phase 1  Pydantic v2 — the "forms" every agent must fill
Phase 2  Document I/O — PDF/DOCX extract and later render
Phase 3  LLM adapter — OpenAI-compatible client, structured JSON
Phase 4  Domain enrichment — identify industry/role, retrieve context
Phase 5  LangGraph — state, nodes, parallel fan-out/fan-in
Phase 6  Human-in-the-loop — interrupt, checkpoint, resume
Phase 7  Aggregator + scoring — deterministic join of agent results
Phase 8  Optimization + verify — apply approvals, honesty check
Phase 9  FastAPI — HTTP API around the graph
Phase 10 Postgres + object storage — persist runs and files
Phase 11 Frontend contract — what the UI sends and receives

Old backend (backend/)
----------------------
Keep it for reference. Treat it as a prototype of a linear pipeline.
backend-v2 is the evaluation + approval product. Different shape.

Start here
----------
1. Open docs/curriculum.txt
2. Open docs/lessons/00-mental-model.txt
3. Open docs/concepts/01-workflow-vs-agent.txt
4. Do docs/exercises/00-draw-the-flow.txt
5. Reply in chat with your answers to the exercise

Install (after Phase 1 starts putting code in src/)
---------------------------------------------------
    cd backend-v2
    python -m venv .venv
    .venv\Scripts\activate
    pip install -e ".[dev]"
    pytest
