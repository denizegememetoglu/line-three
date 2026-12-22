import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import type { CheckResult, DemoCase, EngineInfo, Problem } from "./engine/types";
import { loadSettings, type AiSettings } from "./ai/provider";
import { ChatPanel } from "./components/ChatPanel";
import { Drawer } from "./components/Drawer";
import { Footer } from "./components/Footer";
import { HowItWorks } from "./components/HowItWorks";
import { JournalDialog } from "./components/JournalDialog";
import { BLANK, OwnView, type Load } from "./components/OwnView";
import { ProblemSheet } from "./components/ProblemSheet";
import { PuzzleView } from "./components/PuzzleView";
import type { Nav } from "./components/Screen";
import { SettingsDialog } from "./components/SettingsDialog";
import fallback from "./data/fallback-problems.json";
import { loadDemoCases, loadProblems } from "./lib/data";
import { getEngine } from "./lib/engine";
import { loadAsk, loadFinds, saveAsk, saveFinds } from "./lib/finds";
import { useEngineProgress } from "./lib/hooks";
import {
  addNote,
  dueEntries,
  emptyJournal,
  isJournaled,
  loadJournal,
  loadSolved,
  markRepaired,
  markTransfer,
  nextProblem,
  recordMistake,
  saveJournal,
  saveSolved,
  suggestProblem,
  type Journal,
} from "./lib/journal";
import { PUZZLE_IDS, puzzleIndex, type Puzzle } from "./lib/puzzles";
import { decodeAttempt, shareUrl, SHARE_PREFIX } from "./lib/share";
import { NAMED_CONFIDENCE } from "./lib/view";

// A share link opens on the attempt it carries; any other visit opens on the first puzzle.
const sharedHash = location.hash.replace(/^#/, "").startsWith(SHARE_PREFIX) ? location.hash : null;
const DEFAULT_PROBLEM = "deriv-chain-02";
const bundled = fallback as Problem[];

function readEasy() {
  try {
    return localStorage.getItem("linethree.easy") === "1";
  } catch {
    return false;
  }
}

async function copyText(text: string): Promise<boolean> {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    const ta = document.createElement("textarea");
    ta.value = text;
    ta.setAttribute("readonly", "");
    ta.style.position = "fixed";
    ta.style.opacity = "0";
    document.body.appendChild(ta);
    ta.select();
    let ok = false;
    try {
      ok = document.execCommand("copy");
    } catch {
      ok = false;
    }
    ta.remove();
    return ok;
  }
}

export function App() {
  const progress = useEngineProgress();
  const ready = progress.stage === "ready";

  const [view, setView] = useState<"puzzle" | "own">(sharedHash ? "own" : "puzzle");
  const [puzzle, setPuzzle] = useState(0);
  const [problems, setProblems] = useState<Problem[]>(bundled);
  const [fromFallback, setFromFallback] = useState(true);
  const [demos, setDemos] = useState<DemoCase[]>([]);
  const [problem, setProblem] = useState<Problem>(bundled.find((p) => p.id === DEFAULT_PROBLEM) ?? bundled[0]!);
  const [load, setLoad] = useState<Load>({ nonce: 0, lines: BLANK, autoCheck: false });
  const [info, setInfo] = useState<EngineInfo | null>(null);
  const [live, setLive] = useState("");
  const [sheet, setSheet] = useState(false);
  const [tab, setTab] = useState<"bank" | "custom">("bank");
  const [howOpen, setHowOpen] = useState(false);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [journalOpen, setJournalOpen] = useState(false);
  const [chat, setChat] = useState<{ problem: Problem; lines: string[]; result: CheckResult } | null>(null);
  const [copied, setCopied] = useState<"idle" | "ok" | "fail">("idle");
  const [ai, setAi] = useState<AiSettings>(() => loadSettings());
  const [ask, setAsk] = useState(loadAsk);
  const [easy, setEasy] = useState(readEasy);
  const [journal, setJournal] = useState<Journal>(() => loadJournal());
  const [solved, setSolved] = useState<Set<string>>(() => loadSolved());
  const [finds, setFinds] = useState(loadFinds);
  const counted = useRef(new Set<string>());
  // per attempt, for the journal: the slips seen, and whether a success was already counted
  const attempt = useRef({ seen: new Map<string, string>(), credited: false });
  const pendingHash = useRef(sharedHash);
  const liveToggle = useRef(false);

  const open = useCallback((p: Problem, lines: string[] = BLANK, autoCheck = false) => {
    attempt.current = { seen: new Map(), credited: false };
    setProblem(p);
    setLoad((l) => ({ nonce: l.nonce + 1, lines, autoCheck }));
    setView("own");
    window.scrollTo({ top: 0 });
  }, []);

  useEffect(() => {
    let alive = true;
    void loadProblems().then(({ problems: ps, fromFallback: fb }) => {
      if (!alive) return;
      setProblems(ps);
      setFromFallback(fb);
      if (pendingHash.current) {
        const shared = decodeAttempt(pendingHash.current, ps);
        pendingHash.current = null;
        history.replaceState(null, "", location.pathname + location.search);
        if (shared) open(shared.problem, shared.lines, true);
        else setView("puzzle"); // a broken link is an ordinary visit
      } else setProblem((now) => ps.find((p) => p.id === now.id) ?? now);
    });
    void loadDemoCases().then((d) => alive && setDemos(d));
    return () => {
      alive = false;
    };
  }, [open]);

  useEffect(() => {
    if (ready) void getEngine().info().then(setInfo).catch(() => undefined);
  }, [ready]);

  useEffect(() => {
    if (easy) document.documentElement.dataset.easy = "1";
    else delete document.documentElement.dataset.easy;
    try {
      localStorage.setItem("linethree.easy", easy ? "1" : "0");
    } catch {
      /* ignore */
    }
  }, [easy]);

  const announce = useCallback((msg: string) => {
    liveToggle.current = !liveToggle.current;
    setLive(msg + (liveToggle.current ? "" : " "));
  }, []);

  const updateJournal = useCallback((fn: (j: Journal) => Journal) => {
    setJournal((prev) => {
      const next = fn(prev);
      if (next !== prev) saveJournal(next);
      return next;
    });
  }, []);

  /** Journal bookkeeping once a verdict is on screen. Returns the slips repaired in this attempt. */
  const record = useCallback(
    (p: Problem, result: CheckResult): string[] => {
      const now = Date.now();
      const { seen } = attempt.current;
      const d = result.diagnosis;
      if (result.final_status === "incorrect" && d && d.confidence >= NAMED_CONFIDENCE && isJournaled(d.type) && !seen.has(d.type)) {
        seen.set(d.type, d.label);
        updateJournal((j) => recordMistake(j, d.type, d.label, p, now));
      }
      if (result.final_status !== "correct") return [];
      if (!attempt.current.credited) {
        attempt.current.credited = true;
        updateJournal((j) => {
          let n = j;
          for (const t of seen.keys()) n = markRepaired(n, t);
          for (const t of Object.keys(j.entries)) if (!seen.has(t)) n = markTransfer(n, t, p, now);
          return n;
        });
        if (p.id !== "custom") {
          setSolved((prev) => {
            const next = new Set(prev).add(p.id);
            saveSolved(next);
            return next;
          });
        }
      }
      return [...seen.values()];
    },
    [updateJournal],
  );

  const count = useCallback((key: string, found: boolean) => {
    if (counted.current.has(key)) return;
    counted.current.add(key);
    setFinds((f) => {
      const next = found ? { ...f, found: f.found + 1 } : { ...f, shown: f.shown + 1 };
      saveFinds(next);
      return next;
    });
  }, []);

  const toggleAsk = (on: boolean) => {
    saveAsk(on);
    setAsk(on);
  };

  const copy = useCallback(
    async (p: Problem, lines: string[]) => {
      const ok = await copyText(shareUrl(p, lines));
      setCopied(ok ? "ok" : "fail");
      announce(ok ? "Link copied to the clipboard." : "Could not copy the link.");
      window.setTimeout(() => setCopied("idle"), 2500);
    },
    [announce],
  );

  const practise = useMemo(() => demos.filter((d) => PUZZLE_IDS.has(d.id) && problems.some((p) => p.id === d.problem_id)), [demos, problems]);

  const now = Date.now();
  const due = dueEntries(journal, now);
  const dueFirst = due[0];
  const similar = dueFirst ? suggestProblem(dueFirst, problems, solved, problem.id) : null;
  const following = nextProblem(problem, problems, solved);

  const nav: Nav = {
    view,
    due: due.length,
    onSwitch: () => {
      setView((v) => (v === "puzzle" ? "own" : "puzzle"));
      window.scrollTo({ top: 0 });
    },
    onJournal: () => setJournalOpen(true),
    onHow: () => setHowOpen(true),
    onSettings: () => setSettingsOpen(true),
  };
  const copyLabel = copied === "ok" ? "Link copied" : copied === "fail" ? "Copy failed" : "Copy link";
  const talk = (p: Problem, lines: string[], result: CheckResult) => setChat({ problem: p, lines, result });

  return (
    <>
      <a className="skip" href="#main">
        Skip to the lines
      </a>
      {view === "puzzle" && (
        <PuzzleView
          nav={nav}
          index={puzzle}
          onNext={() => {
            setPuzzle((k) => k + 1);
            window.scrollTo({ top: 0 });
          }}
          announce={announce}
          onFound={(p: Puzzle, found) => p.id !== "opening" && count(p.id, found)}
          ready={ready}
          onTalk={talk}
          onCopy={(p, lines) => void copy(p, lines)}
          copyLabel={copyLabel}
        />
      )}
      <OwnView
        nav={nav}
        active={view === "own"}
        problem={problem}
        load={load}
        ready={ready}
        stage={progress.stage}
        stageText={progress.text}
        ask={ask}
        onAskOff={() => toggleAsk(false)}
        announce={announce}
        record={record}
        onReflect={(type, text) => updateJournal((j) => addNote(j, type, text))}
        onFound={(p, texts, found) => count(`${p.id}\n${texts.join("\n")}`, found)}
        suggestion={similar && dueFirst ? { label: dueFirst.label, title: similar.title, open: () => open(similar) } : null}
        next={following ? () => open(following) : null}
        onChangeProblem={(t) => {
          setTab(t);
          setSheet(true);
        }}
        ai={ai}
        onOpenSettings={() => setSettingsOpen(true)}
        onTalk={talk}
        onCopy={(p, lines) => void copy(p, lines)}
        copyLabel={copyLabel}
      />
      <Footer />
      <div aria-live="polite" role="status" className="sr-only-live" data-testid="live-region">
        {live}
      </div>

      <ProblemSheet
        open={sheet}
        onClose={() => setSheet(false)}
        problems={problems}
        selectedId={problem.id}
        solved={solved}
        onSelect={(p) => {
          setSheet(false);
          open(p);
        }}
        onCustom={(p) => {
          setSheet(false);
          open(p);
        }}
        mode={tab}
        onMode={setTab}
        ready={ready}
        fromFallback={fromFallback}
        demos={practise}
        onDemo={(d) => {
          setPuzzle(puzzleIndex(d.id)!);
          setView("puzzle");
          window.scrollTo({ top: 0 });
        }}
      />
      <Drawer open={!!chat} onClose={() => setChat(null)} title="Talk it through">
        {chat && (
          <ChatPanel
            settings={ai}
            problem={chat.problem}
            lines={chat.lines}
            result={chat.result}
            onOpenSettings={() => {
              setChat(null);
              setSettingsOpen(true);
            }}
          />
        )}
      </Drawer>
      <JournalDialog
        finds={finds}
        open={journalOpen}
        onClose={() => setJournalOpen(false)}
        journal={journal}
        now={now}
        bank={problems}
        solved={solved}
        currentId={problem.id}
        onPractice={(p) => open(p)}
        onClear={() => {
          const e = emptyJournal();
          setJournal(e);
          saveJournal(e);
        }}
      />
      <HowItWorks open={howOpen} onClose={() => setHowOpen(false)} info={info} />
      <SettingsDialog
        open={settingsOpen}
        settings={ai}
        onClose={() => setSettingsOpen(false)}
        onSave={setAi}
        ask={ask}
        onAsk={toggleAsk}
        easy={easy}
        onEasy={setEasy}
      />
    </>
  );
}
