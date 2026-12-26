// Hero (dark canvas chapter) + body section of feature/product cards + stat callout.
import Card from '../components/Card'
import Button from '../components/Button'

export default function Home() {
  return (
    <div className="space-y-section">
      {/* Dark-canvas hero chapter */}
      <section className="bg-nvidia-surface-dark text-nvidia-on-dark p-[80px] px-[48px] rounded-none relative overflow-hidden">
        <div className="max-w-[1280px] mx-auto">
          <div className="inline-flex items-center gap-[8px] mb-[24px] text-[14px] font-bold leading-[1.43] uppercase">
            <span className="w-[12px] h-[12px] bg-nvidia-green rounded-none"></span>
            Offline AI assistant
          </div>
          <h1 className="text-[48px] font-bold leading-[1.25] mb-[24px] max-w-[480px]">
            Run LLMs entirely offline
          </h1>
          <p className="text-[22px] font-normal leading-[1.75] mb-[32px] max-w-[480px] text-nvidia-on-dark-mute">
            Secure, private AI-based assistance with no internet connectivity. Ollama and vLLM
            backends, ChromaDB vector knowledge base, local document Q&A.
          </p>
          <div className="flex items-center gap-[12px]">
            <Button variant="primary-on-dark">Get Started</Button>
            <Button variant="outline-on-dark">View Documentation</Button>
          </div>
        </div>
      </section>

      {/* Body canvas section: feature cards */}
      <section className="bg-nvidia-canvas">
        <div className="max-w-[1280px] mx-auto px-[24px] py-section">
          <div className="flex items-center gap-[12px] mb-section">
            <span className="w-[12px] h-[12px] bg-nvidia-green rounded-none"></span>
            <h2 className="text-[20px] font-bold leading-[1.25]">Capabilities</h2>
          </div>
          <div className="grid gap-xl md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
            <Card
              type="feature"
              badge="LOCAL"
              title="Dual LLM Support"
              description="Ollama and vLLM frameworks run fully on local hardware."
              thumbnail="LLM"
            />
            <Card
              type="feature"
              badge="VECTOR DB"
              title="Local Knowledge Base"
              description="ChromaDB integration for context-aware retrieval and Q&A."
              thumbnail="Vector"
            />
            <Card
              type="feature"
              badge="OFFLINE"
              title="Document Processing"
              description="Summarization, embedding, and retrieval without internet."
              thumbnail="Docs"
            />
            <Card
              type="feature"
              badge="SECURE"
              title="Production Ready"
              description="Docker, logging, monitoring for closed-network environments."
              thumbnail="Docker"
            />
          </div>
        </div>
      </section>

      {/* Stat callout */}
      <section className="bg-nvidia-surface-soft">
        <div className="max-w-[1280px] mx-auto px-[24px] py-[32px]">
          <Card
            type="callout"
            className="p-xxl text-center border-nvidia-hairline"
            title="100%"
            description="Offline operation — no cloud dependency, no telemetry."
          />
        </div>
      </section>
    </div>
  )
}
