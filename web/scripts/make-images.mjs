// The social card (public/og.png) and the Devpost cover (docs/redesign/cover.png), taken from a running build.
// The card shows the opening puzzle before the reveal; the cover shows the reveal of a different puzzle.
// Usage: node scripts/make-images.mjs <url>
import { chromium } from "@playwright/test";
import { fileURLToPath } from "node:url";

const url = process.argv[2];
const path = (rel) => fileURLToPath(new URL(rel, import.meta.url));
const browser = await chromium.launch({ channel: "chrome" });

async function shot(width, height, css, act, file) {
  const page = await browser.newPage({ viewport: { width, height }, reducedMotion: "reduce" });
  await page.goto(url);
  await page.locator(".rows .katex").first().waitFor();
  await act(page);
  await page.addStyleTag({ content: css });
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(400);
  await page.screenshot({ path: file });
  await page.close();
}

await shot(1200, 630, ".bar nav, .dock, .foot { display: none } .screen { height: 100vh; min-height: 0 } .row-item { min-height: 0 }", async () => {}, path("../public/og.png"));

await shot(
  1500,
  1000,
  ".bar nav, .foot, .say-actions, .dock-actions { display: none } .say p { font-size: 25px; line-height: 1.35; text-wrap: balance }",
  async (page) => {
    // the fourth puzzle: a bracket only partly multiplied, with numbers
    for (let i = 0; i < 3; i++) await page.getByRole("button", { name: "Skip" }).click();
    await page.getByRole("button", { name: "Show me" }).click();
    await page.locator(".rows[data-settled]").waitFor();
  },
  path("../../docs/redesign/cover.png"),
);

await browser.close();
