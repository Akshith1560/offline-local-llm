// README-described model selector: model cards + settings table.
import Card from '../components/Card'
import Button from '../components/Button'

const MODELS = [
  ['Llama 3 (8B)', 'Ollama', 'Local', '4.7 GB', 'Active'],
  ['Mistral (7B)', 'Ollama', 'Local', '4.1 GB', 'Available'],
  ['Neural Chat', 'Ollama', 'Local', '3.9 GB', 'Available'],
  ['Llama 2 (70B)', 'vLLM', 'Local', '40 GB', 'Available'],
]

export default function ModelSelector() {
  return (
    <div className="max-w-[1280px] mx-auto px-[24px] py-section">
      <div className="flex items-center gap-[12px] mb-section">
        <span className="w-[12px] h-[12px] bg-nvidia-green rounded-none"></span>
        <h2 className="text-[20px] font-bold leading-[1.25]">Models</h2>
      </div>
      <div className="grid gap-xl md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
        {MODELS.map((m) => (
          <Card key={m[0]} type="product-card" title={m[0]} description={m[1]}>
            <p className="text-[15px] leading-[1.67] text-nvidia-mute mb-[16px]">
              {m[2]} · {m[3]}
            </p>
            <Badge status={m[4]} />
            <div className="mt-[8px]">
              <Button variant="outline" className="w-full" onClick={() => {}}>
                {m[4] === 'Active' ? 'Active' : 'Select'}
              </Button>
            </div>
          </Card>
        ))}
      </div>
    </div>
  )
}

function Badge({ status }) {
  const active = status === 'Active'
  return (
    <span className={`inline-block px-[10px] py-[4px] rounded-sm text-[12px] font-bold leading-[1.43] uppercase ${
      active
        ? 'bg-nvidia-accent-green-pale text-nvidia-green-dark'
        : 'bg-nvidia-surface-soft text-nvidia-body'
    }`}>
      {status}
    </span>
  )
}
