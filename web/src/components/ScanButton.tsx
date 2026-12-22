import { useRef, useState } from "react";
import { AiError, complete, isConfigured, type AiSettings } from "../ai/provider";
import { parseScanLines, SCAN_SYSTEM } from "../ai/prompts";

interface Props {
  settings: AiSettings;
  onOpenSettings: () => void;
  onLines: (lines: string[]) => void;
}

/** Downscale big phone photos so the request stays small. Returns base64 without the data: prefix. */
async function toJpegBase64(file: File): Promise<{ mime: string; base64: string }> {
  const bmp = await createImageBitmap(file);
  const scale = Math.min(1, 1600 / Math.max(bmp.width, bmp.height));
  const canvas = document.createElement("canvas");
  canvas.width = Math.round(bmp.width * scale);
  canvas.height = Math.round(bmp.height * scale);
  canvas.getContext("2d")!.drawImage(bmp, 0, 0, canvas.width, canvas.height);
  const url = canvas.toDataURL("image/jpeg", 0.85);
  return { mime: "image/jpeg", base64: url.split(",")[1] ?? "" };
}

export function ScanButton({ settings, onOpenSettings, onLines }: Props) {
  const input = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);

  async function onFile(file: File | undefined) {
    if (!file) return;
    setMsg(null);
    setBusy(true);
    try {
      const img = await toJpegBase64(file);
      const raw = await complete(settings, SCAN_SYSTEM, [{ role: "user", text: "Transcribe the math steps in this photo, one per line." }], img);
      const lines = parseScanLines(raw);
      if (lines.length === 0) throw new AiError("I could not find any math lines in that photo.");
      onLines(lines);
      setMsg(`Filled in ${lines.length} line${lines.length === 1 ? "" : "s"}. Read them over and fix anything before checking.`);
    } catch (e) {
      setMsg(e instanceof AiError ? e.message : "I could not read that image. Try a sharper, well-lit photo.");
    } finally {
      setBusy(false);
      if (input.current) input.current.value = "";
    }
  }

  return (
    <>
      <button
        type="button"
        className="btn btn-ghost"
        disabled={busy}
        onClick={() => (isConfigured(settings) ? input.current?.click() : onOpenSettings())}
        title={isConfigured(settings) ? undefined : "Needs your own API key (optional)"}
      >
        {busy ? "Reading photo…" : "Scan photo"}
      </button>
      <input ref={input} type="file" accept="image/*" capture="environment" className="sr-only" tabIndex={-1} aria-label="Photo of handwritten work" onChange={(e) => void onFile(e.target.files?.[0])} />
      {msg && (
        <p role="status" className="m-0 basis-full font-bold">
          {msg}
        </p>
      )}
    </>
  );
}
