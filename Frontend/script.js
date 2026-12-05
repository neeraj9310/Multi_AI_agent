(() => {
  // Change this if your backend runs somewhere else.
  const API_BASE = "";

  const STAGES = ["search", "reader", "writer", "critic"];
  const RUNNING_TEXT = {
    search: "Searching the web...",
    reader: "Scraping the top resource...",
    writer: "Drafting the report...",
    critic: "Reviewing the report...",
  };
  const IDLE_TEXT = {};
  const RESULT_FOR_STAGE = { search: "search_results", reader: "scraped_content", writer: "report", critic: "feedback" };
  const SANS_TABS = new Set(["search_results", "scraped_content", "feedback"]);
  const EXAMPLES = ["Solid-state batteries in 2026", "How do mRNA vaccines work", "State of open-source LLMs", "Rise of vertical farming"];

  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const form = $("#form"), topicEl = $("#topic"), runBtn = $("#runBtn"), stopBtn = $("#stopBtn");
  const errorBox = $("#errorBox");

  let source = null, data = {}, activeTab = "report", timer = null, stageStart = 0;

  $$(".track li").forEach(li => { IDLE_TEXT[li.dataset.stage] = $(".status", li).textContent; });

  /* ---------- theme ---------- */
  $("#themeBtn").addEventListener("click", () => {
    const root = document.documentElement;
    const dark = root.dataset.theme ? root.dataset.theme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
    root.dataset.theme = dark ? "light" : "dark";
  });

  /* ---------- markdown (small, escapes HTML first) ---------- */
  const esc = s => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  function inline(t) {
    t = esc(t);
    t = t.replace(/`([^`]+)`/g, "<code>$1</code>");
    t = t.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
    t = t.replace(/(^|[\s(])\*([^*\s][^*]*)\*/g, "$1<em>$2</em>");
    t = t.replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>');
    t = t.replace(/(^|[\s(])(https?:\/\/[^\s<)]+)/g, '$1<a href="$2" target="_blank" rel="noopener noreferrer">$2</a>');
    return t;
  }
  function markdown(src) {
    const lines = String(src || "").replace(/\r/g, "").split("\n");
    let html = "", list = null, para = [], code = null;
    const flushPara = () => { if (para.length) { html += "<p>" + inline(para.join(" ")) + "</p>"; para = []; } };
    const closeList = () => { if (list) { html += `</${list}>`; list = null; } };
    for (const raw of lines) {
      if (raw.trim().startsWith("```")) {
        if (code === null) { flushPara(); closeList(); code = []; }
        else { html += "<pre><code>" + esc(code.join("\n")) + "</code></pre>"; code = null; }
        continue;
      }
      if (code !== null) { code.push(raw); continue; }
      const line = raw.trimEnd();
      let m;
      if (!line.trim()) { flushPara(); closeList(); continue; }
      if ((m = line.match(/^(#{1,4})\s+(.*)$/))) { flushPara(); closeList(); html += `<h${m[1].length}>${inline(m[2])}</h${m[1].length}>`; continue; }
      if (/^\s*([-*_])\1{2,}\s*$/.test(line)) { flushPara(); closeList(); html += "<hr>"; continue; }
      if ((m = line.match(/^>\s?(.*)$/))) { flushPara(); closeList(); html += `<blockquote>${inline(m[1])}</blockquote>`; continue; }
      if ((m = line.match(/^\s*[-*•]\s+(.*)$/))) { flushPara(); if (list !== "ul") { closeList(); html += "<ul>"; list = "ul"; } html += `<li>${inline(m[1])}</li>`; continue; }
      if ((m = line.match(/^\s*\d+[.)]\s+(.*)$/))) { flushPara(); if (list !== "ol") { closeList(); html += "<ol>"; list = "ol"; } html += `<li>${inline(m[1])}</li>`; continue; }
      closeList(); para.push(line.trim());
    }
    if (code !== null) html += "<pre><code>" + esc(code.join("\n")) + "</code></pre>";
    flushPara(); closeList();
    return html;
  }

  /* ---------- rendering ---------- */
  function emptyState() {
    return `<div class="empty"><strong>What should we look into?</strong>
      <span>Enter a topic on the left, or start with one of these.</span>
      <div class="chips">${EXAMPLES.map(e => `<button type="button" class="chip">${esc(e)}</button>`).join("")}</div></div>`;
  }
  function skeleton(text) {
    return `<div class="skeleton" aria-live="polite"><span style="color:var(--muted)">${esc(text)}</span><i style="width:92%"></i><i style="width:78%"></i><i style="width:85%"></i><i style="width:60%"></i></div>`;
  }
  function renderPanel(key) {
    const el = $("#p-" + key);
    if (data[key]) {
      el.innerHTML = `<div class="md ${SANS_TABS.has(key) ? "sans" : ""}">${markdown(data[key])}</div>`;
    } else if (running()) {
      const stage = STAGES.find(s => RESULT_FOR_STAGE[s] === key);
      const li = $(`.track li[data-stage="${stage}"]`);
      el.innerHTML = li.classList.contains("running") ? skeleton(RUNNING_TEXT[stage])
        : (key === "report" || !anyData() ? skeleton("Waiting for earlier steps...") : skeleton("Waiting for earlier steps..."));
    } else if (!anyData()) {
      el.innerHTML = emptyState();
    } else {
      el.innerHTML = `<div class="empty"><span>Nothing here for this run.</span></div>`;
    }
    $(`.tab[data-tab="${key}"]`).classList.toggle("ready", !!data[key]);
  }
  const renderAll = () => Object.keys(RESULT_FOR_STAGE).forEach(s => renderPanel(RESULT_FOR_STAGE[s]));
  const anyData = () => Object.keys(data).length > 0;
  const running = () => source !== null;

  function showTab(key) {
    activeTab = key;
    $$(".tab").forEach(t => t.setAttribute("aria-selected", t.dataset.tab === key));
    $$(".panel").forEach(p => p.hidden = p.id !== "p-" + key);
    $("#copyBtn").parentElement.style.display = data[key] ? "flex" : "none";
  }
  $$(".tab").forEach(t => t.addEventListener("click", () => showTab(t.dataset.tab)));
  document.addEventListener("click", e => {
    if (e.target.classList.contains("chip")) { topicEl.value = e.target.textContent; topicEl.focus(); }
  });

  /* ---------- tracker ---------- */
  function setStage(stage, state, extra) {
    const li = $(`.track li[data-stage="${stage}"]`);
    li.classList.remove("running", "done", "error");
    if (state) li.classList.add(state);
    const status = $(".status", li);
    const node = $(".node", li);
    node.textContent = state === "done" ? "✓" : state === "error" ? "!" : String(STAGES.indexOf(stage) + 1);
    if (state === "running") status.textContent = RUNNING_TEXT[stage];
    else if (state === "done") status.innerHTML = `Finished in <span class="time">${extra}s</span>`;
    else if (state === "error") status.textContent = extra || "Failed";
    else status.textContent = IDLE_TEXT[stage];
  }
  function resetTracker() { STAGES.forEach(s => setStage(s, null)); }

  /* ---------- run ---------- */
  function setBusy(busy) {
    runBtn.disabled = busy; stopBtn.disabled = !busy; topicEl.disabled = busy;
    runBtn.textContent = busy ? "Researching..." : "Start research";
  }
  function showError(msg) { errorBox.textContent = msg; errorBox.classList.add("show"); }
  function finish() {
    if (source) { source.close(); source = null; }
    setBusy(false); renderAll(); showTab(activeTab);
  }

  form.addEventListener("submit", e => {
    e.preventDefault();
    const topic = topicEl.value.trim();
    if (!topic || source) return;

    data = {}; errorBox.classList.remove("show"); resetTracker();
    source = new EventSource(`${API_BASE}/api/research?topic=${encodeURIComponent(topic)}`);
    setBusy(true); renderAll(); showTab("report");

    source.onmessage = ev => {
      const msg = JSON.parse(ev.data);
      if (msg.type === "stage") {
        if (msg.status === "running") { stageStart = performance.now(); setStage(msg.stage, "running"); }
        renderAll();
      } else if (msg.type === "result") {
        const secs = ((performance.now() - stageStart) / 1000).toFixed(1);
        setStage(msg.stage, "done", secs);
        data[RESULT_FOR_STAGE[msg.stage]] = msg.content;
        renderAll();
        const key = RESULT_FOR_STAGE[msg.stage];
        if (msg.stage === "writer") showTab("report");
        else showTab(activeTab);
        $(`.tab[data-tab="${key}"]`).classList.add("ready");
      } else if (msg.type === "done") {
        finish();
      } else if (msg.type === "error") {
        const li = $(".track li.running");
        if (li) setStage(li.dataset.stage, "error", "Stopped with an error");
        showError(msg.message || "Something went wrong while running the agents.");
        finish();
      }
    };
    source.onerror = () => {
      if (!source) return;
      const li = $(".track li.running");
      if (li) setStage(li.dataset.stage, "error", "Connection lost");
      showError("Cannot reach the server. Make sure server.py is running, then try again.");
      finish();
    };
  });

  stopBtn.addEventListener("click", () => {
    const li = $(".track li.running");
    if (li) setStage(li.dataset.stage, "error", "Stopped by you");
    finish();
  });

  /* ---------- copy / download ---------- */
  $("#copyBtn").addEventListener("click", async e => {
    const text = data[activeTab]; if (!text) return;
    try { await navigator.clipboard.writeText(text); e.target.textContent = "Copied"; }
    catch { e.target.textContent = "Copy failed"; }
    setTimeout(() => e.target.textContent = "Copy", 1400);
  });
  $("#dlBtn").addEventListener("click", () => {
    const text = data[activeTab]; if (!text) return;
    const name = (topicEl.value.trim() || "research").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([text], { type: "text/markdown" }));
    a.download = `${name}-${activeTab}.md`;
    a.click(); URL.revokeObjectURL(a.href);
  });

  renderAll(); showTab("report");
})();
