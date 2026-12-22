import { useEffect, useState } from "react";
import { clearSettings, DEFAULT_SETTINGS, saveSettings, type AiSettings } from "../ai/provider";
import { Dialog } from "./Dialog";

interface Props {
  open: boolean;
  settings: AiSettings;
  onClose: () => void;
  onSave: (s: AiSettings) => void;
  ask: boolean;
  onAsk: (on: boolean) => void;
  easy: boolean;
  onEasy: (on: boolean) => void;
}

export function SettingsDialog({ open, settings, onClose, onSave, ask, onAsk, easy, onEasy }: Props) {
  const [draft, setDraft] = useState(settings);
  useEffect(() => {
    if (open) setDraft(settings);
  }, [open, settings]);
  const set = <K extends keyof AiSettings>(k: K, v: AiSettings[K]) => setDraft((d) => ({ ...d, [k]: v }));

  return (
    <Dialog open={open} onClose={onClose} title="Settings">
      <label className="check">
        <input type="checkbox" checked={ask} onChange={(e) => onAsk(e.target.checked)} />
        Let me guess the wrong line in my own work
      </label>
      <label className="check">
        <input type="checkbox" checked={easy} onChange={(e) => onEasy(e.target.checked)} />
        Easier reading: wider letter and word spacing
      </label>
      <h3 className="say-title mt-5">AI helpers</h3>
      <p className="m-0 text-fg2">
        Optional. Your own key turns on "Talk it through" and "Scan photo". It is stored in this browser only and sent only to the provider you choose.
      </p>
      <form
        className="mt-4 space-y-4"
        onSubmit={(e) => {
          e.preventDefault();
          saveSettings(draft);
          onSave(draft);
          onClose();
        }}
      >
        <fieldset>
          <legend className="mb-1 text-base font-bold">Provider</legend>
          <div className="flex flex-wrap gap-4">
            {(
              [
                ["gemini", "Google Gemini"],
                ["openai", "OpenAI-compatible endpoint"],
              ] as const
            ).map(([v, label]) => (
              <label key={v} className="flex min-h-11 items-center gap-2">
                <input type="radio" name="provider" checked={draft.provider === v} onChange={() => set("provider", v)} className="h-4 w-4" />
                {label}
              </label>
            ))}
          </div>
        </fieldset>
        {draft.provider === "gemini" ? (
          <>
            <Field label="Gemini API key" type="password" value={draft.geminiKey} onChange={(v) => set("geminiKey", v)} autoComplete="off" />
            <Field label="Model" value={draft.geminiModel} onChange={(v) => set("geminiModel", v)} />
          </>
        ) : (
          <>
            <Field label="Base URL" value={draft.openaiBase} onChange={(v) => set("openaiBase", v)} />
            <Field label="API key" type="password" value={draft.openaiKey} onChange={(v) => set("openaiKey", v)} autoComplete="off" />
            <Field label="Model" value={draft.openaiModel} onChange={(v) => set("openaiModel", v)} />
            <p className="text-sm text-fg2">The endpoint must allow requests from a browser (CORS). Handwriting scan needs a vision-capable model.</p>
          </>
        )}
        <div className="flex flex-wrap gap-2">
          <button type="submit" className="btn">
            Save
          </button>
          <button
            type="button"
            className="btn btn-ghost"
            onClick={() => {
              clearSettings();
              setDraft({ ...DEFAULT_SETTINGS });
              onSave({ ...DEFAULT_SETTINGS });
            }}
          >
            Remove my key
          </button>
        </div>
      </form>
    </Dialog>
  );
}

function Field({ label, value, onChange, type = "text", autoComplete }: { label: string; value: string; onChange: (v: string) => void; type?: string; autoComplete?: string }) {
  return (
    <label className="block text-base font-bold">
      {label}
      <input
        className={"field mt-1 font-normal"}
        type={type}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        spellCheck={false}
        autoComplete={autoComplete ?? "off"}
        autoCapitalize="off"
      />
    </label>
  );
}
