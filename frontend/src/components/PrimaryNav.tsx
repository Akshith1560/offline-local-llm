// NVIDIA primary nav: dark canvas, 64px, body-strong, wordmark left, centered nav,
// right cluster (search + login + green CTA). 2px radius only on CTA. Mobile drawer
// slides in from the right; reduced-motion-safe (no animation).
import React, { useState } from 'react';
import Button from './Button';

const LINKS = ['Products', 'Solutions', 'Industries', 'Resources', 'Support', 'Company'];

type Props = {
  onSelect?: (link: string) => void
}

export default function PrimaryNav({ onSelect }: Props) {
  const [open, setOpen] = useState(false);

  return (
    <nav className="bg-nvidia-surface-dark text-nvidia-on-dark h-[64px] rounded-none border-b border-nvidia-hairline-strong">
      <div className="max-w-[1280px] mx-auto px-[24px] h-full flex items-center justify-between relative">
        {/* Wordmark — offline-local-llm brand only, no NVIDIA logos/wordmarks/trademarks. */}
        <div className="flex items-center gap-[12px]">
          <span className="text-[16px] font-bold leading-[1.5] tracking-normal">OFFLINE LOCAL LLM</span>
        </div>

        {/* Desktop: centered nav row */}
        <div className="hidden md:flex items-center gap-[24px]">
          {LINKS.map((link) => (
            <a
              key={link}
              href={`#${link.toLowerCase()}`}
              onClick={() => onSelect && onSelect(link)}
              className="text-[16px] font-bold leading-[1.5] hover:text-nvidia-green transition-colors duration-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-nvidia-green rounded-sm px-[24px] py-[8px]"
            >
              {link}
            </a>
          ))}
        </div>

        {/* Desktop: right cluster */}
        <div className="flex items-center gap-[12px]">
          <span className="text-[16px] font-bold leading-[1.5]">🔍</span>
          <Button variant="ghost" onClick={() => {}}>Login</Button>
          <Button variant="primary-on-dark" onClick={() => {}}>
            Get Started
          </Button>
        </div>

        {/* Mobile: hamburger (shown below 768px) */}
        <button
          type="button"
          className="md:hidden flex items-center gap-[12px] bg-transparent border-0 rounded-sm p-[4px] text-nvidia-on-dark hover:bg-white/10 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-nvidia-green"
          aria-expanded={open}
          aria-controls="nvidia-mobile-drawer"
          onClick={() => setOpen((o) => !o)}
        >
          <span className="text-[20px] font-bold leading-none">{open ? '✕' : '≡'}</span>
        </button>

        {/* Mobile drawer: full-height dark overlay, right-anchored, instant toggle (reduced-motion safe). */}
        <div
          id="nvidia-mobile-drawer"
          className={`fixed inset-0 z-[60] flex ${
            open ? 'flex-col' : 'hidden'
          } bg-nvidia-surface-dark text-nvidia-on-dark`}
        >
          <div className="flex-grow overflow-y-auto border-r border-nvidia-hairline-strong w-[260px] md:w-[320px] self-start p-section">
            <div className="flex items-center gap-[12px] mb-section">
              <span className="text-[16px] font-bold leading-[1.5]">OFFLINE LOCAL LLM</span>
            </div>
            <nav className="space-y-[4px] mt-[8px]">
              {LINKS.map((link) => (
                <a
                  key={link}
                  href={`#${link.toLowerCase()}`}
                  onClick={() => { onSelect && onSelect(link); setOpen(false); }}
                  className="block text-[16px] font-bold leading-[1.5] px-[24px] py-[12px] border-b border-white/5 hover:bg-white/5 hover:text-nvidia-green transition-colors duration-100"
                >
                  {link}
                </a>
              ))}
            </nav>
            <div className="mt-section flex flex-col gap-[8px]">
              <Button variant="ghost" onClick={() => { setOpen(false); }}>Login</Button>
              <Button variant="primary-on-dark" onClick={() => { setOpen(false); }}>Get Started</Button>
            </div>
          </div>
        </div>
      </div>
    </nav>
  );
}
