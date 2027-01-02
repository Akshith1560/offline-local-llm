// Settings page: backend/vector/model configuration form. Offline-local-llm copy preserved.
import Input from '../components/Input';
import Button from '../components/Button';
import Card from '../components/Card';
import CornerSquare from '../components/CornerSquare';

export default function Settings() {
  return (
    <div className="max-w-[1280px] mx-auto px-[24px] nvidia-section">
      <div className="flex items-center gap-[12px] mb-[24px]">
        <CornerSquare className="mr-[8px]" />
        <h2 className="text-[20px] font-bold leading-[1.25] uppercase tracking-tight">Settings</h2>
      </div>
      <Card type="product-card">
        <div className="space-y-[24px]">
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
            <Button variant="primary" onClick={() => {}}>
              Save
            </Button>
            <Button variant="outline" onClick={() => {}}>
              Cancel
            </Button>
          </div>
        </div>
      </Card>
    </div>
  );
}
