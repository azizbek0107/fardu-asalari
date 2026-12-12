import { expect, test } from "@playwright/test";
import { signIn } from "./helpers";

test("ilova qayta ochilganda PIN so'raladi", async ({ page, context }) => {
  await signIn(page);
  // Same window: a reload keeps the app unlocked.
  await page.reload();
  await expect(page.getByRole("navigation", { name: "Asosiy menyu" })).toBeVisible();

  // A new window is like opening the app again: the PIN is asked.
  const again = await context.newPage();
  await again.goto("/hives");
  await expect(again.getByRole("heading", { name: "PIN kodni kiriting" })).toBeVisible();
  for (const digit of "1111") await again.getByRole("button", { name: digit, exact: true }).click();
  await expect(again.getByText("PIN noto'g'ri. Yana 4 ta urinish qoldi")).toBeVisible();
  await again.keyboard.type("4826");
  await expect(again.getByRole("heading", { name: "Ari oilalari", level: 1 })).toBeVisible();
  await again.close();
});
