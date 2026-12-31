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

export default function ModelSelector({ settings, setSettings }: import('../types').SettingsProps) {
  return (
    <div className="max-w-[1280px] mx-auto px-[24px] nvidia-section">
      <div className="flex items-center gap-[12px] mb-[24px]">
        <span className="w-[12px] h-[12px] bg-nvidia-green rounded-none"></span>
        <h2 className="text-[20px] font-bold leading-[1.25]">Models</h2><p>Session preview only. No models are downloaded.</p>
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
            <Badge>{m[0] === settings.model ? 'Selected' : 'Available'}</Badge>
            <div className="mt-[8px]">
              <Button
                variant="outline"
                className="w-full"
                onClick={() => setSettings({ ...settings, model: m[0], framework: m[1] })}
                disabled={m[0] === settings.model}
              >
                {m[0] === settings.model ? 'Selected' : 'Select'}
              </Button>
            </div>
          </Card>
        ))}
      </div>
    </div>
  );
}
