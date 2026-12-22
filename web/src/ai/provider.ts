// Optional AI layer. Everything here is opt-in and bring-your-own-key.
// Keys live in localStorage only and are sent only to the provider the user picked.

export type ProviderKind = "gemini" | "openai";

export interface AiSettings {
  provider: ProviderKind;
  geminiKey: string;
  geminiModel: string;
  openaiBase: string;
  openaiKey: string;
  openaiModel: string;
}

export const DEFAULT_SETTINGS: AiSettings = {
  provider: "gemini",
  geminiKey: "",
  geminiModel: "gemini-2.5-flash",
  openaiBase: "https://api.openai.com/v1",
  openaiKey: "",
  openaiModel: "gpt-4o-mini",
};

const KEY = "linethree.ai.v1";

export function loadSettings(): AiSettings {
  try {
    const raw = localStorage.getItem(KEY);
    if (!raw) return { ...DEFAULT_SETTINGS };
    return { ...DEFAULT_SETTINGS, ...(JSON.parse(raw) as Partial<AiSettings>) };
  } catch {
    return { ...DEFAULT_SETTINGS };
  }
}

export function saveSettings(s: AiSettings): void {
  try {
    localStorage.setItem(KEY, JSON.stringify(s));
  } catch {
    /* storage may be blocked; the settings then only live for this session */
  }
}

export function clearSettings(): void {
  try {
    localStorage.removeItem(KEY);
  } catch {
    /* ignore */
  }
}

export function isConfigured(s: AiSettings): boolean {
  return s.provider === "gemini"
    ? s.geminiKey.trim() !== "" && s.geminiModel.trim() !== ""
    : s.openaiKey.trim() !== "" && s.openaiModel.trim() !== "" && s.openaiBase.trim() !== "";
}

export interface ChatMessage {
  role: "user" | "assistant";
  text: string;
}

export interface ImagePart {
  mime: string;
  base64: string;
}

export class AiError extends Error {}

async function postJson(url: string, headers: Record<string, string>, body: unknown, timeoutMs = 45_000): Promise<unknown> {
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), timeoutMs);
  let res: Response;
  try {
    res = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json", ...headers }, body: JSON.stringify(body), signal: ctl.signal });
  } catch (e) {
    if ((e as Error).name === "AbortError") throw new AiError("The model took too long to answer.");
    throw new AiError("Could not reach the model. Check your connection, key and endpoint (some endpoints block browser requests).");
  } finally {
    clearTimeout(timer);
  }
  if (!res.ok) {
    let msg = "";
    try {
      const j = (await res.json()) as { error?: { message?: string } };
      msg = j.error?.message ?? "";
    } catch {
      /* ignore */
    }
    if (res.status === 401 || res.status === 403) throw new AiError(`The provider rejected the key (${res.status}). ${msg}`.trim());
    if (res.status === 429) throw new AiError("The provider says you are out of quota or going too fast (429).");
    throw new AiError(`The provider returned an error (${res.status}). ${msg}`.trim());
  }
  return res.json();
}

/** One round trip. `image` is only used for the handwriting scan. */
export async function complete(
  s: AiSettings,
  system: string,
  messages: ChatMessage[],
  image?: ImagePart,
): Promise<string> {
  if (!isConfigured(s)) throw new AiError("Add an API key in the AI settings first.");
  if (s.provider === "gemini") {
    const url = `https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(s.geminiModel.trim())}:generateContent`;
    const contents = messages.map((m, i) => {
      const parts: unknown[] = [{ text: m.text }];
      if (image && m.role === "user" && i === messages.length - 1) parts.push({ inlineData: { mimeType: image.mime, data: image.base64 } });
      return { role: m.role === "user" ? "user" : "model", parts };
    });
    const j = (await postJson(
      url,
      { "x-goog-api-key": s.geminiKey.trim() },
      { systemInstruction: { parts: [{ text: system }] }, contents, generationConfig: { temperature: 0.4, maxOutputTokens: 600 } },
    )) as { candidates?: { content?: { parts?: { text?: string }[] } }[] };
    const text = j.candidates?.[0]?.content?.parts?.map((p) => p.text ?? "").join("").trim();
    if (!text) throw new AiError("The model sent an empty reply.");
    return text;
  }
  const base = s.openaiBase.trim().replace(/\/+$/, "");
  const msgs: unknown[] = [{ role: "system", content: system }];
  messages.forEach((m, i) => {
    if (image && m.role === "user" && i === messages.length - 1) {
      msgs.push({
        role: "user",
        content: [
          { type: "text", text: m.text },
          { type: "image_url", image_url: { url: `data:${image.mime};base64,${image.base64}` } },
        ],
      });
    } else msgs.push({ role: m.role, content: m.text });
  });
  const j = (await postJson(
    `${base}/chat/completions`,
    { Authorization: `Bearer ${s.openaiKey.trim()}` },
    { model: s.openaiModel.trim(), messages: msgs, temperature: 0.4, max_tokens: 600 },
  )) as { choices?: { message?: { content?: string } }[] };
  const text = j.choices?.[0]?.message?.content?.trim();
  if (!text) throw new AiError("The model sent an empty reply.");
  return text;
}
