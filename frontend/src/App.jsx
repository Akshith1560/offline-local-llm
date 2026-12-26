// App shell with client-side page switching (no external router — keeps the build dependency-free).
import React from 'react'
import Layout from './components/Layout'
import Home from './pages/Home'
import ChatInterface from './pages/ChatInterface'
import DocumentUpload from './pages/DocumentUpload'
import ModelSelector from './pages/ModelSelector'
import Settings from './pages/Settings'

const PAGES = {
  home: Home,
  chat: ChatInterface,
  documents: DocumentUpload,
  models: ModelSelector,
  settings: Settings,
}

export default function App() {
  const [page, setPage] = React.useState('home')

  const go = (name) => setPage((name in PAGES ? name : 'home'))
  const Page = PAGES[page] || Home

  return (
    <Layout>
      <nav className="max-w-[1280px] mx-auto px-[24px] py-[24px] border-b border-nvidia-hairline flex flex-wrap gap-[16px] items-center">
        <button
          type="button"
          onClick={() => go('home')}
          className="bg-transparent border-0 cursor-pointer text-[16px] font-bold leading-[1.5] text-nvidia-ink"
        >
          Offline Local LLM
        </button>
        {['home', 'chat', 'documents', 'models', 'settings'].map((key) => (
          <button
            key={key}
            type="button"
            aria-current={page === key ? 'page' : undefined}
            onClick={() => go(key)}
            className={`bg-transparent border-0 cursor-pointer text-[15px] leading-[1.67] ${
              page === key ? 'text-nvidia-green font-bold underline' : 'text-nvidia-body hover:text-nvidia-green'
            }`}
          >
            {key.charAt(0).toUpperCase() + key.slice(1)}
          </button>
        ))}
        <span className="ml-auto text-[12px] font-bold leading-[1.25] uppercase text-nvidia-mute">
          offline edition
        </span>
      </nav>
      <Page go={go} />
    </Layout>
  )
}
