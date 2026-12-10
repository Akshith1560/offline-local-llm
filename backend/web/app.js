"use strict";
const $ = id => document.getElementById(id);
let busy = false, controller = null, history = [];
const storageKey = "private-ai-chat-v2";
function saveHistory() {
  try {
    if ($("memory").checked) localStorage.setItem(storageKey, JSON.stringify(history.slice(-12)));
    else localStorage.removeItem(storageKey);
  } catch (_) { status("Browser storage unavailable."); }
}
function restoreHistory() {
  try {
    const saved = JSON.parse(localStorage.getItem(storageKey) || "null");
    if (!Array.isArray(saved)) return;
    history = saved.filter(x => x && ["user","assistant"].includes(x.role) && typeof x.content === "string").slice(-12);
    $("memory").checked = true;
    for (const entry of history) message(entry.role, entry.content);
  } catch (_) { /* invalid local storage */ }
}
const status = text => { $("status").textContent = text; };
async function api(path, options = {}) {
  const headers = new Headers(options.headers);
  if ($("key").value) headers.set("X-API-Key", $("key").value);
  const response = await fetch(path, {...options, headers});
  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw Error(typeof error.detail === "string" ? error.detail : "Request failed (" + response.status + ")");
  }
  return response;
}
async function refresh() {
  try {
    const health = await (await api("/health")).json();
    $("health").textContent = "Engine status: " + health.status;
    const data = await (await api("/api/models")).json();
    $("model").replaceChildren();
    Object.entries(data.engines).forEach(([engine, models]) => models.forEach(model => {
      const option = document.createElement("option");
      option.value = JSON.stringify([engine, model]); option.textContent = engine + " · " + model;
      $("model").append(option);
    }));
    await docs();
  } catch (error) { status(error.message); }
}
async function docs() {
  const data = await (await api("/api/documents")).json();
  $("documents").replaceChildren();
  for (const doc of data.documents) {
    const item = document.createElement("div"); item.className = "doc";
    const name = document.createElement("span"); name.textContent = doc.filename + " (" + doc.chunk_count + ")";
    const remove = document.createElement("button"); remove.textContent = "Delete";
    remove.onclick = async () => {
      if (!confirm("Remove this document from the active index?")) return;
      try { await api("/api/documents/" + encodeURIComponent(doc.id), {method:"DELETE"}); await docs(); }
      catch (error) { status(error.message); }
    };
    item.append(name, remove); $("documents").append(item);
  }
}
function message(role, value) {
  const node = document.createElement("div"); node.className = "message " + role; node.textContent = value;
  $("chat").append(node); return node;
}
$("refresh").onclick = refresh;
$("key").onchange = refresh;
$("clear").onclick = () => { if (!busy) { history = []; $("chat").replaceChildren(); saveHistory(); } };
$("memory").onchange = saveHistory;
$("stop").onclick = () => { if (controller) controller.abort(); };
$("upload").onclick = async () => {
  const file = $("file").files[0]; if (!file) return status("Choose a document first.");
  $("upload").disabled = true;
  try {
    const body = new FormData(); body.append("file", file);
    status("Indexing locally…"); await api("/api/documents/upload", {method:"POST", body});
    await docs(); status("Document indexed.");
  } catch (error) { status(error.message); }
  finally { $("upload").disabled = false; }
};
$("composer").onsubmit = async event => {
  event.preventDefault();
  if (busy || !$("model").value) return status("Select an available local model.");
  const prompt = $("prompt").value.trim(); if (!prompt) return;
  busy = true; controller = new AbortController(); $("send").disabled = true; $("stop").disabled = false;
  message("user", prompt); const output = message("assistant", "");
  $("prompt").value = "";
  try {
    const [engine, model] = JSON.parse($("model").value);
    const response = await api("/api/chat/stream", {method:"POST", signal:controller.signal, headers:{"Content-Type":"application/json"},
      body:JSON.stringify({message:prompt, engine, model, history:history.slice(-12), use_documents:$("rag").checked})});
    const reader = response.body.getReader(), decoder = new TextDecoder();
    let buffer = "", finished = false, sources = [], metrics = {};
    const handle = line => {
      if (!line.trim()) return;
      const data = JSON.parse(line);
      if (data.type === "token") output.textContent += data.text;
      if (data.type === "sources") sources = data.sources;
      if (data.type === "error") throw Error(data.detail);
      if (data.type === "done") { finished = true; metrics = data.metrics || {}; }
    };
    try {
      for (;;) {
        const {value, done} = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, {stream:true});
        const lines = buffer.split("\n"); buffer = lines.pop(); lines.forEach(handle);
      }
      buffer += decoder.decode(); handle(buffer);
      if (!finished) throw Error("Stream ended before completion");
    } finally { await reader.cancel().catch(() => {}); }
    if (sources.length) {
      const source = document.createElement("p"); source.className = "source";
      source.textContent = sources.map((s,i) => "["+(i+1)+"] "+s.filename+" · chunk "+s.chunk).join("\n");
      $("chat").append(source);
    }
    history.push({role:"user",content:prompt},{role:"assistant",content:output.textContent.slice(0,4096)}); history = history.slice(-12); saveHistory();
    status("Completed locally · first chunk " + (metrics.first_chunk_ms ?? "—") + " ms · total " + (metrics.elapsed_ms ?? "—") + " ms");
  } catch (error) { output.textContent += "\n" + error.message; status("Response incomplete."); }
  finally { busy = false; controller = null; $("send").disabled = false; $("stop").disabled = true; }
};
restoreHistory();
refresh();
