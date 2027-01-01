// App shell with client-side page switching (no external router — keeps the build dependency-free).
// In-app sub-nav strip sits above the page content; dark-canvas chrome (header/footer) lives in Layout.
import React from 'react';
import Layout from './components/Layout';
import Home from './pages/Home';
import ChatInterface from './pages/ChatInterface';
import DocumentUpload from './pages/DocumentUpload';
import ModelSelector from './pages/ModelSelector';
import Settings from './pages/Settings';

const PAGES = {
  home: Home,
  chat: ChatInterface,
  documents: DocumentUpload,
  models: ModelSelector,
  settings: Settings,
};

const PAGE_LABELS = {
  home: 'Home',
  chat: 'Chat',
  documents: 'Documents',
  models: 'Models',
  settings: 'Settings',
};

export default function App() {
  const [page, setPage] = React.useState<keyof typeof PAGES>('home');

  const go = (name: keyof typeof PAGES) => setPage((name in PAGES ? name : 'home'));
  const Page = PAGES[page] || Home;

  return (
    <Layout>
      {/* In-app sub-nav strip: page switching, surface-soft, body-strong, green active pill. */}
      <nav className="bg-nvidia-surface-soft text-nvidia-ink border-b border-nvidia-hairline h-[56px]">
        <div className="max-w-[1280px] mx-auto px-[24px] h-full flex items-center justify-between">
          <div className="flex items-center gap-[12px] shrink-0">
            <button
              type="button"
              onClick={() => go('home')}
              className="bg-transparent border-0 cursor-pointer flex items-center gap-[8px] text-[16px] font-bold leading-[1.5] text-nvidia-ink hover:text-nvidia-green focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-nvidia-green rounded-sm px-[4px] py-[2px]"
            >
              Offline Local LLM
            </button>
          </div>
          <div className="flex items-center gap-[2px] shrink-0">
            {(Object.keys(PAGES) as (keyof typeof PAGES)[]).map((key) => {
              const active = page === key;
              return (
                <button
                  key={key}
                  type="button"
                  aria-current={active ? 'page' : undefined}
                  onClick={() => go(key)}
                  className={`text-[15px] leading-[1.67] rounded-sm px-[18px] py-[10px] transition-colors duration-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-nvidia-green ${
                    active
                      ? 'bg-nvidia-green text-nvidia-ink'
                      : 'text-nvidia-body hover:bg-nvidia-surface-soft hover:text-nvidia-green'
                  }`}
                >
                  {PAGE_LABELS[key]}
                </button>
              );
            })}
          </div>
          <span className="text-[12px] font-bold leading-[1.25] uppercase text-nvidia-mute shrink-0">
            offline edition
          </span>
        </div>
      </nav>
      <main className="flex-grow">
        <Page />
      </main>
    </Layout>
  );
}
