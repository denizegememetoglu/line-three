import { useEffect, useRef, useState } from "react";
import type { CheckResult, Problem } from "../engine/types";
import { AiError, complete, isConfigured, type AiSettings, type ChatMessage } from "../ai/provider";
import { tutorSystemPrompt } from "../ai/prompts";
import { getEngine } from "../lib/engine";

interface Props {
  settings: AiSettings;
  problem: Problem;
  lines: string[];
  result: CheckResult;
  onOpenSettings: () => void;
}

const SPOILER_NOTICE = "That reply gave too much away, so here is a hint instead:";

interface Shown extends ChatMessage {
  replaced?: boolean;
}

export function ChatPanel({ settings, problem, lines, result, onOpenSettings }: Props) {
  const [msgs, setMsgs] = useState<Shown[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const endRef = useRef<HTMLDivElement>(null);

  // A fresh check means a fresh conversation.
  useEffect(() => {
    setMsgs([]);
    setError(null);
  }, [result]);
  useEffect(() => {
    endRef.current?.scrollIntoView?.({ block: "nearest" });
  }, [msgs]);

  if (!isConfigured(settings)) {
    return (
      <div className="px-5 py-3" data-testid="chat-setup">
        <p>A tutor that may not give the answer. It needs your own AI key.</p>
        <button type="button" className="btn" onClick={onOpenSettings}>
          Set up AI
        </button>
      </div>
    );
  }

  async function send() {
    const text = input.trim();
    if (!text || busy) return;
    setError(null);
    const history: Shown[] = [...msgs, { role: "user", text }];
    setMsgs(history);
    setInput("");
    setBusy(true);
    try {
      const chat: ChatMessage[] = history.filter((m) => !m.replaced).map((m) => ({ role: m.role, text: m.text }));
      const reply = await complete(settings, tutorSystemPrompt(problem, lines, result), chat);
      let flagged = false;
      try {
        flagged = (await getEngine().spoiler(problem, reply)).spoiler;
      } catch {
        flagged = true; // if we cannot verify, do not show it
      }
      if (flagged) {
        const hint = result.hint ?? "Look again at the first wrong line and ask yourself which rule you used.";
        setMsgs([...history, { role: "assistant", text: `${SPOILER_NOTICE} ${hint}`, replaced: true }]);
      } else {
        setMsgs([...history, { role: "assistant", text: reply }]);
      }
    } catch (e) {
      setError(e instanceof AiError ? e.message : "Something went wrong talking to the model.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="min-h-0 overflow-y-auto px-5 py-3" data-testid="chat-panel">
      <p className="m-0 text-fg2">Uses your key. The engine checks every reply and swaps one that gives the answer away for a hint.</p>
      <div className="mt-3 max-h-72 max-w-2xl space-y-2 overflow-y-auto" role="log" aria-label="Conversation" aria-live="polite">
        {msgs.map((m, i) => (
          <p key={i} className={`m-0 px-3 py-2 ${m.role === "user" ? "ml-8 bg-rule" : "mr-8 border-l-4 border-fg"}`}>
            <span className="sr-only">{m.role === "user" ? "You: " : "Tutor: "}</span>
            {m.text}
          </p>
        ))}
        {busy && <p className="text-base text-fg2">Tutor is thinking…</p>}
        <div ref={endRef} />
      </div>
      {error && (
        <p role="alert" className="mt-2 text-base text-warn">
          {error}
        </p>
      )}
      <form
        className="mt-3 flex max-w-2xl gap-2"
        onSubmit={(e) => {
          e.preventDefault();
          void send();
        }}
      >
        <label className="sr-only" htmlFor="chat-input">
          Message to the tutor
        </label>
        <input id="chat-input" className="field" value={input} onChange={(e) => setInput(e.target.value)} placeholder="Why is this line wrong?" autoComplete="off" />
        <button type="submit" className="btn" disabled={busy || !input.trim()}>
          Send
        </button>
      </form>
    </div>
  );
}
