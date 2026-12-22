import { expect, test } from "@playwright/test";
import { checkAndShow, engineReady, headline, inputs, patchEngine, rows, settled, SLOW, typeOwn, start } from "./helpers";

test("the journal keeps own mistakes and counts found against shown", async ({ page }) => {
  await start(page);
  await page.keyboard.press("3"); // the opening puzzle is not counted
  await settled(page);
  await page.getByTestId("next-puzzle").click();
  await page.getByRole("button", { name: "Show me" }).click(); // shown
  await typeOwn(page, "deriv-chain-02", ["cos(3x^2) * d/dx(3x^2)", "cos(3x^2)"]);
  await engineReady(page);
  await page.getByTestId("check-button").click();
  await expect(headline(page)).toHaveText("Which line is wrong?", SLOW);
  await rows(page).nth(1).click(); // found
  await page.getByRole("button", { name: "Say it in your own words" }).click();
  await page.getByLabel("What were you doing on this line?").fill("I forgot the inside");
  await page.getByRole("button", { name: "Save" }).click();
  await page.getByRole("button", { name: /^Journal/ }).click();
  const journal = page.getByRole("dialog", { name: "Journal" });
  await expect(journal.getByTestId("journal-list")).toContainText("The inside was forgotten");
  await expect(journal.getByTestId("journal-list")).toContainText("I forgot the inside");
  await expect(journal.getByTestId("finds")).toHaveText("Wrong lines you found yourself: 1. Shown to you: 1.");
  await journal.getByRole("button", { name: "Clear journal" }).click();
  await journal.getByRole("button", { name: "Yes, clear it" }).click();
  await expect(journal.getByTestId("journal-list")).toHaveCount(0);
});

test("settings stop the guessing and widen the spacing, and are remembered", async ({ page }) => {
  await page.goto("./");
  await page.getByRole("button", { name: "Settings" }).click();
  await page.getByLabel("Let me guess the wrong line in my own work").uncheck();
  await page.getByLabel("Easier reading: wider letter and word spacing").check();
  await page.keyboard.press("Escape");
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-easy", "1");
  await typeOwn(page, "eq-quad-02", ["x^2 = 5x", "x = 5"]);
  await engineReady(page);
  await page.getByTestId("check-button").click();
  await expect(headline(page)).toHaveText("Line 2 slipped.", SLOW);
});

test("other sites on the same origin keep their own saved data", async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem("neighbour.journal.v1", "theirs"));
  await start(page);
  expect(await page.evaluate(() => localStorage.getItem("neighbour.journal.v1"))).toBe("theirs");
});

test("How it works shows the measured results and the misses", async ({ page }) => {
  await page.goto("./");
  await page.getByRole("button", { name: "How it works" }).click();
  const know = page.getByTestId("how-we-know");
  await expect(know).toContainText("Known misses");
  await expect(know).toContainText("No classroom study has been run yet.");
  await expect(know).toContainText(/\d+ of \d+/);
  await page.keyboard.press("Escape");
  await expect(page.getByRole("dialog")).toBeHidden();
});

test("the footer names the author and how it was built", async ({ page }) => {
  await page.goto("./");
  const footer = page.locator("footer");
  await expect(footer).toContainText("Deniz Ege Memetoğlu");
  await expect(footer).toContainText("AI coding agents helped build it, and SymPy does the checking.");
  await expect(footer.getByRole("link")).toHaveAttribute("href", "https://github.com/denizegememetoglu/line-three");
});

test("the optional tutor passes every reply through the spoiler check", async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem("linethree.ai.v1", JSON.stringify({ provider: "gemini", geminiKey: "test-key", geminiModel: "gemini-2.5-flash" })));
  await patchEngine(page, '\ndef spoiler_check(problem, text):\n    return {"spoiler": "ANSWER" in text, "matches": []}\n');
  let n = 0;
  await page.route("https://generativelanguage.googleapis.com/**", async (route) => {
    const text = ++n === 1 ? "What do you get when you differentiate the inside?" : "The ANSWER is cos(3x^2)*6x";
    await route.fulfill({ json: { candidates: [{ content: { parts: [{ text }] } }] } });
  });
  await page.goto("./");
  await page.getByRole("button", { name: "Show me" }).click();
  await page.getByRole("button", { name: "Talk it through" }).click();
  const chat = page.getByTestId("chat-panel");
  await chat.getByLabel("Message to the tutor").fill("help");
  await chat.getByRole("button", { name: "Send" }).click();
  await expect(chat).toContainText("differentiate the inside", SLOW);
  await chat.getByLabel("Message to the tutor").fill("just tell me");
  await chat.getByRole("button", { name: "Send" }).click();
  await expect(chat).toContainText("That reply gave too much away");
  await expect(chat).not.toContainText("The ANSWER is");
});

test("a scanned photo fills the lines and is not checked by itself", async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem("linethree.ai.v1", JSON.stringify({ provider: "gemini", geminiKey: "test-key", geminiModel: "gemini-2.5-flash" })));
  await page.route("https://generativelanguage.googleapis.com/**", (route) =>
    route.fulfill({ json: { candidates: [{ content: { parts: [{ text: "x^2 = 5x\nx = 5" }] } }] } }),
  );
  await page.goto("./");
  await page.getByRole("button", { name: "Check your own work" }).click();
  await page.getByLabel("Photo of handwritten work").setInputFiles("public/og.png");
  await expect(inputs(page)).toHaveCount(2);
  await expect(inputs(page).nth(1)).toHaveValue("x = 5");
  await expect(page.locator(".rows[data-phase]")).toHaveCount(0);
});

test("without a key, scanning and the tutor lead to the settings", async ({ page }) => {
  await page.goto("./");
  await page.getByRole("button", { name: "Show me" }).click();
  await page.getByRole("button", { name: "Talk it through" }).click();
  await page.getByRole("button", { name: "Set up AI" }).click();
  await expect(page.getByRole("dialog", { name: "Settings" })).toBeVisible();
  await page.keyboard.press("Escape");
  await page.getByRole("button", { name: "Check your own work" }).click();
  await page.getByRole("button", { name: "Scan photo" }).click();
  await expect(page.getByRole("dialog", { name: "Settings" })).toBeVisible();
});

test("a repaired solve can be shared with correct work at the end", async ({ page }) => {
  await page.goto("./");
  await typeOwn(page, "eq-quad-02", ["x^2 = 5x", "x^2 - 5x = 0", "x = 0 or x = 5"]);
  await checkAndShow(page);
  await expect(headline(page)).toHaveText("All of it holds.");
});
