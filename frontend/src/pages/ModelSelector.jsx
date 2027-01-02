// Model selector: local model cards with status badges and select actions.
import Card from '../components/Card';
import Button from '../components/Button';
import Badge from '../components/Badge';

const MODELS = [
  ['Llama 3 (8B)', 'Ollama', 'Local', '4.7 GB', 'Active'],
  ['Mistral (7B)', 'Ollama', 'Local', '4.1 GB', 'Available'],
  ['Neural Chat', 'Ollama', 'Local', '3.9 GB', 'Available'],
  ['Llama 2 (70B)', 'vLLM', 'Local', '40 GB', 'Available'],
];

export default function ModelSelector() {
  return (
    <div className="max-w-[1280px] mx-auto px-[24px] nvidia-section bg-nvidia-surface-dark-2 text-nvidia-on-dark">
      <div className="flex items-center gap-[12px] mb-[24px]">
        <span className="w-[12px] h-[12px] bg-nvidia-green rounded-none"></span>
        <h2 className="text-[20px] font-bold leading-[1.25] uppercase tracking-tight">Models</h2>
      </div>
      <div className="grid gap-xl md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
        {MODELS.map((m) => (
          <Card
            key={m[0]}
            type="product-card"
            title={m[0]}
            description={m[1]}
            badge={m[2]}
          >
            <p className="text-[15px] leading-[1.67] text-nvidia-mute mb-[16px]">
              {m[2]} · {m[3]}
            </p>
            <Badge>{m[4]}</Badge>
            <div className="mt-[8px]">
              <Button
                variant="outline"
                className="w-full"
                onClick={() => {}}
                disabled={m[4] === 'Active'}
              >
                {m[4] === 'Active' ? 'Active' : 'Select'}
              </Button>
            </div>
          </Card>
        ))}
      </div>
    </div>
  );
}
