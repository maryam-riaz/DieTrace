import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

test.beforeEach(async ({ page }) => {
  await page.goto("/");
});

test("memory sweeps and published comparison", async ({ page, request }) => {
  const data = await (await request.get("/measurements.json")).json();
  expect(data.platforms.map((p: { period: number }) => p.period)).toEqual([
    609, 64, 512, 64,
  ]);
  for (const [i, system] of data.platforms.entries()) {
    await page.locator("#system").selectOption({ index: i });
    const range = page.getByRole("slider", { name: "Working set size" });
    await range.press("End");
    await expect(range).toHaveAttribute(
      "aria-valuetext",
      "64 MiB, " + system.cycles.at(-1).toFixed(2) + " cycles per load",
    );
    await range.press("Home");
    await expect(range).toHaveAttribute("aria-valuetext", /^4 KiB,/);
  }
  await expect(page.locator(".total")).toContainText("11 of 12");
  await expect(page.locator(".miss")).toHaveCount(1);
  await expect(page.locator(".miss")).toContainText("5.02 MiB");
});

test("associativity and read boundaries", async ({ page }) => {
  const n = page.locator("#count");
  await expect(page.locator("#cost")).toHaveText("11.99");
  await n.press("ArrowLeft");
  await expect(page.locator("#cost")).toHaveText("4.00");
  await n.press("ArrowRight");
  await page.getByText("1,024", { exact: true }).click();
  await expect(page.locator(".rows div:visible")).toHaveCount(4);
  await expect(page.locator("#cost")).toHaveText("4.00");
  await page.getByText("2,048", { exact: true }).click();
  await expect(page.locator(".rows div:visible")).toHaveCount(2);
  const offset = page.locator("#offset");
  await expect(page.locator("#time")).toHaveText("11.01");
  await offset.press("ArrowRight");
  await expect(page.locator("#time")).toHaveText("4.00");
  await offset.press("End");
  await expect(page.locator("#time")).toHaveText("11.00");
});

test("readable layouts and accessible controls", async ({ page }) => {
  await page.evaluate(() => document.fonts.ready);
  await expect(page.locator("details")).toHaveCount(6);
  for (const item of await page.locator("summary").all()) await item.click();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= window.innerWidth,
    ),
  ).toBe(true);
  const { violations } = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21aa"])
    .analyze();
  expect(violations.map((v) => [v.id, v.nodes.map((n) => n.target)])).toEqual(
    [],
  );
});
