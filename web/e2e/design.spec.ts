import { expect, test, type Page } from "@playwright/test";
import { checkAndShow, engineReady, inputs, noViolations, settled, share, SLOW, typeOwn, start } from "./helpers";

test("axe: the puzzle, the reveal and the dialogs", async ({ page }) => {
  await start(page);
  await noViolations(page, "first");
  await page.keyboard.press("1");
  await noViolations(page, "miss");
  await page.keyboard.press("3");
  await settled(page);
  await page.getByTestId("more-hint").click();
  await noViolations(page, "reveal with hint");
  for (const name of ["Journal", "How it works", "Settings", "Talk it through"]) {
    await page.getByRole("button", { name }).click();
    await expect(page.getByRole("dialog")).toBeVisible();
    await noViolations(page, name);
    await page.keyboard.press("Escape");
  }
  await page.getByTestId("next-puzzle").click();
  await page.getByRole("button", { name: "Show me" }).click();
  await settled(page);
  await noViolations(page, "flat reveal");
});

test("axe: own work from empty to verdict", async ({ page }) => {
  await page.goto("./");
  await page.getByRole("button", { name: "Check your own work" }).click();
  await engineReady(page);
  await noViolations(page, "empty editor");
  await page.getByRole("button", { name: "Change problem" }).click();
  await noViolations(page, "picker");
  await page.getByRole("tab", { name: "Write your own" }).click();
  await noViolations(page, "custom");
  await page.keyboard.press("Escape");
  await inputs(page).first().fill("cos(3x^2)");
  await page.getByTestId("check-button").click();
  await settled(page);
  await noViolations(page, "verdict");
  await page.getByTestId("edit-lines").click();
  await noViolations(page, "flagged editor");
  await page.getByRole("button", { name: "How to type math" }).click();
  await noViolations(page, "typing help");
});

test("axe: guess, correct work and an unreadable line", async ({ page }) => {
  await page.goto(share({ i: "deriv-chain-02", l: ["cos(3x^2) * d/dx(3x^2)", "cos(3x^2)"] }));
  await page.getByRole("button", { name: "Show me" }).waitFor(SLOW);
  await noViolations(page, "guess");
  await page.goto("./");
  await typeOwn(page, "alg-simplify-05", ["x + 8"]);
  await checkAndShow(page);
  await noViolations(page, "correct");
  await page.getByTestId("edit-lines").click();
  await inputs(page).first().fill("sin(");
  await page.getByTestId("check-button").click();
  await page.getByTestId("unparseable-card").waitFor(SLOW);
  await noViolations(page, "unparseable");
});

const overflow = (page: Page) => page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);

for (const [width, height] of [
  [1440, 900],
  [1920, 1080],
  [1024, 768],
] as const) {
  test(`${width}x${height}: the screen is filled edge to edge and fits without scrolling`, async ({ page }) => {
    await page.setViewportSize({ width, height });
    await start(page);
    for (const state of ["first", "revealed"]) {
      if (state === "revealed") {
        await page.keyboard.press("3");
        await settled(page);
      }
      expect(await overflow(page), state).toBeLessThanOrEqual(0);
      const screen = (await page.locator(".screen").boundingBox())!;
      expect(screen.height, state).toBeLessThanOrEqual(height + 1);
      const dock = (await page.locator(".dock").boundingBox())!;
      expect(dock.y + dock.height, state).toBeGreaterThan(height - 2);
      const rows = (await page.locator(".rows").boundingBox())!;
      expect(rows.height, state).toBeGreaterThan(height * 0.45);
      const value = (await page.getByTestId("value").first().boundingBox())!;
      expect(value.x + value.width, state).toBeGreaterThan(width * 0.75);
    }
    const size = await page.locator(".rows .m").first().evaluate((el) => parseFloat(getComputedStyle(el).fontSize));
    expect(size).toBeGreaterThanOrEqual(width * 0.035);
  });
}

test("phone: no sideways scroll, targets of 44px, long lines shrink to fit", async ({ browser }) => {
  const context = await browser.newContext({ viewport: { width: 360, height: 780 }, hasTouch: true, isMobile: true });
  const page = await context.newPage();
  const small = () =>
    page.evaluate(() =>
      [...document.querySelectorAll<HTMLElement>("button, input:not([type=file]), [role=slider]")]
        .filter((el) => el.offsetParent !== null && !el.closest("dialog:not([open])"))
        .map((el) => ({ name: el.getAttribute("aria-label") || el.textContent || el.tagName, r: el.getBoundingClientRect() }))
        .filter(({ r }) => r.width > 2 && (r.height < 43.5 || r.width < 43.5))
        .map(({ name, r }) => `${name} ${Math.round(r.width)}x${Math.round(r.height)}`),
    );
  await page.goto("./");
  expect(await overflow(page)).toBeLessThanOrEqual(0);
  expect(await small()).toEqual([]);
  await page.getByRole("button", { name: "Show me" }).click();
  await settled(page);
  expect(await overflow(page)).toBeLessThanOrEqual(0);
  expect(await small()).toEqual([]);
  await typeOwn(page, "deriv-quotient-01", ["(x d/dx(x^2 + 1) - d/dx(x)(x^2 + 1))/(x^2 + 1)^2"]);
  await engineReady(page);
  expect(await overflow(page)).toBeLessThanOrEqual(0);
  expect(await small()).toEqual([]);
  await checkAndShow(page);
  expect(await overflow(page)).toBeLessThanOrEqual(0);
  const fits = await page.locator(".rows .m").evaluateAll((all) => all.every((m) => m.getBoundingClientRect().width <= m.parentElement!.clientWidth + 1));
  expect(fits).toBe(true);
  await context.close();
});

test("reduced motion: the reveal is immediate", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await start(page);
  await page.keyboard.press("3");
  await expect(page.locator(".rows[data-settled]")).toBeVisible({ timeout: 300 });
});

test("every control shows where the focus is", async ({ page }) => {
  await page.goto("./");
  for (let i = 0; i < 10; i++) {
    await page.keyboard.press("Tab");
    const seen = await page.evaluate(() => {
      const el = document.activeElement as HTMLElement;
      const s = getComputedStyle(el);
      return el === document.body || s.outlineStyle !== "none" || s.boxShadow !== "none";
    });
    expect(seen, `tab ${i + 1}`).toBe(true);
  }
});
