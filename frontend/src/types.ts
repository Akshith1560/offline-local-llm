export type Navigation = { go: (page: string) => void };
export type Preferences = { framework: string; database: string; model: string };
export type SettingsProps = {
  settings: Preferences;
  setSettings: React.Dispatch<React.SetStateAction<Preferences>>;
};
