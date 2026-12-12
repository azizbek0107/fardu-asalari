import { expect } from "@playwright/test";

export const PASSWORD = "E2e-Parol-2026";

export async function signIn(page, username = "e2e-admin") {
  await page.goto("/login");
  await page.getByLabel("Login").fill(username);
  await page.getByLabel("Parol").fill(PASSWORD);
  await page.getByRole("button", { name: "Kirish" }).click();
  await expect(page.getByRole("navigation", { name: "Asosiy menyu" })).toBeVisible();
}

export const toast = (page, text) => page.locator("[data-sonner-toast]").filter({ hasText: text }).first();

export async function openRowMenu(page, table, row, item) {
  await page
    .getByRole("table", { name: table })
    .getByRole("row")
    .filter({ hasText: row })
    .first()
    .getByRole("button", { name: /amallari/ })
    .click();
  await page.getByRole("menuitem", { name: item }).click();
}
