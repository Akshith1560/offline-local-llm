// Chat page: local LLM conversation with message bubbles, model card, and send form.
// Functionality and offline-local-llm copy preserved; restyled with NVIDIA tokens.
import React from 'react';
import Input from '../components/Input';
import Button from '../components/Button';
import Card from '../components/Card';
import CornerSquare from '../components/CornerSquare';
declare const process: { env: { REACT_APP_API_URL?: string } };

const API_URL = (process.env.REACT_APP_API_URL || '').replace(/\/$/, '');

export default function ChatInterface() {
  const [input, setInput] = React.useState('');
  const [loading, setLoading] = React.useState(false);
  const [messages, setMessages] = React.useState([
    { role: 'assistant', text: 'Hello. I am running fully offline. How can I help?' },
  ]);

  const handleSend = async (e: React.SyntheticEvent) => {
    e.preventDefault();
    const message = input.trim();
    if (!message || loading) return;

    const next = [...messages, { role: 'user', text: message }];
    const history = messages
      .slice(1)
      .map(({ role, text }) => ({ role, content: text }))
      .slice(-12);
    setMessages(next);
    setInput('');
    setLoading(true);

    try {
      const response = await fetch(`${API_URL}/api/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message, history }),
      });
      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.detail || `Request failed (${response.status})`);
      }
      setMessages([...next, {
        role: 'assistant',
        text: data.response || data.reply || JSON.stringify(data),
      }]);
    } catch (error) {
      setMessages([...next, { role: 'assistant', text: `Request failed: ${error instanceof Error ? error.message : String(error)}` }]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-[1280px] mx-auto px-[24px] nvidia-section">
      <div className="flex items-center gap-[12px] mb-[24px]">
        <CornerSquare className="mr-[8px]" />
        <h2 className="text-[20px] font-bold leading-[1.25]">Chat</h2>
      </div>
      <div className="grid lg:grid-cols-12 gap-xl">
        <div className="lg:col-span-8">
          <Card type="product-card" className="p-0 border-0">
            <div className="border-b border-nvidia-hairline p-xl bg-nvidia-surface-soft text-nvidia-body text-[15px] leading-[1.67]">
              Conversation — local LLM backend (Ollama/vLLM)
            </div>
            <div className="p-xl min-h-[300px] overflow-y-auto space-y-[16px]" aria-live="polite">
              {messages.map((m, i) => (
                <div
                  key={i}
                  className={`p-[12px] rounded-sm ${
                    m.role === 'user'
                      ? 'bg-nvidia-green text-nvidia-ink ml-auto max-w-[80%]'
                      : 'bg-nvidia-surface-soft text-nvidia-ink mr-auto max-w-[80%]'
                  }`}
                >
                  {m.text}
                </div>
              ))}
            </div>
          </Card>
        </div>
        <div className="lg:col-span-4">
          <Card type="resource-card" badge="SETTINGS" title="Model" description="Local model selection">
            <Input
              variant="text"
              placeholder="e.g. llama3"
              className="mb-[16px] w-full"
            />
            <Button variant="outline" className="w-full" onClick={() => {}}>
              Switch model
            </Button>
          </Card>
        </div>
      </div>
      <form onSubmit={handleSend} className="mt-section flex gap-[8px]">
        <Input
          variant="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Type a message…"
          className="flex-grow"
          disabled={loading}
        />
        <Button variant="primary" onClick={handleSend} className="px-[24px]" disabled={loading}>
          {loading ? 'Sending…' : 'Send'}
        </Button>
      </form>
    </div>
  );
}
