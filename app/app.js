"use strict";

const token = document.querySelector('meta[name="tracer-token"]').content;
const byId = (id) => document.getElementById(id);
let activeId = null;
let timer = null;

async function request(path, body) {
  const options = { headers: { "X-TRACER-Token": token } };
  if (body !== undefined) {
    options.method = "POST";
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }
  const response = await fetch(path, options);
  const value = await response.json();
  if (!response.ok || !value.ok) throw new Error(value.error || "本机服务请求失败");
  return value;
}

function errorMessage(message) {
  const box = byId("errorBox");
  box.textContent = message || "";
  box.hidden = !message;
}

function setBusy(busy) {
  byId("runButton").disabled = busy;
  byId("demoButton").disabled = busy;
  byId("stopButton").hidden = !busy;
}

function addText(parent, tag, text, className) {
  const node = document.createElement(tag);
  node.textContent = text;
  if (className) node.className = className;
  parent.append(node);
  return node;
}

function renderRound(row) {
  const card = document.createElement("article");
  card.className = "round";
  const head = document.createElement("header");
  addText(head, "span", `第 ${row.round} 轮`);
  addText(head, "span", row.compile_ok ? "Lean 通过" : `未通过 · ${row.category || "检查中"}`,
    row.compile_ok ? "pass" : "fail");
  card.append(head);
  const body = document.createElement("div");
  body.className = "body";
  if (row.summary) addText(body, "p", row.summary);
  if (row.candidate) {
    addText(body, "strong", "候选证明");
    addText(body, "pre", row.candidate);
  }
  if (row.examples && row.examples.length) {
    addText(body, "p", `检索例子：${row.examples.join("、")}`);
  }
  const usage = row.usage || {};
  const bits = [];
  if (usage.total_tokens != null) bits.push(`${usage.total_tokens} token`);
  if (row.generation_ms != null) bits.push(`生成 ${Math.round(row.generation_ms / 1000)} 秒`);
  if (row.compile_ms != null) bits.push(`Lean ${Math.round(row.compile_ms / 1000)} 秒`);
  if (bits.length) addText(body, "div", bits.join(" · "), "stats");
  card.append(body);
  return card;
}

function render(state) {
  byId("emptyState").hidden = true;
  byId("resultState").hidden = false;
  byId("runMessage").textContent = state.message;
  byId("runModel").textContent = state.model;
  byId("runTheorem").textContent = state.theorem;
  byId("runDir").textContent = `本机记录：${state.run_dir}`;
  const badge = byId("statusBadge");
  badge.textContent = state.status === "running" ? "运行中" : state.status === "done" ? "已完成" : state.status === "stopping" ? "停止中" : state.status === "stopped" ? "已停止" : "发生错误";
  badge.className = "status-badge " + (state.solution ? "ok" : ["error", "stopped"].includes(state.status) ? "bad" : "");
  const rounds = byId("rounds");
  rounds.replaceChildren(...(state.rounds || []).map(renderRound));
  const box = byId("solutionBox");
  box.hidden = !state.solution;
  byId("solutionPath").textContent = state.solution || "";
  if (!["running", "stopping"].includes(state.status)) {
    if (timer) clearInterval(timer);
    timer = null;
    setBusy(false);
  }
}

async function poll() {
  if (!activeId) return;
  try {
    render(await request(`/api/status?id=${encodeURIComponent(activeId)}`));
  } catch (error) {
    errorMessage(error.message);
    if (timer) clearInterval(timer);
    timer = null;
    setBusy(false);
  }
}

async function begin(payload) {
  errorMessage("");
  setBusy(true);
  try {
    const started = await request("/api/start", payload);
    activeId = started.id;
    await poll();
    if (timer) clearInterval(timer);
    timer = setInterval(poll, 1000);
  } catch (error) {
    errorMessage(error.message);
    setBusy(false);
  }
}

byId("demoButton").addEventListener("click", () => begin({ mode: "demo" }));

byId("repairForm").addEventListener("submit", (event) => {
  event.preventDefault();
  const key = byId("apiKey").value;
  const payload = {
    mode: "live", file: byId("file").value, theorem: byId("theorem").value,
    condition: byId("condition").value, max_rounds: Number(byId("maxRounds").value),
    api_url: byId("apiUrl").value, model: byId("model").value,
    wire_api: byId("wireApi").value, api_key: key,
    max_tokens: Number(byId("maxTokens").value), timeout: Number(byId("timeout").value),
    temperature: Number(byId("temperature").value),
  };
  byId("apiKey").value = "";
  begin(payload);
});

byId("pickButton").addEventListener("click", async () => {
  errorMessage("");
  try {
    const answer = await request("/api/pick-file", {});
    if (answer.file) byId("file").value = answer.file;
  } catch (error) { errorMessage(error.message); }
});

byId("stopButton").addEventListener("click", async () => {
  if (!activeId) return;
  try { await request("/api/stop", { id: activeId }); await poll(); }
  catch (error) { errorMessage(error.message); }
});

byId("downloadButton").addEventListener("click", async () => {
  if (!activeId) return;
  try {
    const response = await fetch(`/api/solution?id=${encodeURIComponent(activeId)}`,
      { headers: { "X-TRACER-Token": token } });
    if (!response.ok) throw new Error("证明文件尚未准备好");
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = byId("solutionPath").textContent.split(/[\\/]/).pop() || "proof.lean";
    link.click();
    URL.revokeObjectURL(url);
  } catch (error) { errorMessage(error.message); }
});

