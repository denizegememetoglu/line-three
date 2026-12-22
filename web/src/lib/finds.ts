// "Find it first": how often the student picked the first wrong line unaided, or asked to be shown.
// Kept on this device only, for a classroom pilot. Nothing is sent anywhere.

export const FINDS_KEY = "linethree.finds.v1";
export const ASK_KEY = "linethree.guess";

export interface Finds {
  found: number;
  shown: number;
}

export function parseFinds(raw: string | null): Finds {
  try {
    const d = JSON.parse(raw ?? "") as Partial<Finds>;
    const n = (v: unknown) => (typeof v === "number" && Number.isInteger(v) && v >= 0 ? v : 0);
    return { found: n(d.found), shown: n(d.shown) };
  } catch {
    return { found: 0, shown: 0 };
  }
}

function read(key: string): string | null {
  try {
    return localStorage.getItem(key);
  } catch {
    return null;
  }
}

function write(key: string, value: string) {
  try {
    localStorage.setItem(key, value);
  } catch {
    /* ignore */
  }
}

export const loadFinds = () => parseFinds(read(FINDS_KEY));
export const saveFinds = (f: Finds) => write(FINDS_KEY, JSON.stringify(f));
export const loadAsk = () => read(ASK_KEY) !== "0";
export const saveAsk = (on: boolean) => write(ASK_KEY, on ? "1" : "0");
