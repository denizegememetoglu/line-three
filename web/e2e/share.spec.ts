import { expect, test } from "@playwright/test";
import { checkAndShow, headline, inputs, rows, share, SLOW, typeOwn } from "./helpers";

// links made before the redesign: the same "s1" payloads
const OLD = {
  chain: "./#s1=eyJpIjoiZGVyaXYtY2hhaW4tMDIiLCJsIjpbImNvcygzeF4yKSAqIGQvZHgoM3heMikiLCJjb3MoM3heMikiXX0",
  lost: "./#s1=eyJpIjoiZXEtcXVhZC0wMiIsImwiOlsieF4yID0gNXgiLCJ4ID0gNSJdfQ",
  right: "./#s1=eyJpIjoiZGVyaXYtY2hhaW4tMDIiLCJsIjpbImNvcygzeF4yKSAqIGQvZHgoM3heMikiLCJjb3MoM3heMikgKiA2eCIsIjZ4IGNvcygzeF4yKSJdfQ",
};

test("an old link opens the attempt, checks it and asks for the line first", async ({ page }) => {
  await page.goto(OLD.chain);
  await expect(headline(page)).toHaveText("Which line is wrong?", SLOW);
  await expect(rows(page)).toHaveCount(2);
  await rows(page).nth(1).click();
  await expect(page.getByTestId("diagnosis-label")).toHaveText("The inside was forgotten");
  expect(new URL(page.url()).hash).toBe("");
  expect(new URL(page.url()).pathname).toBe("/line-three/");
});

test("old links with a lost solution and with correct work", async ({ page }) => {
  await page.goto(OLD.lost);
  await expect(headline(page)).toHaveText("Which line is wrong?", SLOW);
  await page.getByRole("button", { name: "Show me" }).click();
  await expect(page.getByTestId("diagnosis-label")).toHaveText("An answer went missing");
  const other = await page.context().newPage();
  await other.goto(OLD.right);
  await expect(headline(other)).toHaveText("All of it holds.", SLOW);
});

test("a custom-problem link restores the problem", async ({ page }) => {
  await page.goto(share({ t: "factor", e: "x^2 - 5x + 6", l: ["(x-2)(x-3)"] }));
  await expect(page.getByTestId("results")).toHaveAttribute("data-final-status", "correct", SLOW);
  await page.getByTestId("edit-lines").click();
  await expect(page.getByTestId("prompt-text").locator(".sr-only")).toHaveText("Factor: x^2 - 5x + 6");
  await expect(inputs(page).first()).toHaveValue("(x-2)(x-3)");
});

test("a broken link is ignored", async ({ page }) => {
  await page.goto("./#s1=%%%not-valid");
  await expect(headline(page)).toHaveText("Which line is wrong?");
  await page.getByRole("button", { name: "Check your own work" }).click();
  await expect(inputs(page).first()).toHaveValue("");
});

test("Copy link gives a URL that reopens the same attempt", async ({ page, context }) => {
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  await page.goto("./");
  await typeOwn(page, "deriv-chain-02", ["cos(3x^2)"]);
  await page.getByTestId("copy-link").click();
  await expect(page.getByTestId("copy-link")).toHaveText("Link copied");
  const url = await page.evaluate(() => navigator.clipboard.readText());
  expect(url).toContain("/line-three/#s1=");
  const other = await context.newPage();
  await other.goto(url);
  await expect(other.getByTestId("headline")).toHaveText("Line 1 slipped.", SLOW);
  await other.getByTestId("edit-lines").click();
  await expect(other.getByTestId("line-input").first()).toHaveValue("cos(3x^2)");
});

test("a puzzle can be shared too", async ({ page, context }) => {
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  await page.goto("./");
  await page.getByRole("button", { name: "Show me" }).click();
  await page.getByTestId("copy-link").click();
  const other = await context.newPage();
  await other.goto(await page.evaluate(() => navigator.clipboard.readText()));
  await checkAndShow(other).catch(() => undefined);
  await expect(other.getByTestId("headline")).toHaveText("Line 3 slipped.", SLOW);
});
