// NVIDIA footer: dark canvas, 64px vertical / 48px horizontal padding, 6-column link grid,
// utility-xs uppercase fine-print. No NVIDIA logos/wordmarks — offline-local-llm brand only.
const COLUMNS = {
  Products: ['Ollama', 'vLLM', 'ChromaDB', 'Models'],
  Software: ['Backend API', 'Frontend UI', 'Docker', 'Scripts'],
  Resources: ['Docs', 'API reference', 'Architecture', 'Installation'],
  'Company Info': ['About', 'Contributing', 'License', 'Support'],
  Solutions: ['Defense', 'Research labs', 'Industrial', 'Education'],
  Support: ['Health check', 'Issue tracker', 'FAQ', 'Contact'],
}

export default function Footer() {
  return (
    <footer className="bg-nvidia-surface-dark text-nvidia-on-dark-mute rounded-none px-[48px] py-section">
      <div className="max-w-[1280px] mx-auto">
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-6 gap-section mb-section">
          {Object.entries(COLUMNS).map(([header, links]) => (
            <div key={header}>
              <h3 className="text-[16px] font-bold leading-[1.5] text-nvidia-on-dark mb-[16px]">
                {header}
              </h3>
              <ul className="space-y-[8px] list-none p-0 m-0">
                {links.map((link) => (
                  <li key={link}>
                    <a
                      href={`#${link.toLowerCase()}`}
                      className="text-[15px] leading-[1.67] hover:underline"
                    >
                      {link}
                    </a>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>
        <div className="border-t border-nvidia-hairline-strong pt-[24px] flex flex-col md:flex-row md:items-center md:justify-between gap-[16px]">
          <p className="text-[10px] font-bold leading-[1.5] uppercase text-nvidia-mute">
            Made with ❤️ for secure, private AI assistance — fully offline edition
          </p>
          <div className="flex gap-[16px] text-[10px] font-bold leading-[1.5] uppercase text-nvidia-mute">
            <span>Privacy</span>
            <span>·</span>
            <span>Terms</span>
            <span>·</span>
            <span>License</span>
          </div>
        </div>
      </div>
    </footer>
  )
}
