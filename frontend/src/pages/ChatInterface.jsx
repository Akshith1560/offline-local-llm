// README-described chat page, restyled with NVIDIA tokens (cards, inputs, buttons).
import React from 'react'
import Input from '../components/Input'
import Button from '../components/Button'
import Card from '../components/Card'

export default function ChatInterface() {
  const [input, setInput] = React.useState('')
  const [messages, setMessages] = React.useState([
    { role: 'assistant', text: 'Hello. I am running fully offline. How can I help?' },
  ])

  const handleSend = (e) => {
    e.preventDefault()
    if (!input.trim()) return
    const next = [...messages, { role: 'user', text: input }]
    setMessages(next)
    setInput('')
  }

  return (
    <div className="max-w-[1280px] mx-auto px-[24px] py-section">
      <div className="flex items-center gap-[12px] mb-section">
        <span className="w-[12px] h-[12px] bg-nvidia-green rounded-none"></span>
        <h2 className="text-[20px] font-bold leading-[1.25]">Chat</h2>
      </div>
      <div className="grid lg:grid-cols-12 gap-xl">
        <div className="lg:col-span-8">
          <Card type="product-card" className="p-0 border-0">
            <div className="border-b border-nvidia-hairline p-xl bg-nvidia-surface-soft text-nvidia-body text-[15px] leading-[1.67]">
              Conversation — local LLM backend (Ollama/vLLM)
            </div>
            <div className="p-xl min-h-[300px] overflow-y-auto space-y-[16px]">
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
        />
        <Button variant="primary" onClick={handleSend} className="px-[24px]">
          Send
        </Button>
      </form>
    </div>
  )
}
