import { useState } from 'react';
// Settings page: backend/vector/model configuration form. Offline-local-llm copy preserved.
import Input from '../components/Input';
import Button from '../components/Button';
import Card from '../components/Card';
import CornerSquare from '../components/CornerSquare';

export default function Settings({ settings, setSettings }: import('../types').SettingsProps) {
  const [draft, edit] = useState(settings);
  const [status, notify] = useState('');
  function field(key: keyof typeof draft) {
    return {
      value: draft[key],
      'aria-label': key,
      onChange: (e: React.ChangeEvent<HTMLInputElement>) => { edit({ ...draft, [key]: e.target.value }); notify(''); },
    };
  }
  return (
    <div className="max-w-[1280px] mx-auto px-[24px] nvidia-section">
      <div className="flex items-center gap-[12px] mb-[24px]">
        <CornerSquare className="mr-[8px]" />
        <h2 className="text-[20px] font-bold leading-[1.25]">Settings</h2>
      </div>
      <p>Preview preferences last until you reload. The local service controls inference.</p>
      <p role="status">{status}</p>
      <Card type="product-card">
        <div className="space-y-[24px]">
          <div>
            <label className="block text-[16px] font-bold leading-[1.5] mb-[4px] text-nvidia-ink">
              Backend framework
            </label>
            <Input variant="text" {...field('framework')} className="w-full" />
          </div>
          <div>
            <label className="block text-[16px] font-bold leading-[1.5] mb-[4px] text-nvidia-ink">
              Vector database
            </label>
            <Input variant="text" {...field('database')} className="w-full" />
          </div>
          <div>
            <label className="block text-[16px] font-bold leading-[1.5] mb-[4px] text-nvidia-ink">
              Local model
            </label>
            <Input variant="text" {...field('model')} className="w-full" />
          </div>
          <div className="flex gap-[8px]">
            <Button variant="primary" disabled={Object.values(draft).some(value => !value.trim())}
              onClick={() => { setSettings(draft); notify('Saved for this session'); }}>
              Save
            </Button>
            <Button variant="outline" onClick={() => { edit(settings); notify('Changes discarded'); }}>
              Cancel
            </Button>
          </div>
        </div>
      </Card>
    </div>
  );
}
