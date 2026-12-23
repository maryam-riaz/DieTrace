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

test("header links and the public PDF", async ({ page }) => {
  await expect(page).toHaveTitle("DieTrace");
  const header = page.getByRole("banner");
  const repo = header.getByRole("link", { name: "GitHub" });
  await expect(repo).toBeVisible();
  await expect(repo).toHaveAttribute(
    "href",
    "https://github.com/maryam-riaz/DieTrace",
  );
  const download = page.waitForEvent("download");
  await header.getByRole("link", { name: "Download report (PDF)" }).click();
  const file = await download;
  expect(file.suggestedFilename()).toBe("DieTrace_Report.pdf");
  expect(await file.failure()).toBeNull();
  const response = await page.request.get("/DieTrace_Report.pdf");
  expect(response.headers()["content-type"]).toContain("application/pdf");
  expect((await response.body()).subarray(0, 5).toString()).toBe("%PDF-");
});

test("the main sections fit at common viewport sizes", async ({
  page,
  isMobile,
}) => {
  const screens = isMobile
    ? [
        [320, 640],
        [360, 740],
        [390, 844],
        [430, 932],
      ]
    : [
        [1024, 600],
        [1024, 768],
        [1280, 720],
        [1366, 768],
        [1440, 900],
        [1920, 1080],
      ];
  await page.evaluate(() => document.fonts.ready);
  for (const [width, height] of screens) {
    await page.setViewportSize({ width, height });
    const overflow = await page
      .locator(".hero, main > section")
      .evaluateAll((sections) =>
        sections
          .filter(
            (section) =>
              section.scrollHeight > innerHeight + 1 ||
              section.scrollWidth > innerWidth,
          )
          .map((section) => section.id || section.className),
      );
    expect(overflow, width + " x " + height).toEqual([]);
  }
});
