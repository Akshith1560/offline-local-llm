import React, { useState } from "react";

const API_URL = (process.env.REACT_APP_API_URL || "").replace(/\/$/, "");

export default function App() {
  const [prompt, setPrompt] = useState("");
  const [reply, setReply] = useState("");
  const [loading, setLoading] = useState(false);

  async function sendPrompt(e) {
    e.preventDefault();
    if (!prompt.trim()) return;
    setLoading(true);
    setReply("");
    try {
      const res = await fetch(`${API_URL}/api/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ prompt }),
      });
      const data = await res.json();
      setReply(data.response || data.reply || JSON.stringify(data));
    } catch (err) {
      setReply(`Request failed: ${err.message}`);
    } finally {
      setLoading(false);
    }
  }

  return (
    <main style={{ maxWidth: 720, margin: "48px auto", padding: "0 16px" }}>
      <h1>Offline / Cloud LLM</h1>
      <p style={{ opacity: 0.7, fontSize: 14 }}>
        Backend: {API_URL || "Not configured"}
      </p>
      <form onSubmit={sendPrompt} style={{ display: "flex", gap: 8 }}>
        <input
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          placeholder="Ask something..."
          style={{ flex: 1, padding: 10, borderRadius: 8, border: "1px solid #333" }}
        />
        <button type="submit" disabled={loading} style={{ padding: "10px 18px" }}>
          {loading ? "Sending..." : "Send"}
        </button>
      </form>
      {reply && (
        <pre style={{ marginTop: 20, whiteSpace: "pre-wrap", background: "#151922", padding: 16, borderRadius: 8 }}>
          {reply}
        </pre>
      )}
    </main>
  );
}
