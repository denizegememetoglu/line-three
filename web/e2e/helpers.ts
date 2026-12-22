import AxeBuilder from "@axe-core/playwright";
import { expect, type Page } from "@playwright/test";

export const SLOW = { timeout: 150_000 };

export const share = (o: unknown) => "./#s1=" + Buffer.from(JSON.stringify(o), "utf8").toString("base64url");

export const headline = (page: Page) => page.getByTestId("headline");
export const rows = (page: Page) => page.getByTestId("line-row");
export const inputs = (page: Page) => page.getByTestId("line-input");

/** Opens the app and waits until it is on screen, so that key presses are heard. */
export async function start(page: Page) {
  await page.goto("./");
  await expect(rows(page).first().locator(".katex")).toBeVisible();
}

export async function engineReady(page: Page) {
  await expect(page.getByTestId("engine-loading")).toHaveCount(0, SLOW);
}

/** Opens "Check your own work" on a bank problem and types the lines. */
export async function typeOwn(page: Page, id: string, lines: string[]) {
  await page.getByRole("button", { name: "Check your own work" }).click();
  await page.getByRole("button", { name: "Change problem" }).click();
  await page.getByTestId(`problem-${id}`).click();
  for (let i = 0; i < lines.length; i++) {
    if (i >= (await inputs(page).count())) await page.getByRole("button", { name: "Add line" }).click();
    await inputs(page).nth(i).fill(lines[i]!);
  }
}

/** Presses Check, skips the guess when there is one and waits for the reveal to finish. */
export async function checkAndShow(page: Page) {
  await page.getByTestId("check-button").click();
  await page.locator(".rows[data-phase]").waitFor(SLOW);
  const show = page.getByRole("button", { name: "Show me" });
  if (await show.isVisible()) await show.click();
  await settled(page);
}

export const settled = (page: Page) => page.locator(".rows[data-settled]").waitFor(SLOW);

export async function noViolations(page: Page, state: string) {
  const res = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]).analyze();
  // A row's name is its line in plain notation; WCAG 2.5.3 exempts mathematical expressions from matching the
  // typeset glyphs, which axe cannot know.
  const real = res.violations
    .map((v) => (v.id === "label-content-name-mismatch" ? { ...v, nodes: v.nodes.filter((n) => !n.html.includes('data-testid="pick-line"')) } : v))
    .filter((v) => v.nodes.length > 0);
  expect(real.map((v) => `${state} ${v.id}: ${v.nodes.map((n) => n.target.join(" ")).join(", ")}`)).toEqual([]);
}

/** Appends Python to the engine's api module as it is downloaded. */
export async function patchEngine(page: Page, python: string) {
  await page.context().route("**/engine/line_three_engine/api.py*", async (route) => {
    const res = await route.fetch();
    await route.fulfill({ response: res, body: (await res.text()) + python });
  });
}

export const background = (page: Page, i: number) => rows(page).nth(i).evaluate((el) => getComputedStyle(el).backgroundColor);
