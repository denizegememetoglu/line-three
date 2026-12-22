import { expect, test } from "@playwright/test";
import { background, headline, rows, settled, start } from "./helpers";

test.beforeEach(async ({ context }) => {
  // the practice set must work with no checker at all
  await context.route("**/cdn.jsdelivr.net/**", (r) => r.abort());
});

test("the opening puzzle is there at once, with nothing loading", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("./");
  await expect(headline(page)).toHaveText("Which line is wrong?");
  await expect(page.getByTestId("sub")).toHaveText("The answer is right. Pick the line that is not.");
  await expect(rows(page)).toHaveCount(4);
  await expect(rows(page).first().locator(".katex")).toBeVisible();
  await expect(page.getByRole("progressbar")).toHaveCount(0);
  await expect(page.getByRole("toolbar", { name: "Math keys" })).toHaveCount(0);
  // one unbroken field, no numbers yet, nothing marked
  const colours = await Promise.all([0, 1, 2, 3].map((i) => background(page, i)));
  expect(new Set(colours).size).toBe(1);
  await expect(page.getByTestId("value")).toHaveText(["?", "?", "?", "?"]);
  await expect(page.getByRole("slider")).toHaveCount(0);
  expect(errors).toEqual([]);
});

test("wrong picks answer with numbers, the right pick reveals the slip", async ({ page }) => {
  await page.goto("./");
  await rows(page).nth(1).click();
  await expect(headline(page)).toHaveText("Line 2 holds.");
  await expect(page.getByTestId("sub")).toContainText("it gives 10, and so does the problem");
  await expect(page.getByTestId("value")).toHaveText(["10", "10", "?", "?"]);
  await rows(page).nth(3).click();
  await expect(headline(page)).toHaveText("Look higher.");
  await rows(page).nth(2).click();
  await settled(page);
  await expect(headline(page)).toHaveText("Line 3 slipped.");
  await expect(page.getByTestId("sub")).toHaveText("You found it. The last one still lands on the right answer.");
  await expect(page.getByTestId("live-region")).toContainText("Line 3 looks wrong: a plus or minus flipped");
  await expect(page.getByTestId("value")).toHaveText(["10", "10", "6", "10"]);
  await expect(rows(page).nth(2)).toHaveAttribute("data-line-kind", "wrong");
  // the slip is carried by place, sign and number, not only by colour
  const x = async (i: number) => (await rows(page).nth(i).boundingBox())!.x;
  expect((await x(2)) - (await x(1))).toBeGreaterThan(60);
  await expect(rows(page).nth(2).locator('[data-sign="ne"]')).toHaveCount(1);
  await expect(rows(page).nth(3).locator('[data-sign="ne"]')).toHaveCount(1);
  await expect(rows(page).nth(1).locator('[data-sign="eq"]')).toHaveCount(1);
  expect(await background(page, 2)).not.toBe(await background(page, 1));
  expect(await background(page, 3)).toBe(await background(page, 1));
});

test("x sweeps with the keyboard and the pointer", async ({ page }) => {
  await page.goto("./");
  await page.getByRole("button", { name: "Show me" }).click();
  await settled(page);
  const slider = page.getByRole("slider", { name: "Value of x" });
  await expect(slider).toHaveAttribute("aria-valuenow", "2");
  const before = await background(page, 0);
  await slider.focus();
  await page.keyboard.press("End");
  await expect(slider).toHaveAttribute("aria-valuenow", "6");
  await expect(page.getByTestId("value")).toHaveText(["14", "14", "10", "14"]);
  expect(await background(page, 0)).not.toBe(before);
  const box = (await slider.boundingBox())!;
  await page.mouse.click(box.x + 8, box.y + box.height / 2);
  await expect(slider).toHaveAttribute("aria-valuenow", "-2");
  await expect(page.locator(".xlab")).toHaveText("x = -2");
});

test("hints climb one at a time and never state the answer", async ({ page }) => {
  await start(page);
  await page.keyboard.press("3");
  await settled(page);
  await expect(page.getByTestId("hint-text")).toHaveCount(0);
  const hint = page.getByTestId("more-hint");
  for (const level of [1, 2, 3]) {
    await hint.click();
    await expect(page.getByTestId("hint-text")).toContainText(`Hint ${level} of 3`);
    await expect(page.getByTestId("hint-text")).not.toContainText("x + 8");
    await expect(page.getByTestId("hint-text")).not.toContainText("`");
    if (level < 3) {
      await expect(hint).toBeDisabled();
      await expect(hint).toBeEnabled({ timeout: 5000 });
    }
  }
  // maths the engine marks is typeset, without the checker being loaded
  await expect(page.getByTestId("hint-text").locator(".katex").first()).toBeVisible();
  await expect(hint).toHaveCount(0);
  await page.getByRole("button", { name: "Again" }).click();
  await expect(headline(page)).toHaveText("Which line is wrong?");
});

test("two puzzles in a row never break on the same line, and only a right answer is called right", async ({ page }) => {
  await page.goto("./");
  let last = "";
  for (let k = 0; k < 9; k++) {
    await expect(headline(page)).toHaveText("Which line is wrong?");
    const claim = await page.getByTestId("sub").innerText();
    await page.getByRole("button", { name: "Show me" }).click();
    await settled(page);
    const title = await headline(page).innerText();
    expect(title).toMatch(/^Line \d slipped\.$/);
    expect(title, `puzzle ${k + 1}`).not.toBe(last);
    last = title;
    expect(claim.startsWith("The answer is right"), `puzzle ${k + 1}`).toBe(k === 0);
    await page.getByTestId("next-puzzle").click();
  }
});

test("problems without numbers use two colours and words", async ({ page }) => {
  await page.goto("./");
  await page.getByRole("button", { name: "Skip" }).click();
  // second puzzle: an equation divided by x
  await expect(page.getByTestId("given-row")).toHaveCount(0);
  await expect(rows(page)).toHaveCount(2);
  await expect(rows(page).nth(1)).toContainText("so");
  await rows(page).nth(1).click();
  await settled(page);
  await expect(rows(page).nth(1)).toContainText("not so");
  await expect(page.getByTestId("value")).toHaveText(["holds", "slipped"]);
  await expect(page.getByTestId("diagnosis-label")).toHaveText("An answer went missing");
  await expect(page.getByRole("slider")).toHaveCount(0);
});

test("every puzzle is reachable from the keyboard and from the picker", async ({ page }) => {
  await start(page);
  await page.keyboard.press("Tab");
  await expect(page.getByRole("link", { name: "Skip to the lines" })).toBeFocused();
  let tabs = 0;
  while (tabs++ < 12 && !(await page.evaluate(() => (document.activeElement as HTMLElement).dataset.testid === "pick-line"))) await page.keyboard.press("Tab");
  expect(tabs).toBeLessThanOrEqual(12);
  await page.keyboard.press("Tab");
  await page.keyboard.press("Tab");
  await page.keyboard.press("Enter");
  await settled(page);
  await expect(headline(page)).toHaveText("Line 3 slipped.");
  await expect(page.getByTestId("diagnosis-label")).toBeFocused();

  await page.getByRole("button", { name: "Check your own work" }).click();
  await page.getByRole("button", { name: "Change problem" }).click();
  await page.getByRole("tab", { name: "Puzzles" }).click();
  await page.getByRole("button", { name: /Solve x/ }).first().click();
  await expect(headline(page)).toHaveText("Which line is wrong?");
});
