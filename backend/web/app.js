"use strict";
(() => {
    function $(id) {
        const el = document.getElementById(id);
        if (!el)
            throw new Error("Missing element " + id);
        return el;
    }
    const reason = (error) => error instanceof Error ? error.message : "Unexpected error";
    let busy = false, controller = null, history = [];
    const storageKey = "private-ai-chat-v2";
    const chatsKey = "studio-chats-1";
    let chats = [], active = null;
    function renderList() {
        $("threads").replaceChildren();
        for (const thread of chats) {
            const b = document.createElement("button");
            b.textContent = thread.items[0]?.content.slice(0, 55) || "Untitled";
            b.classList.toggle("selected", thread.id === active);
            b.onclick = () => {
                if (!busy)
                    openChat(thread);
            };
            $("threads").append(b);
        }
        $("current").textContent = history[0]?.content.slice(0, 60) || "New chat";
    }
    function saveHistory() {
        if (!active && history.length)
            active = crypto.randomUUID();
        chats = chats.filter((t) => t.id !== active);
        if (history.length && active)
            chats.unshift({ id: active, items: history.slice(-60) });
        chats = chats.slice(0, 25);
        renderList();
        try {
            if ($("memory").checked)
                localStorage.setItem(chatsKey, JSON.stringify(chats));
            else
                localStorage.removeItem(chatsKey);
            localStorage.removeItem(storageKey);
        }
        catch {
            status("Could not update browser storage.");
        }
    }
    const welcome = $("welcome");
    function openChat(t) {
        active = t?.id || null;
        history = t?.items.slice() || [];
        $("chat").replaceChildren(welcome);
        welcome.hidden = !!history.length;
        for (const m of history)
            message(m.role, m.content);
        renderList();
        status("");
        $("panel").classList.remove("open");
    }
    function restoreHistory() {
        try {
            let saved = JSON.parse(localStorage.getItem(chatsKey) || "null");
            const legacy = JSON.parse(localStorage.getItem(storageKey) || "null");
            if (!saved && Array.isArray(legacy))
                saved = [{ id: crypto.randomUUID(), items: legacy }];
            if (!Array.isArray(saved))
                return;
            chats = saved
                .filter((t) => t &&
                typeof t.id === "string" &&
                Array.isArray(t.items) &&
                t.items.every((m) => m &&
                    ["user", "assistant"].includes(m.role) &&
                    typeof m.content === "string"))
                .slice(0, 25);
            $("memory").checked = true;
            openChat(chats[0]);
        }
        catch {
            status("Unable to restore browser history.");
        }
    }
    const status = (text) => {
        $("status").textContent = text;
    };
    async function api(path, options = {}) {
        const headers = new Headers(options.headers);
        if ($("key").value)
            headers.set("X-API-Key", $("key").value);
        const response = await fetch(path, { ...options, headers });
        if (!response.ok) {
            const error = await response.json().catch(() => ({}));
            throw Error(typeof error.detail === "string"
                ? error.detail
                : "Request failed (" + response.status + ")");
        }
        return response;
    }
    async function refresh() {
        try {
            const health = await (await api("/health")).json();
            $("health").textContent = "Engine status: " + health.status;
            const data = await (await api("/api/models")).json();
            const selected = $("model").value;
            $("model").replaceChildren();
            Object.entries(data.engines).forEach(([engine, models]) => models.forEach((model) => {
                const option = document.createElement("option");
                option.value = JSON.stringify([engine, model]);
                option.textContent = engine + " · " + model;
                $("model").append(option);
            }));
            if ([...$("model").options].some((o) => o.value === selected))
                $("model").value = selected;
            await docs();
            status($("model").value
                ? "Connected · ready to chat"
                : "No chat models installed");
        }
        catch (error) {
            $("model").replaceChildren();
            $("documents").replaceChildren();
            status(reason(error) === "Authentication required"
                ? "Enter your access key in the sidebar."
                : reason(error));
        }
    }
    async function docs() {
        const data = await (await api("/api/documents")).json();
        $("documents").replaceChildren();
        for (const doc of data.documents) {
            const item = document.createElement("div");
            item.className = "doc";
            const name = document.createElement("span");
            name.textContent = doc.filename + " (" + doc.chunk_count + ")";
            const remove = document.createElement("button");
            remove.textContent = "Delete";
            remove.onclick = async () => {
                if (!confirm("Remove this document from the active index?"))
                    return;
                try {
                    await api("/api/documents/" + encodeURIComponent(doc.id), {
                        method: "DELETE",
                    });
                    await docs();
                }
                catch (error) {
                    status(reason(error));
                }
            };
            item.append(name, remove);
            $("documents").append(item);
        }
    }
    function message(role, value) {
        const node = document.createElement("div");
        node.className = "message " + role;
        node.textContent = value;
        welcome.hidden = true;
        $("chat").append(node);
        $("chat").scrollTop = $("chat").scrollHeight;
        return node;
    }
    $("refresh").onclick = refresh;
    $("key").onchange = refresh;
    $("clear").onclick = () => {
        if (!busy && confirm("Clear this conversation?")) {
            history = [];
            saveHistory();
            openChat();
        }
    };
    $("memory").onchange = saveHistory;
    $("new").onclick = () => {
        if (!busy)
            openChat();
    };
    $("menu").onclick = () => $("panel").classList.add("open");
    $("close").onclick = () => $("panel").classList.remove("open");
    $("theme").onclick = () => {
        const next = { System: "Dark", Dark: "Light", Light: "System" }[$("theme").textContent ?? "System"] ?? "System";
        $("theme").textContent = next;
        document.documentElement.dataset.theme = next;
    };
    $("prompt").onkeydown = (e) => {
        if (e.key === "Enter" && !e.shiftKey && !e.isComposing) {
            e.preventDefault();
            if (!busy)
                $("composer").requestSubmit();
        }
    };
    for (const b of document.querySelectorAll("[data-fill]"))
        b.onclick = () => {
            $("prompt").value = b.dataset.fill ?? "";
            $("rag").checked = b.id === "summary";
            $("prompt").focus();
        };
    $("stop").onclick = () => {
        if (controller)
            controller.abort();
    };
    $("upload").onclick = async () => {
        const file = $("file").files?.[0];
        if (!file)
            return status("Choose a document first.");
        $("upload").disabled = true;
        try {
            const body = new FormData();
            body.append("file", file);
            status("Indexing locally…");
            await api("/api/documents/upload", { method: "POST", body });
            await docs();
            status("Document indexed.");
        }
        catch (error) {
            status(reason(error));
        }
        finally {
            $("upload").disabled = false;
        }
    };
    $("composer").onsubmit = async (event) => {
        event.preventDefault();
        if (busy || !$("model").value)
            return status("Select an available local model.");
        const prompt = $("prompt").value.trim();
        if (!prompt)
            return;
        status("Generating locally…");
        busy = true;
        controller = new AbortController();
        $("send").disabled = true;
        $("stop").disabled = false;
        message("user", prompt);
        const output = message("assistant", "");
        $("prompt").value = "";
        try {
            const [engine, model] = JSON.parse($("model").value);
            const response = await api("/api/chat/stream", {
                method: "POST",
                signal: controller.signal,
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    message: prompt,
                    engine,
                    model,
                    history: history.slice(-12),
                    max_tokens: Number($("depth").value),
                    use_documents: $("rag").checked,
                }),
            });
            if (!response.body)
                throw Error("Empty response");
            const reader = response.body.getReader(), decoder = new TextDecoder();
            let buffer = "", finished = false, sources = [], metrics = {};
            const handle = (line) => {
                if (!line.trim())
                    return;
                const data = JSON.parse(line);
                if (data.type === "token") {
                    const chat = $("chat"), near = chat.scrollHeight - chat.clientHeight - chat.scrollTop < 100;
                    output.textContent += data.text;
                    if (near)
                        chat.scrollTop = chat.scrollHeight;
                }
                if (data.type === "sources")
                    sources = data.sources;
                if (data.type === "error")
                    throw Error(data.detail);
                if (data.type === "done") {
                    finished = true;
                    metrics = data.metrics || {};
                }
            };
            try {
                for (;;) {
                    const { value, done } = await reader.read();
                    if (done)
                        break;
                    buffer += decoder.decode(value, { stream: true });
                    const lines = buffer.split("\n");
                    buffer = lines.pop() ?? "";
                    lines.forEach(handle);
                }
                buffer += decoder.decode();
                handle(buffer);
                if (!finished)
                    throw Error("Stream ended before completion");
            }
            finally {
                await reader.cancel().catch(() => { });
            }
            if (sources.length) {
                const source = document.createElement("details");
                source.className = "source";
                const summary = document.createElement("summary");
                summary.textContent = "View sources (" + sources.length + ")";
                source.append(summary);
                const excerpts = document.createElement("div");
                source.append(excerpts);
                sources.forEach((citation, index) => {
                    const item = document.createElement("article");
                    const label = document.createElement("strong");
                    label.textContent =
                        "[" +
                            (index + 1) +
                            "] " +
                            citation.filename +
                            " · excerpt " +
                            (Number(citation.chunk) + 1);
                    const passage = document.createElement("p");
                    passage.textContent = citation.text;
                    item.append(label, passage);
                    excerpts.append(item);
                });
                $("chat").append(source);
            }
            history.push({ role: "user", content: prompt }, {
                role: "assistant",
                content: (output.textContent ?? "").slice(0, 4096),
            });
            history = history.slice(-60);
            saveHistory();
            status("Completed locally · first chunk " +
                (metrics.first_chunk_ms ?? "—") +
                " ms · total " +
                (metrics.elapsed_ms ?? "—") +
                " ms");
        }
        catch (error) {
            if (controller.signal.aborted &&
                error instanceof Error &&
                error.name === "AbortError") {
                status("Generation stopped.");
            }
            else {
                output.textContent += "\n" + reason(error);
                status("Response incomplete.");
            }
        }
        finally {
            busy = false;
            controller = null;
            $("send").disabled = false;
            $("stop").disabled = true;
        }
    };
    restoreHistory();
    refresh();
})();
