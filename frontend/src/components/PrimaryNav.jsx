// NVIDIA primary nav: dark canvas, 64px, body-strong, wordmark left, centered nav,
// right cluster (search + login + green CTA). No pill buttons; 2px radius only on CTA.
import Button from './Button'

const LINKS = ['Products', 'Solutions', 'Industries', 'Resources', 'Support', 'Company']

export default function PrimaryNav({ onSelect }) {
  return (
    <nav className="bg-nvidia-surface-dark text-nvidia-on-dark h-[64px] rounded-none border-b border-nvidia-hairline-strong">
      <div className="max-w-[1280px] mx-auto px-[24px] h-full flex items-center justify-between">
        <div className="flex items-center gap-[12px]">
          <span className="text-[16px] font-bold leading-[1.5] tracking-normal">OFFLINE LOCAL LLM</span>
        </div>
        <div className="hidden md:flex items-center gap-[24px]">
          {LINKS.map((link) => (
            <a
              key={link}
              href={`#${link.toLowerCase()}`}
              onClick={() => onSelect && onSelect(link)}
              className="text-[16px] font-bold leading-[1.5] hover:underline"
            >
              {link}
            </a>
          ))}
        </div>
        <div className="flex items-center gap-[12px]">
          <span className="text-[16px] font-bold leading-[1.5]">🔍</span>
          <Button variant="ghost" onClick={() => {}}>Login</Button>
          <Button variant="primary-on-dark" onClick={() => {}}>
            Get Started
          </Button>
        </div>
      </div>
    </nav>
  )
}
