import { expect, test } from "@playwright/test";
import { background, checkAndShow, engineReady, headline, inputs, patchEngine, rows, settled, share, SLOW, typeOwn } from "./helpers";

test("a derivative: preview, guess, reveal, hints, fix and check again", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("./");
  await typeOwn(page, "deriv-chain-02", ["cos(3x^2) * d/dx(3x^2)", "cos(3x^2) * 3x", "3x cos(3x^2)"]);
  await engineReady(page);
  await expect(page.getByTestId("line-preview").nth(1).locator(".katex")).toBeVisible();
  await page.getByTestId("check-button").click();

  await expect(headline(page)).toHaveText("Which line is wrong?", SLOW);
  await expect(page.getByTestId("diagnosis-label")).toHaveCount(0);
  await expect(page.getByTestId("given-row")).toContainText("given");
  await expect(rows(page)).toHaveCount(3);
  await rows(page).nth(0).click();
  await expect(headline(page)).toHaveText("Line 1 holds.");
  await rows(page).nth(1).click();
  await settled(page);
  await expect(headline(page)).toHaveText("Line 2 slipped.");
  await expect(page.getByTestId("results")).toHaveAttribute("data-final-status", "incorrect");
  await expect(page.getByTestId("diagnosis-label")).toHaveText("Derivative of a power");
  await expect(page.getByTestId("value")).toHaveText(["", "holds", "slipped", "not checked"]);
  expect(await background(page, 1)).not.toBe(await background(page, 0));

  await page.getByTestId("more-hint").click();
  const first = await page.getByTestId("hint-text").innerText();
  await expect(page.getByTestId("more-hint")).toBeEnabled({ timeout: 5000 });
  await page.getByTestId("more-hint").click();
  await expect(page.getByTestId("hint-text")).toContainText("Hint 2 of 3");
  expect(await page.getByTestId("hint-text").innerText()).not.toBe(first);
  await expect(page.getByTestId("hint-text")).not.toContainText("6x cos");

  await page.getByRole("button", { name: "Fix line 2" }).click();
  await expect(inputs(page).nth(1)).toBeFocused();
  await expect(rows(page).nth(1)).toHaveAttribute("data-line-kind", "wrong");
  await inputs(page).nth(1).fill("cos(3x^2) * 6x");
  await expect(rows(page).nth(1)).toHaveAttribute("data-line-kind", "idle");
  await inputs(page).nth(2).fill("6x cos(3x^2)");
  await page.getByTestId("check-button").click();
  await expect(headline(page)).toHaveText("All of it holds.", SLOW);
  await expect(page.getByTestId("success-card")).toContainText("derivative of a power");
  await expect(page.getByTestId("next-problem")).toBeVisible();
  expect(errors).toEqual([]);
});

test("an integral that was not divided by the rate", async ({ page }) => {
  await page.goto("./");
  await typeOwn(page, "int-exp-01", ["4e^(3x) + C"]);
  await checkAndShow(page);
  await expect(headline(page)).toHaveText("Line 1 slipped.");
  await expect(page.getByTestId("diagnosis-label")).toHaveText("Going back from a derivative");
  await expect(page.getByTestId("given-row").locator(".katex")).toContainText("∫");
  await expect(page.getByTestId("proof")).toContainText("Try x = -1");
});

test("an equation that loses a solution", async ({ page }) => {
  await page.goto("./");
  await typeOwn(page, "eq-quad-02", ["x^2 = 5x", "x = 5"]);
  await checkAndShow(page);
  await expect(headline(page)).toHaveText("Line 2 slipped.");
  await expect(page.getByTestId("diagnosis-label")).toHaveText("An answer went missing");
  await expect(rows(page).nth(1)).toContainText("not so");
});

test("when the checker cannot name the cause it says so, and the journal stays empty", async ({ page }) => {
  await page.goto("./");
  await typeOwn(page, "alg-expand-01", ["x^2 + 1"]);
  await checkAndShow(page);
  await expect(headline(page)).toHaveText("Line 1 slipped.");
  await expect(page.getByTestId("diagnosis-label")).toHaveText("This line does not follow");
  await expect(page.getByTestId("live-region")).toHaveText(/^Line 1 looks wrong\s*$/);
  await expect(page.getByRole("button", { name: "Say it in your own words" })).toHaveCount(0);
  await page.getByTestId("more-hint").click();
  await expect(page.getByTestId("hint-text").locator(".katex").first()).toBeVisible();
  await page.getByRole("button", { name: /^Journal/ }).click();
  await expect(page.getByTestId("journal-list")).toHaveCount(0);
});

test("correct work is one unbroken field and is never asked about", async ({ page }) => {
  await page.goto("./");
  await typeOwn(page, "alg-simplify-05", ["3x + 6 - 2(x - 1)", "3x + 6 - 2x + 2", "x + 8"]);
  await page.getByTestId("check-button").click();
  await expect(headline(page)).toHaveText("All of it holds.", SLOW);
  await settled(page);
  await expect(page.getByRole("button", { name: "Show me" })).toHaveCount(0);
  const colours = await Promise.all([0, 1, 2].map((i) => background(page, i)));
  expect(new Set(colours).size).toBe(1);
  await expect(page.getByTestId("value")).toHaveText(["10", "10", "10", "10"]);
  await expect(page.locator('[data-sign="ne"]')).toHaveCount(0);
  await expect(page.getByRole("slider", { name: "Value of x" })).toBeVisible();
});

test("unfinished work is called unfinished", async ({ page }) => {
  await page.goto("./");
  await typeOwn(page, "deriv-chain-02", ["cos(3x^2) * d/dx(3x^2)"]);
  await checkAndShow(page);
  await expect(headline(page)).toHaveText("Right so far.");
  await expect(page.getByTestId("incomplete-card")).toBeVisible();
});

test("a custom problem of your own", async ({ page }) => {
  await page.goto("./");
  await page.getByRole("button", { name: "Check your own work" }).click();
  await page.getByRole("button", { name: "Type your own problem" }).click();
  const sheet = page.getByRole("dialog", { name: "Choose a problem" });
  await sheet.getByLabel("What should be done?").selectOption("expand");
  await sheet.getByLabel("Expression").fill("(x+1)^2");
  await sheet.getByRole("button", { name: "Use this problem" }).click();
  await expect(page.getByTestId("prompt-text").locator(".sr-only")).toHaveText("Expand: (x+1)^2");
  await inputs(page).first().fill("x^2 + 1");
  await checkAndShow(page);
  await expect(headline(page)).toHaveText("Line 1 slipped.");
});

test("a check asked for while the checker loads is kept and run", async ({ page }) => {
  await page.context().route("**/cdn.jsdelivr.net/**", async (r) => {
    await new Promise((done) => setTimeout(done, 1500));
    await r.continue();
  });
  await page.goto("./");
  await typeOwn(page, "alg-simplify-05", ["3x + 6 - 2x - 2"]);
  await expect(page.getByTestId("engine-loading")).toContainText("Loading the checker");
  await page.getByTestId("check-button").click();
  await expect(page.getByTestId("engine-loading")).toContainText("then checking");
  await expect(headline(page)).toHaveText("Line 1 slipped.", SLOW);
});

test("if the checker cannot load, typing still works and Try again recovers", async ({ page, context }) => {
  await context.route("**/cdn.jsdelivr.net/**", (r) => r.abort());
  await page.goto("./");
  await page.getByRole("button", { name: "Check your own work" }).click();
  await expect(page.getByTestId("engine-loading")).toContainText("Could not load", { timeout: 30_000 });
  await expect(page.getByTestId("check-button")).toBeDisabled();
  await inputs(page).first().fill("2x");
  await context.unroute("**/cdn.jsdelivr.net/**");
  await page.getByTestId("engine-retry").click();
  await engineReady(page);
  await expect(page.getByTestId("check-button")).toBeEnabled();
});

test("empty lines get a nudge, an unreadable one gets the syntax guide", async ({ page }) => {
  await page.goto("./");
  await page.getByRole("button", { name: "Check your own work" }).click();
  await engineReady(page);
  await page.getByTestId("check-button").click();
  await expect(page.getByTestId("nudge")).toContainText("Write at least one line");
  await inputs(page).first().fill("sin(");
  await page.getByTestId("check-button").click();
  await expect(page.getByTestId("unparseable-card")).toContainText("I can't read line 1");
  await expect(rows(page).first()).toHaveAttribute("data-line-kind", "unparseable");
  await page.getByRole("button", { name: "Open the syntax guide" }).click();
  await expect(page.getByRole("region", { name: "Syntax cheat sheet" })).toBeFocused();
});

test("the keyboard adds, reorders, removes and checks", async ({ page }) => {
  await page.goto("./");
  await page.getByRole("button", { name: "Check your own work" }).click();
  await engineReady(page);
  await inputs(page).nth(0).fill("2x");
  await inputs(page).nth(0).press("Enter");
  await expect(inputs(page)).toHaveCount(4);
  await expect(inputs(page).nth(1)).toBeFocused();
  await page.keyboard.type("3x");
  await page.keyboard.press("Alt+ArrowUp");
  await expect(inputs(page).nth(0)).toHaveValue("3x");
  await inputs(page).nth(1).fill("");
  await inputs(page).nth(1).press("Backspace");
  await expect(inputs(page)).toHaveCount(3);
  await inputs(page).nth(0).press("Control+Enter");
  await expect(page.locator(".rows[data-phase]")).toBeVisible(SLOW);
});

test("math keys insert at the caret and pasted symbols are converted", async ({ page }) => {
  await page.goto("./");
  await page.getByRole("button", { name: "Check your own work" }).click();
  const input = inputs(page).first();
  await input.fill("2");
  await page.getByRole("button", { name: "square root", exact: true }).click();
  await expect(input).toHaveValue("2sqrt()");
  await expect(input).toBeFocused();
  await page.waitForFunction(() => (document.activeElement as HTMLInputElement).selectionStart === 6);
  await page.keyboard.type("x");
  await expect(input).toHaveValue("2sqrt(x)");
  await input.fill("x² − 9 × 2");
  await expect(input).toHaveValue("x^2 - 9 * 2");
});

test("a power tower and a huge number come back instead of hanging the checker", async ({ page }) => {
  await page.goto(share({ t: "simplify", e: "x^x^x^x", l: ["x"] }));
  await expect(page.getByTestId("results")).toHaveAttribute("data-final-status", "incorrect", SLOW);
  await page.getByTestId("edit-lines").click();
  await inputs(page).first().fill("9^9^9");
  await page.getByTestId("check-button").click();
  await expect(page.getByTestId("unparseable-card")).toContainText(/too big/i, { timeout: 30_000 });
});

test("a late engine answer does not overwrite a new problem", async ({ page }) => {
  await patchEngine(page, "\n_real = check_solution\ndef check_solution(problem, steps, hint_level=1):\n    import time\n    end = time.time() + 1.5\n    while time.time() < end:\n        pass\n    return _real(problem, steps, hint_level)\n");
  await page.goto("./");
  await typeOwn(page, "eq-quad-02", ["x^2 = 5x", "x = 5"]);
  await engineReady(page);
  await page.getByTestId("check-button").click();
  await page.getByRole("button", { name: "Change problem" }).click();
  await page.getByTestId("problem-deriv-chain-02").click();
  await page.waitForTimeout(4000);
  await expect(page.locator(".rows[data-phase]")).toHaveCount(0);
  await expect(page.getByTestId("check-button")).toHaveText("Check");
});
