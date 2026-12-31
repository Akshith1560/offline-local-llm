import { useState } from 'react';
// Home: dark-canvas hero chapter (full-bleed, single green accent, corner-square motif),
// bento feature grid, and stat callout. Copy and offline-local-llm branding preserved.
import Card from '../components/Card';
import Button from '../components/Button';
import CornerSquare from '../components/CornerSquare';

export default function Home({ go }: import('../types').Navigation) {
  const [guide, setGuide] = useState(false);
  return (
    <div className="space-y-[0px]">
      {/* Dark-canvas hero chapter */}
      <section className="bg-nvidia-surface-dark text-nvidia-on-dark relative overflow-hidden">
        <div className="max-w-[1280px] mx-auto px-4 sm:px-[48px] py-[80px] relative z-[10]">
          {/* Decorative sharp geometry: green accent rule + corner square motif (no photographic assets). */}
          <div className="absolute left-0 top-0 w-[1px] h-full bg-white/5" aria-hidden="true" />
          <div className="absolute left-0 top-[80px] w-[48px] h-[1px] bg-nvidia-green" aria-hidden="true" />

          <div className="inline-flex items-center gap-[8px] mb-[32px] text-[14px] font-bold leading-[1.43] uppercase">
            <CornerSquare className="mr-[8px]" />
            Offline AI assistant
          </div>
          <h1 className="text-3xl sm:text-[48px] font-bold leading-[1.25] mb-[24px] max-w-[480px]">
            Run LLMs entirely offline
          </h1>
          <p className="text-[22px] font-normal leading-[1.75] mb-[40px] max-w-[480px] text-nvidia-on-dark-mute">
            Secure, private AI-based assistance with no internet connectivity. Ollama and vLLM
            backends, ChromaDB vector knowledge base, local document Q&A.
          </p>
          <div className="flex flex-wrap items-center gap-[12px]">
            <Button variant="primary-on-dark" onClick={() => go('models')}>Get Started</Button>
            <Button variant="outline-on-dark" onClick={() => setGuide(!guide)}>{guide ? 'Hide Documentation' : 'View Documentation'}</Button>
          </div>
          {guide && <p className="mt-4 max-w-[480px]">Open Models to review local models. Use Documents to inspect indexing status, then open Chat to ask a question. This web preview uses sample data. Running inference requires the local service.</p>}
        </div>
      </section>

      {/* Body canvas section: bento feature grid */}
      <section className="bg-nvidia-canvas">
        <div className="max-w-[1280px] mx-auto px-[24px]">
          <div className="flex items-center gap-[12px] mb-[24px]">
            <CornerSquare className="mr-[8px]" />
            <h2 className="text-[20px] font-bold leading-[1.25]">Capabilities</h2>
          </div>
          <div className="bento-grid">
            <Card
              type="feature"
              badge="LOCAL"
              title="Dual LLM Support"
              description="Ollama and vLLM frameworks run fully on local hardware."
              thumbnail="LLM"
              rowSpan={2}
              colSpan={2}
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
        <div className="max-w-[1280px] mx-auto px-[24px] nvidia-section">
          <Card
            type="callout"
            className="p-xxl text-center border-nvidia-hairline"
            title="100%"
            description="Offline operation — no cloud dependency, no telemetry."
          />
        </div>
      </section>
    </div>
  );
}
