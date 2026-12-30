// App shell with client-side page switching (no external router — keeps the build dependency-free).
// In-app sub-nav strip sits above the page content; dark-canvas chrome (header/footer) lives in Layout.
import React from 'react';
import Layout from './components/Layout';
import Home from './pages/Home';
import ChatInterface from './pages/ChatInterface';
import DocumentUpload from './pages/DocumentUpload';
import ModelSelector from './pages/ModelSelector';
import Settings from './pages/Settings';

type PageName = keyof typeof PAGE_LABELS;
const PAGE_LABELS = {
  home: 'Home',
  chat: 'Chat',
  documents: 'Documents',
  models: 'Models',
  settings: 'Settings',
};

export default function App() {
  const [page, setPage] = React.useState<PageName>('home');

  const [settings, setSettings] = React.useState({
    framework: 'Ollama', database: 'ChromaDB', model: 'Llama 3 (8B)',
  });
  const go = (name: string) => setPage(Object.prototype.hasOwnProperty.call(PAGE_LABELS, name) ? name as PageName : 'home');
  const pages: Record<PageName, React.ReactElement> = {
    home: <Home go={go} />,
    chat: <ChatInterface go={go} settings={settings} />,
    documents: <DocumentUpload />,
    models: <ModelSelector settings={settings} setSettings={setSettings} />,
    settings: <Settings settings={settings} setSettings={setSettings} />,
  };

  return (
    <Layout go={go}>
      {/* In-app sub-nav strip: page switching, surface-soft, body-strong, green active pill. */}
      <nav className="bg-nvidia-surface-soft text-nvidia-ink border-b border-nvidia-hairline h-[56px]">
        <div className="max-w-[1280px] mx-auto px-1 md:px-[24px] h-full flex items-center justify-between">
          <div className="flex items-center gap-[12px] shrink-0 hidden xl:flex">
            <button
              type="button"
              onClick={() => go('home')}
              className="bg-transparent border-0 cursor-pointer flex items-center gap-[8px] text-[16px] font-bold leading-[1.5] text-nvidia-ink hover:text-nvidia-green focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-nvidia-green rounded-sm px-[4px] py-[2px]"
            >
              Offline Local LLM
            </button>
          </div>
          <div className="flex items-center gap-[2px] w-full justify-evenly xl:w-auto">
            {(Object.keys(PAGE_LABELS) as PageName[]).map((key) => {
              const active = page === key;
              return (
                <button
                  key={key}
                  type="button"
                  aria-current={active ? 'page' : undefined}
                  onClick={() => go(key)}
                  className={`text-xs sm:text-[15px] leading-[1.67] rounded-sm px-1 sm:px-[18px] py-[10px] transition-colors duration-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-nvidia-green ${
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
          <span className="text-[12px] font-bold leading-[1.25] uppercase text-nvidia-mute shrink-0 hidden xl:block">
            offline edition
          </span>
        </div>
      </nav>
      <main className="flex-grow">
        {pages[page]}
      </main>
    </Layout>
  );
}
