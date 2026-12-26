// README-described settings page: form inputs restyled with NVIDIA tokens.
import Input from '../components/Input'
import Button from '../components/Button'
import Card from '../components/Card'

export default function Settings() {
  return (
    <div className="max-w-[1280px] mx-auto px-[24px] py-section">
      <div className="flex items-center gap-[12px] mb-section">
        <span className="w-[12px] h-[12px] bg-nvidia-green rounded-none"></span>
        <h2 className="text-[20px] font-bold leading-[1.25]">Settings</h2>
      </div>
      <Card type="product-card">
        <div className="space-y-[16px]">
          <div>
            <label className="block text-[16px] font-bold leading-[1.5] mb-[4px] text-nvidia-ink">
              Backend framework
            </label>
            <Input variant="text" placeholder="Ollama" className="w-full" />
          </div>
          <div>
            <label className="block text-[16px] font-bold leading-[1.5] mb-[4px] text-nvidia-ink">
              Vector database
            </label>
            <Input variant="text" placeholder="ChromaDB" className="w-full" />
          </div>
          <div>
            <label className="block text-[16px] font-bold leading-[1.5] mb-[4px] text-nvidia-ink">
              Local model
            </label>
            <Input variant="text" placeholder="llama3" className="w-full" />
          </div>
          <div className="flex gap-[8px]">
            <Button variant="primary" onClick={() => {}}>Save</Button>
            <Button variant="outline" onClick={() => {}}>Cancel</Button>
          </div>
        </div>
      </Card>
    </div>
  )
}
