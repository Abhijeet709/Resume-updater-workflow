const API_BASE = "";

export function mountApp(root) {
  root.innerHTML = `
    <header class="hero">
      <h1 class="brand">Resume Updater</h1>
      <p class="lede">
        Paste a job link, upload your resume, and get an honestly tailored version plus a transparent fit score—without inventing skills you do not have.
      </p>
    </header>

    <section class="panel" aria-label="Run form">
      <form id="run-form" class="form-grid">
        <label>
          Job link or description
          <textarea id="job" name="job" rows="4" placeholder="https://job-boards.example.com/... or paste the full job description" required></textarea>
        </label>

        <div>
          <div class="dropzone" id="dropzone" tabindex="0" role="button" aria-label="Upload resume">
            <strong id="file-label">Upload resume</strong>
            <span>.txt, .md, .docx, or .pdf</span>
            <input id="resume" name="resume" type="file" accept=".txt,.md,.markdown,.docx,.pdf,text/plain,text/markdown,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document" required />
          </div>
        </div>

        <div class="row">
          <label class="check">
            <input id="skip-research" type="checkbox" />
            Skip web research
          </label>
          <div class="actions">
            <button type="submit" class="primary" id="submit-btn">Tailor resume</button>
          </div>
        </div>
      </form>
      <div class="status" id="status" aria-live="polite"></div>
    </section>

    <section class="results" id="results" hidden>
      <div class="score-bar">
        <div class="score-ring" id="score-ring" style="--pct: 0"><strong id="score-value">0%</strong></div>
        <div class="score-copy">
          <h2>Selection confidence</h2>
          <p id="score-summary"></p>
        </div>
      </div>

      <div class="tabs" role="tablist">
        <button type="button" class="tab active" data-tab="resume">Tailored resume</button>
        <button type="button" class="tab" data-tab="gaps">Skill gaps</button>
        <button type="button" class="tab" data-tab="factors">Score factors</button>
        <button type="button" class="tab" data-tab="job">Job snapshot</button>
      </div>

      <div class="pane active" id="pane-resume" data-pane="resume">
        <div class="row" style="margin-bottom: 0.85rem">
          <span class="muted" id="run-id"></span>
          <button type="button" class="ghost" id="copy-resume">Copy markdown</button>
        </div>
        <pre id="tailored-resume" class="markdown-body"></pre>
      </div>

      <div class="pane" id="pane-gaps" data-pane="gaps">
        <ul class="list" id="skill-list"></ul>
        <p class="muted" id="risk-flags" style="margin-top: 1rem"></p>
      </div>

      <div class="pane" id="pane-factors" data-pane="factors">
        <div id="factor-list"></div>
      </div>

      <div class="pane" id="pane-job" data-pane="job">
        <pre id="job-snapshot" class="markdown-body"></pre>
      </div>
    </section>
  `;

  const form = root.querySelector("#run-form");
  const jobInput = root.querySelector("#job");
  const fileInput = root.querySelector("#resume");
  const dropzone = root.querySelector("#dropzone");
  const fileLabel = root.querySelector("#file-label");
  const skipResearch = root.querySelector("#skip-research");
  const submitBtn = root.querySelector("#submit-btn");
  const statusEl = root.querySelector("#status");
  const results = root.querySelector("#results");
  const copyBtn = root.querySelector("#copy-resume");

  let lastResult = null;

  dropzone.addEventListener("click", () => fileInput.click());
  dropzone.addEventListener("keydown", (e) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      fileInput.click();
    }
  });

  ["dragenter", "dragover"].forEach((evt) => {
    dropzone.addEventListener(evt, (e) => {
      e.preventDefault();
      dropzone.classList.add("dragover");
    });
  });
  ["dragleave", "drop"].forEach((evt) => {
    dropzone.addEventListener(evt, (e) => {
      e.preventDefault();
      dropzone.classList.remove("dragover");
    });
  });
  dropzone.addEventListener("drop", (e) => {
    const files = e.dataTransfer?.files;
    if (files?.length) {
      fileInput.files = files;
      fileLabel.textContent = files[0].name;
    }
  });
  fileInput.addEventListener("change", () => {
    fileLabel.textContent = fileInput.files?.[0]?.name || "Upload resume";
  });

  root.querySelectorAll(".tab").forEach((tab) => {
    tab.addEventListener("click", () => {
      root.querySelectorAll(".tab").forEach((t) => t.classList.remove("active"));
      root.querySelectorAll(".pane").forEach((p) => p.classList.remove("active"));
      tab.classList.add("active");
      root.querySelector(`[data-pane="${tab.dataset.tab}"]`)?.classList.add("active");
    });
  });

  copyBtn.addEventListener("click", async () => {
    const text = lastResult?.tailored_resume_md || "";
    if (!text) return;
    await navigator.clipboard.writeText(text);
    statusEl.textContent = "Copied tailored resume markdown.";
    statusEl.classList.remove("error");
  });

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const job = jobInput.value.trim();
    const file = fileInput.files?.[0];
    if (!job || !file) {
      setStatus("Add a job link/description and a resume file.", true);
      return;
    }

    const body = new FormData();
    body.append("job", job);
    body.append("resume", file);
    body.append("skip_research", skipResearch.checked ? "true" : "false");

    submitBtn.disabled = true;
    setStatus("Running pipeline… this can take a minute.");
    results.classList.remove("visible");
    results.hidden = true;

    try {
      const res = await fetch(`${API_BASE}/api/run`, {
        method: "POST",
        body,
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        const detail = data.detail || res.statusText || "Request failed";
        throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
      }
      lastResult = data;
      renderResults(root, data);
      setStatus(`Done. Run ${data.run_id}`);
    } catch (err) {
      setStatus(err.message || String(err), true);
    } finally {
      submitBtn.disabled = false;
    }
  });

  function setStatus(message, isError = false) {
    statusEl.textContent = message;
    statusEl.classList.toggle("error", isError);
  }
}

function renderResults(root, data) {
  const results = root.querySelector("#results");
  results.hidden = false;
  results.classList.add("visible");

  const pct = Number(data.confidence_pct) || 0;
  root.querySelector("#score-ring").style.setProperty("--pct", String(pct));
  root.querySelector("#score-value").textContent = `${Math.round(pct)}%`;
  root.querySelector("#score-summary").textContent = data.summary || "";
  root.querySelector("#run-id").textContent = `Run ID: ${data.run_id}`;
  root.querySelector("#tailored-resume").textContent = data.tailored_resume_md || "";

  const skillList = root.querySelector("#skill-list");
  const improvements = data.skill_improvements || [];
  if (!improvements.length) {
    skillList.innerHTML = `<li class="muted">No skill gaps identified.</li>`;
  } else {
    skillList.innerHTML = improvements
      .map(
        (s) =>
          `<li><strong>${escapeHtml(s.skill)}</strong> [${escapeHtml(s.priority || "medium")}] — ${escapeHtml(s.reason || "")}</li>`
      )
      .join("");
  }

  const risks = data.risk_flags || [];
  root.querySelector("#risk-flags").textContent = risks.length
    ? `Risk flags: ${risks.join(" · ")}`
    : "No risk flags.";

  const factorList = root.querySelector("#factor-list");
  const factors = data.factors || [];
  factorList.innerHTML = factors
    .map((f) => {
      const raw = Number(f.raw) || 0;
      return `<div class="factor">
        <strong>${escapeHtml(f.name)}</strong>
        <span>${Math.round(raw * 100)}%</span>
        <div class="bar" style="--w: ${raw}"><span></span></div>
        <span class="muted">${escapeHtml(f.notes || "")}</span>
      </div>`;
    })
    .join("") || `<p class="muted">No factors.</p>`;

  const job = data.job || {};
  root.querySelector("#job-snapshot").textContent = [
    job.title && `Title: ${job.title}`,
    job.company && `Company: ${job.company}`,
    job.seniority && `Seniority: ${job.seniority}`,
    job.location && `Location: ${job.location}`,
    "",
    job.must_haves?.length ? `Must-haves:\n- ${job.must_haves.join("\n- ")}` : "",
    "",
    job.nice_to_haves?.length ? `Nice-to-haves:\n- ${job.nice_to_haves.join("\n- ")}` : "",
  ]
    .filter(Boolean)
    .join("\n");
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}
