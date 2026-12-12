import { expect, test } from "@playwright/test";
import { signIn } from "./helpers";

const PAGES = [
  "/",
  "/hives",
  "/inspections",
  "/harvests",
  "/sales",
  "/customers",
  "/payments",
  "/products",
  "/notifications",
  "/employees",
  "/expenses",
  "/inventory",
  "/reports",
  "/branches",
  "/settings",
  "/account",
];

for (const [name, viewport] of Object.entries({
  mobile: { width: 375, height: 740 },
  tablet: { width: 820, height: 1100 },
  desktop: { width: 1440, height: 900 },
})) {
  test(`${name}: har bir sahifa xatosiz ochiladi va gorizontal toshmaydi`, async ({ page }) => {
    const problems = [];
    page.on("pageerror", (e) => problems.push(`${page.url()}: ${e.message}`));
    page.on("console", (m) => m.type() === "error" && problems.push(`${page.url()}: ${m.text()}`));
    page.on("response", (r) => r.status() >= 500 && problems.push(`${r.status()} ${r.url()}`));
    await page.setViewportSize({ width: 1440, height: 900 });
    await signIn(page);
    await page.setViewportSize(viewport);
    for (const path of PAGES) {
      await page.goto(path);
      await expect(page.locator("main h1, main h2").first()).toBeVisible();
      await page.waitForLoadState("networkidle");
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      expect(overflow, `${path} gorizontal toshadi`).toBeLessThanOrEqual(0);
    }
    expect(problems).toEqual([]);
  });
}

test("mobil menyu klaviatura bilan ishlaydi", async ({ page }) => {
  await signIn(page);
  await page.setViewportSize({ width: 375, height: 740 });
  await page.getByRole("button", { name: "Menyuni ochish" }).click();
  await page.getByRole("link", { name: "Mijozlar" }).click();
  await expect(page).toHaveURL(/\/customers$/);
  await page.getByRole("button", { name: "Menyuni ochish" }).click();
  await page.keyboard.press("Escape");
  await expect(page.getByRole("button", { name: "Menyuni yopish" })).toBeHidden();
});

test("dialog fokusni ushlab turadi va qaytaradi", async ({ page }) => {
  await signIn(page);
  await page.goto("/customers");
  const opener = page.getByRole("button", { name: "Yangi mijoz" });
  await opener.focus();
  await page.keyboard.press("Enter");
  await expect(page.getByLabel("F.I.Sh.")).toBeFocused();
  for (let i = 0; i < 25; i++) {
    await page.keyboard.press("Tab");
    expect(await page.evaluate(() => !!document.activeElement?.closest("[role=dialog]"))).toBe(true);
  }
  await page.keyboard.press("Escape");
  await expect(opener).toBeFocused();
});

test("tungi rejim saqlanadi", async ({ page }) => {
  await signIn(page);
  const before = await page.evaluate(() => document.documentElement.classList.contains("dark"));
  await page.getByRole("button", { name: /rejim$/ }).click();
  await page.reload();
  await expect.poll(() => page.evaluate(() => document.documentElement.classList.contains("dark"))).toBe(!before);
});
