// Chat page: local LLM conversation with message bubbles, model card, and send form.
// Functionality and offline-local-llm copy preserved; restyled with NVIDIA tokens.
import React from 'react';
import Input from '../components/Input';
import Button from '../components/Button';
import Card from '../components/Card';
import CornerSquare from '../components/CornerSquare';

const API_URL = (process.env.REACT_APP_API_URL || '').trim().replace(/\/+$/, '');
const connected = Boolean(API_URL) || process.env.REACT_APP_SAME_ORIGIN_API === 'true';

export default function ChatInterface({ go, settings }: import('../types').Navigation & Pick<import('../types').SettingsProps, 'settings'>) {
  const [input, setInput] = React.useState('');
  const [loading, setLoading] = React.useState(false);
  const [messages, setMessages] = React.useState([
    { role: 'assistant', text: connected
      ? 'Ask a question using the configured service.'
      : 'Preview only. Open your private studio to run a model. This page will not send messages.', },
  ]);

  const handleSend = async (e: React.FormEvent) => {
    e.preventDefault();
    const message = input.trim();
    if (!connected || !message || loading) return;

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
      if (!response.headers.get('content-type')?.includes('application/json')) {
        throw new Error('The configured chat service did not return JSON.');
      }
      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.detail || `Request failed (${response.status})`);
      }
      setMessages([...next, {
        role: 'assistant',
        text: data.response || data.reply || JSON.stringify(data),
      }]);
    } catch (error) {
      setMessages([...next, { role: 'assistant', text: `Request failed: ${error instanceof Error ? error.message : "Unknown error"}` }]);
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
              {connected ? 'Conversation' : 'Preview · no inference service configured'}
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
          <Card type="resource-card" badge="SETTINGS" title="Model" description="Preview selection. The service chooses the running model.">
            <Input
              variant="text"
              aria-label="Preview model" readOnly value={settings.model}
              className="mb-[16px] w-full"
            />
            <Button variant="outline" className="w-full" onClick={() => go('models')}>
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
          placeholder={connected ? 'Type a message…' : 'Chat unavailable in preview'}
          className="flex-grow"
          disabled={!connected || loading}
        />
        <Button variant="primary" onClick={handleSend} className="px-[24px]" disabled={!connected || loading}>
          {loading ? 'Sending…' : 'Send'}
        </Button>
      </form>
    </div>
  );
}
