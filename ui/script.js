const STAGES = [
  {
    id: "scraper",
    title: "Google Maps Scrape",
    description: "Collecting fresh businesses from your saved target searches."
  },
  {
    id: "csv_prepare",
    title: "CSV Prep",
    description: "Converting scraper results into the outreach pipeline format."
  },
  {
    id: "csv_reader",
    title: "CSV Reader",
    description: "Loading raw business rows from CSV."
  },
  {
    id: "filter",
    title: "No-Website Filter",
    description: "Keeping businesses that do not already have a website."
  },
  {
    id: "phone_formatter",
    title: "Phone Formatter",
    description: "Converting local numbers into E.164 format."
  },
  {
    id: "validator",
    title: "Validator",
    description: "Dropping rows missing outreach-critical data."
  },
  {
    id: "profile_builder",
    title: "Profile Builder",
    description: "Preparing clean profile dictionaries for the message agents."
  },
  {
    id: "agents",
    title: "Message Agent",
    description: "Generating personalized outreach messages in parallel."
  },
  {
    id: "variation_check",
    title: "Variation Check",
    description: "Rejecting messages that are too similar to earlier ones."
  },
  {
    id: "sheets_writer",
    title: "Sheets Writer",
    description: "Writing the final outreach rows to Google Sheets."
  }
];

const stageEls = new Map();
let stickerMap = {};
let previousStatus = null;
let previousCardStates = new Map();
let pollTimer = null;
let currentTargets = [];

async function loadStickerMap() {
  const response = await fetch(`sticker-map.json?t=${Date.now()}`);
  stickerMap = await response.json();
}

function stickerPath(key) {
  return `stickers/${stickerMap[key] || "PLACEHOLDER.webp"}`;
}

function createBadge(className, text) {
  const badge = document.createElement("span");
  badge.className = `badge ${className}`;
  badge.textContent = text;
  return badge;
}

function createCard(stage, stickerKey, label = stage.title) {
  const card = document.createElement("article");
  card.className = "stage-card inactive";
  card.dataset.stage = stage.id;

  const img = document.createElement("img");
  img.className = "sticker";
  img.alt = "";
  img.src = stickerPath(stickerKey);

  const copy = document.createElement("div");
  copy.className = "stage-copy";

  const title = document.createElement("h2");
  title.textContent = label;

  const description = document.createElement("p");
  description.textContent = stage.description;

  copy.append(title, description);
  card.append(img, copy, createBadge("check", "OK"), createBadge("error", "!"));
  return card;
}

function renderShell() {
  const pipeline = document.querySelector("#pipeline");
  pipeline.innerHTML = "";

  for (const stage of STAGES) {
    const wrap = document.createElement("div");
    wrap.className = "stage-wrap";
    wrap.dataset.stageWrap = stage.id;

    if (stage.id === "agents") {
      const grid = document.createElement("div");
      grid.className = "agents-grid";
      wrap.append(grid);
      stageEls.set(stage.id, { wrap, grid, cards: [] });
    } else {
      const card = createCard(stage, stage.id);
      const error = document.createElement("div");
      error.className = "error-text";
      wrap.append(card, error);
      stageEls.set(stage.id, { wrap, card, error });
    }

    pipeline.append(wrap);
  }
}

function ensureAgentCards(totalAgents) {
  const stage = STAGES.find((item) => item.id === "agents");
  const entry = stageEls.get("agents");
  const count = Math.max(totalAgents || 1, 1);

  if (entry.cards.length === count) {
    return;
  }

  entry.grid.innerHTML = "";
  entry.cards = [];
  previousCardStates = new Map([...previousCardStates].filter(([key]) => !key.startsWith("agents-")));
  for (let i = 1; i <= count; i += 1) {
    const card = createCard(stage, "agent", `Message Agent ${i}`);
    card.dataset.stateKey = `agents-${i}`;
    entry.grid.append(card);
    entry.cards.push(card);
  }
}

function updateCard(card, state) {
  const stateKey = card.dataset.stateKey || card.dataset.stage;
  if (previousCardStates.get(stateKey) === state) {
    return;
  }

  card.classList.remove("inactive", "active", "completed", "failed");
  card.classList.add(state);
  previousCardStates.set(stateKey, state);
}

function updateProgress(status) {
  const completedCount = status.stage === "done" ? STAGES.length : (status.completed || []).length;
  const percent = Math.round((completedCount / STAGES.length) * 100);
  document.querySelector("#progress-bar").style.width = `${percent}%`;
}

function updatePill(status) {
  const pill = document.querySelector("#state-pill");
  pill.classList.remove("active", "failed");

  if (status.error) {
    pill.textContent = "Failed";
    pill.classList.add("failed");
  } else if (status.stage === "done") {
    pill.textContent = "Done";
    pill.classList.add("active");
  } else {
    pill.textContent = "Running";
    pill.classList.add("active");
  }
}

function renderStatus(status) {
  if (previousStatus && JSON.stringify(previousStatus) === JSON.stringify(status)) {
    return;
  }

  document.querySelector("#waiting").hidden = true;
  document.querySelector("#complete-banner").hidden = status.stage !== "done";
  ensureAgentCards(status.total_agents);

  const completed = new Set(status.stage === "done" ? STAGES.map((stage) => stage.id) : status.completed || []);

  for (const stage of STAGES) {
    const isActive = status.stage === stage.id && !status.error;
    const isFailed = status.stage === stage.id && Boolean(status.error);
    const state = isFailed ? "failed" : isActive ? "active" : completed.has(stage.id) ? "completed" : "inactive";
    const entry = stageEls.get(stage.id);

    if (stage.id === "agents") {
      entry.wrap.classList.toggle("failed", isFailed);
      for (const card of entry.cards) {
        updateCard(card, state);
      }
      continue;
    }

    updateCard(entry.card, state);
    entry.wrap.classList.toggle("failed", isFailed);
    entry.error.textContent = isFailed ? status.error : "";
  }

  updateProgress(status);
  updatePill(status);
  previousStatus = status;
}

function renderWaiting() {
  document.querySelector("#waiting").hidden = false;
  document.querySelector("#complete-banner").hidden = true;
  document.querySelector("#state-pill").textContent = "Waiting";
  document.querySelector("#state-pill").classList.remove("active", "failed");
  document.querySelector("#progress-bar").style.width = "0%";
}

function cleanTargets(targets) {
  const seen = new Set();
  const clean = [];

  for (const target of targets) {
    const value = target.trim().replace(/\s+/g, " ");
    const key = value.toLowerCase();
    if (!value || seen.has(key)) {
      continue;
    }

    seen.add(key);
    clean.push(value);
  }

  return clean;
}

function setSaveState(text, state = "") {
  const saveState = document.querySelector("#target-save-state");
  saveState.textContent = text;
  saveState.classList.remove("saved", "failed");
  if (state) {
    saveState.classList.add(state);
  }
}

function updateTargetSummary() {
  const summary = document.querySelector("#target-summary");
  if (!currentTargets.length) {
    summary.textContent = "No target selected yet.";
    return;
  }

  const [firstTarget, ...rest] = currentTargets;
  summary.textContent = rest.length
    ? `Targeting ${firstTarget} and ${rest.length} more.`
    : `Targeting ${firstTarget}.`;
}

function renderTargetEditor(targets) {
  currentTargets = cleanTargets(targets);
  document.querySelector("#target-queries").value = currentTargets.join("\n");
  updateTargetSummary();
}

function readTargetsFromEditor() {
  return cleanTargets(document.querySelector("#target-queries").value.split(/\r?\n/));
}

function buildTargetsFromFields() {
  const type = document.querySelector("#target-type").value.trim().replace(/\s+/g, " ");
  const places = cleanTargets(document.querySelector("#target-places").value.split(/\r?\n/));

  if (!type || !places.length) {
    setSaveState("Add type and places", "failed");
    return;
  }

  const builtTargets = places.map((place) => `${type} in ${place}`);
  renderTargetEditor(builtTargets);
  setSaveState("Ready to save");
}

async function loadTargets() {
  try {
    const response = await fetch("/api/targets", { cache: "no-store" });
    if (!response.ok) {
      throw new Error("targets not ready");
    }

    const payload = await response.json();
    renderTargetEditor(payload.targets || []);
    setSaveState("Loaded", "saved");
  } catch (error) {
    try {
      const response = await fetch(`queries.txt?t=${Date.now()}`, { cache: "no-store" });
      if (!response.ok) {
        throw new Error("queries not ready");
      }
      const text = await response.text();
      renderTargetEditor(text.split(/\r?\n/));
      setSaveState("Loaded");
    } catch (fallbackError) {
      renderTargetEditor([]);
      setSaveState("Unavailable", "failed");
    }
  }
}

async function saveTargets() {
  const targets = readTargetsFromEditor();
  if (!targets.length) {
    setSaveState("Add at least one", "failed");
    return false;
  }

  setSaveState("Saving");

  try {
    const response = await fetch("/api/targets", {
      method: "POST",
      headers: {
        "Content-Type": "application/json"
      },
      body: JSON.stringify({ targets })
    });
    const payload = await response.json();

    if (!response.ok) {
      throw new Error(payload.error || "Could not save targets.");
    }

    renderTargetEditor(payload.targets || targets);
    setSaveState("Saved", "saved");
    return true;
  } catch (error) {
    setSaveState("Save failed", "failed");
    return false;
  }
}

function renderRagAnswer(payload) {
  const answerEl = document.querySelector("#rag-answer");
  answerEl.hidden = false;
  answerEl.innerHTML = "";

  const answer = document.createElement("strong");
  answer.textContent = payload.answer || "No answer returned.";
  answerEl.append(answer);

  for (const source of payload.sources || []) {
    const sourceEl = document.createElement("div");
    sourceEl.className = "rag-source";

    const label = document.createElement("span");
    label.textContent = source.source;

    const snippet = document.createElement("p");
    snippet.textContent = source.snippet;

    sourceEl.append(label, snippet);
    answerEl.append(sourceEl);
  }
}

async function askRagHelper() {
  const question = document.querySelector("#rag-question").value.trim();
  const state = document.querySelector("#rag-state");

  if (!question) {
    state.textContent = "Add question";
    state.classList.add("failed");
    return;
  }

  state.textContent = "Retrieving";
  state.classList.remove("failed", "saved");

  try {
    const response = await fetch("/api/rag", {
      method: "POST",
      headers: {
        "Content-Type": "application/json"
      },
      body: JSON.stringify({ question })
    });
    const payload = await response.json();

    if (!response.ok) {
      throw new Error(payload.error || "RAG helper failed.");
    }

    renderRagAnswer(payload);
    state.textContent = "Retrieved";
    state.classList.add("saved");
  } catch (error) {
    state.textContent = "Unavailable";
    state.classList.add("failed");
  }
}

async function pollStatus() {
  try {
    const response = await fetch(`status.json?t=${Date.now()}`, { cache: "no-store" });
    if (!response.ok) {
      throw new Error("status not ready");
    }
    const status = await response.json();
    renderStatus(status);
  } catch (error) {
    renderWaiting();
  }
}

function startPolling() {
  if (pollTimer) {
    return;
  }

  pollStatus();
  pollTimer = setInterval(pollStatus, 1000);
}

function stopPolling() {
  if (!pollTimer) {
    return;
  }

  clearInterval(pollTimer);
  pollTimer = null;
}

function showDashboard() {
  document.querySelector("#welcome").hidden = true;
  document.querySelector("#dashboard").hidden = false;
  window.location.hash = "pipeline";
  startPolling();
}

function showWelcome() {
  stopPolling();
  document.querySelector("#dashboard").hidden = true;
  document.querySelector("#welcome").hidden = false;
  history.replaceState(null, "", window.location.pathname + window.location.search);
}

async function init() {
  await loadStickerMap();
  renderShell();
  ensureAgentCards(3);
  renderWaiting();
  await loadTargets();

  document.querySelector("#enter-dashboard").addEventListener("click", async () => {
    if (await saveTargets()) {
      showDashboard();
    }
  });
  document.querySelector("#back-home").addEventListener("click", showWelcome);
  document.querySelector("#refresh-status").addEventListener("click", pollStatus);
  document.querySelector("#build-targets").addEventListener("click", buildTargetsFromFields);
  document.querySelector("#save-targets").addEventListener("click", saveTargets);
  document.querySelector("#edit-targets").addEventListener("click", showWelcome);
  document.querySelector("#ask-rag").addEventListener("click", askRagHelper);
  document.querySelector("#rag-question").addEventListener("keydown", (event) => {
    if (event.key === "Enter") {
      askRagHelper();
    }
  });
  document.querySelector("#target-queries").addEventListener("input", () => {
    currentTargets = readTargetsFromEditor();
    updateTargetSummary();
    setSaveState("Unsaved");
  });

  if (window.location.hash === "#pipeline") {
    showDashboard();
  }
}

init();
