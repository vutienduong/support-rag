const state = {
  question: "",
  answer: "",
  citations: [],
};

const ingestSampleBtn = document.getElementById("ingestSampleBtn");
const syncRunBtn = document.getElementById("syncRunBtn");
const ingestStatus = document.getElementById("ingestStatus");
const syncStatus = document.getElementById("syncStatus");
const queryForm = document.getElementById("queryForm");
const evaluateBtn = document.getElementById("evaluateBtn");
const answerBox = document.getElementById("answer");
const citationsBox = document.getElementById("citations");
const metrics = document.getElementById("metrics");
const groundednessEl = document.getElementById("groundedness");
const retrievalAccuracyEl = document.getElementById("retrievalAccuracy");
const hallucinationRateEl = document.getElementById("hallucinationRate");
const feedbackForm = document.getElementById("feedbackForm");
const submitFeedbackBtn = document.getElementById("submitFeedbackBtn");
const feedbackStatus = document.getElementById("feedbackStatus");
const toast = document.getElementById("toast");
const apiTokenInput = document.getElementById("apiToken");
const saveTokenBtn = document.getElementById("saveTokenBtn");
const whoamiBtn = document.getElementById("whoamiBtn");
const authStatus = document.getElementById("authStatus");

const TOKEN_STORAGE_KEY = "support-copilot-api-token";

function showToast(message, timeout = 2600) {
  toast.textContent = message;
  toast.classList.remove("hidden");
  setTimeout(() => {
    toast.classList.add("hidden");
  }, timeout);
}

function authHeaders() {
  const token = String(apiTokenInput.value || "").trim();
  if (!token) {
    return {};
  }
  return {
    Authorization: `Bearer ${token}`,
  };
}

async function callApi(path, { method = "POST", payload = null } = {}) {
  const headers = {
    ...authHeaders(),
  };
  if (payload !== null) {
    headers["Content-Type"] = "application/json";
  }

  const response = await fetch(path, {
    method,
    headers,
    body: payload === null ? undefined : JSON.stringify(payload),
  });

  const body = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = body?.detail || `Request failed: ${response.status}`;
    throw new Error(detail);
  }
  return body;
}

function renderCitations(citations) {
  if (!citations || citations.length === 0) {
    citationsBox.innerHTML = '<p class="muted">No citations returned.</p>';
    return;
  }

  citationsBox.innerHTML = citations
    .map((item, idx) => {
      const score = Number.isFinite(item.score) ? item.score.toFixed(4) : "-";
      return `
        <article class="citation">
          <div class="citation-head">
            <strong>[${idx + 1}] ${item.title}</strong>
            <small>score: ${score}</small>
          </div>
          <div class="meta">${item.source_type} | doc_id=${item.doc_id} | chunk_id=${item.chunk_id}</div>
          <p>${item.excerpt || "No excerpt"}</p>
        </article>
      `;
    })
    .join("");
}

function updateFeedbackAvailability() {
  const ready = Boolean(state.question && state.answer);
  submitFeedbackBtn.disabled = !ready;
  feedbackStatus.textContent = ready
    ? "Feedback is linked to the latest question/answer."
    : "Ask a question first to enable feedback.";
}

ingestSampleBtn.addEventListener("click", async () => {
  ingestSampleBtn.disabled = true;
  ingestStatus.textContent = "Ingesting sample dataset...";

  try {
    const result = await callApi("/ingest/sample", { payload: {} });
    ingestStatus.textContent = `Loaded ${result.ingested_documents} documents (${result.ingested_chunks} chunks).`;
    showToast("Sample dataset ingested.");
  } catch (error) {
    ingestStatus.textContent = `Ingestion failed: ${error.message}`;
    showToast(`Ingestion failed: ${error.message}`, 3800);
  } finally {
    ingestSampleBtn.disabled = false;
  }
});

syncRunBtn.addEventListener("click", async () => {
  syncRunBtn.disabled = true;
  syncStatus.textContent = "Running sync...";
  try {
    const result = await callApi("/sync/run", { payload: {} });
    syncStatus.textContent = `Sync done: ${result.documents_ingested}/${result.documents_seen} docs updated, ${result.chunks_ingested} chunks.`;
    showToast("Sync completed.");
  } catch (error) {
    syncStatus.textContent = `Sync failed: ${error.message}`;
    showToast(`Sync failed: ${error.message}`, 3800);
  } finally {
    syncRunBtn.disabled = false;
  }
});

queryForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const formData = new FormData(queryForm);

  const question = String(formData.get("question") || "").trim();
  const topK = Number(formData.get("topK") || 5);
  const selectedDocTypes = formData.getAll("docType");

  if (!question) {
    showToast("Please enter a question.");
    return;
  }

  answerBox.textContent = "Generating answer...";
  evaluateBtn.disabled = true;
  metrics.classList.add("hidden");

  try {
    const payload = {
      question,
      top_k: topK,
      doc_types: selectedDocTypes.length ? selectedDocTypes : null,
    };
    const result = await callApi("/query", { payload });

    state.question = question;
    state.answer = result.answer || "No answer generated.";
    state.citations = result.citations || [];

    answerBox.textContent = state.answer;
    renderCitations(state.citations);
    evaluateBtn.disabled = false;
    updateFeedbackAvailability();
    showToast("Answer generated.");
  } catch (error) {
    answerBox.textContent = `Query failed: ${error.message}`;
    renderCitations([]);
    showToast(`Query failed: ${error.message}`, 3800);
  }
});

evaluateBtn.addEventListener("click", async () => {
  if (!state.question || !state.answer) {
    showToast("Ask a question first.");
    return;
  }

  evaluateBtn.disabled = true;

  try {
    const result = await callApi("/evaluate", {
      payload: {
        question: state.question,
        answer: state.answer,
        top_k: Number(document.getElementById("topK").value || 5),
      },
    });

    groundednessEl.textContent = result.groundedness;
    retrievalAccuracyEl.textContent =
      result.retrieval_accuracy === null || result.retrieval_accuracy === undefined ? "N/A" : result.retrieval_accuracy;
    hallucinationRateEl.textContent = result.hallucination_rate;
    metrics.classList.remove("hidden");
    showToast("Evaluation completed.");
  } catch (error) {
    showToast(`Evaluation failed: ${error.message}`, 3800);
  } finally {
    evaluateBtn.disabled = false;
  }
});

feedbackForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!state.question || !state.answer) {
    showToast("Ask a question first before submitting feedback.");
    return;
  }

  const formData = new FormData(feedbackForm);
  const rating = Number(formData.get("rating") || 5);
  const comment = String(formData.get("comment") || "").trim();
  const correctedAnswer = String(formData.get("correctedAnswer") || "").trim();

  submitFeedbackBtn.disabled = true;

  try {
    const result = await callApi("/feedback", {
      payload: {
        question: state.question,
        answer: state.answer,
        rating,
        comment: comment || null,
        corrected_answer: correctedAnswer || null,
      },
    });

    const autoIngested = result.ingested_as_knowledge ? " and ingested as new knowledge" : "";
    showToast(`Feedback saved${autoIngested}.`);
    feedbackForm.reset();
  } catch (error) {
    showToast(`Feedback failed: ${error.message}`, 3800);
  } finally {
    submitFeedbackBtn.disabled = false;
  }
});

updateFeedbackAvailability();

saveTokenBtn.addEventListener("click", () => {
  const token = String(apiTokenInput.value || "").trim();
  if (token) {
    localStorage.setItem(TOKEN_STORAGE_KEY, token);
    authStatus.textContent = "Token saved locally in browser.";
    showToast("Token saved.");
    return;
  }
  localStorage.removeItem(TOKEN_STORAGE_KEY);
  authStatus.textContent = "Token removed.";
  showToast("Token removed.");
});

whoamiBtn.addEventListener("click", async () => {
  try {
    const profile = await callApi("/auth/me", { method: "GET" });
    authStatus.textContent = `Logged as ${profile.username} (${profile.role}), auth_enabled=${profile.auth_enabled}.`;
    showToast("Auth check completed.");
  } catch (error) {
    authStatus.textContent = `Auth check failed: ${error.message}`;
    showToast(`Auth check failed: ${error.message}`, 3800);
  }
});

const savedToken = localStorage.getItem(TOKEN_STORAGE_KEY);
if (savedToken) {
  apiTokenInput.value = savedToken;
  authStatus.textContent = "Loaded saved token from browser.";
}
