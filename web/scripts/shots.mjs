// Screenshots of the main states of a running build.
// Usage: node scripts/shots.mjs <url> <outDir> [WxH,...] [state,...]
import { chromium } from "@playwright/test";
import { mkdirSync } from "node:fs";

const [url, out, sizes = "390x844,1024x768,1440x900,1920x1080", only] = process.argv.slice(2);
mkdirSync(out, { recursive: true });
const errors = [];

async function own(page, id, lines) {
  await page.getByRole("button", { name: "Check your own work" }).click();
  await page.getByRole("button", { name: "Change problem" }).click();
  await page.getByTestId(`problem-${id}`).click();
  for (let i = 0; i < lines.length; i++) await page.getByTestId("line-input").nth(i).fill(lines[i]);
}
const ready = (page) => page.waitForSelector('[data-testid="engine-loading"]', { state: "detached", timeout: 150_000 });
const settled = (page) => page.waitForSelector(".rows[data-settled]", { timeout: 150_000 });
async function checkAndShow(page) {
  await page.getByTestId("check-button").click();
  await page.locator(".rows[data-phase]").waitFor({ timeout: 150_000 });
  const show = page.getByRole("button", { name: "Show me" });
  if (await show.isVisible()) await show.click();
  await settled(page);
}
const CHAIN = ["cos(3x^2) * d/dx(3x^2)", "cos(3x^2) * 3x", "3x cos(3x^2)"];

const STATES = {
  first: async () => {},
  miss: async (p) => p.keyboard.press("1"),
  reveal: async (p) => {
    await p.keyboard.press("3");
    await settled(p);
  },
  hint: async (p) => {
    await p.keyboard.press("3");
    await settled(p);
    await p.getByTestId("more-hint").click();
    await p.waitForTimeout(2100);
    await p.getByTestId("more-hint").click();
  },
  "puzzle-flat": async (p) => p.getByRole("button", { name: "Skip" }).click(),
  "puzzle-flat-right": async (p) => {
    await p.getByRole("button", { name: "Skip" }).click();
    await p.getByRole("button", { name: "Show me" }).click();
    await settled(p);
  },
  own: async (p) => {
    await p.getByRole("button", { name: "Check your own work" }).click();
    await ready(p);
  },
  typed: async (p) => {
    await own(p, "deriv-chain-02", CHAIN);
    await ready(p);
    await p.waitForTimeout(900);
  },
  guess: async (p) => {
    await own(p, "deriv-chain-02", CHAIN);
    await p.getByTestId("check-button").click();
    await p.getByRole("button", { name: "Show me" }).waitFor({ timeout: 150_000 });
  },
  calculus: async (p) => {
    await own(p, "deriv-chain-02", CHAIN);
    await checkAndShow(p);
  },
  fix: async (p) => {
    await own(p, "deriv-chain-02", CHAIN);
    await checkAndShow(p);
    await p.getByTestId("edit-lines").click();
  },
  correct: async (p) => {
    await own(p, "alg-simplify-05", ["3x + 6 - 2(x - 1)", "3x + 6 - 2x + 2", "x + 8"]);
    await checkAndShow(p);
  },
  "lost-solution": async (p) => {
    await own(p, "eq-quad-02", ["x^2 = 5x", "x = 5"]);
    await checkAndShow(p);
  },
  integral: async (p) => {
    await own(p, "int-exp-01", ["4e^(3x) + C"]);
    await checkAndShow(p);
  },
  unparseable: async (p) => {
    await own(p, "deriv-chain-02", ["cos(3x^2) * 6x", "sin("]);
    await p.getByTestId("check-button").click();
    await p.getByTestId("unparseable-card").waitFor({ timeout: 150_000 });
  },
  how: async (p) => p.getByRole("button", { name: "How it works" }).click(),
  settings: async (p) => p.getByRole("button", { name: "Settings" }).click(),
  journal: async (p) => p.getByRole("button", { name: /^Journal/ }).click(),
  picker: async (p) => {
    await p.getByRole("button", { name: "Check your own work" }).click();
    await p.getByRole("button", { name: "Change problem" }).click();
  },
};

const browser = await chromium.launch({ channel: "chrome" });
for (const size of sizes.split(",")) {
  const [width, height] = size.split("x").map(Number);
  // one context per size, so Python and SymPy are downloaded once
  const context = await browser.newContext({ viewport: { width, height }, hasTouch: width < 700, isMobile: width < 700 });
  await context.addInitScript(() => localStorage.clear());
  for (const [name, act] of Object.entries(STATES)) {
    if (only && !only.split(",").includes(name)) continue;
    const page = await context.newPage();
    page.on("pageerror", (e) => errors.push(`${name} ${size}: ${e.message}`));
    page.on("console", (m) => m.type() === "error" && errors.push(`${name} ${size}: ${m.text()}`));
    try {
      await page.goto(url);
      await page.locator(".rows").waitFor();
      await act(page);
      await page.waitForTimeout(700);
      await page.screenshot({ path: `${out}/${name}-${width}.png` });
      const size2 = await page.evaluate(() => ({ w: document.documentElement.scrollWidth - innerWidth, h: document.querySelector(".screen").offsetHeight - innerHeight }));
      if (size2.w > 0 || size2.h > 0) console.log(`${name} ${size}: overflow x ${size2.w} y ${size2.h}`);
      else console.log(`${name} ${size}`);
    } catch (e) {
      errors.push(`${name} ${size}: ${e.message.split("\n")[0]}`);
    }
    await page.close();
  }
  await context.close();
}
await browser.close();
console.log(errors.length ? errors.join("\n") : "no errors");
