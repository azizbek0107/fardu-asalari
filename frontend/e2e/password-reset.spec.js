import { readdirSync, readFileSync } from "node:fs";
import path from "node:path";
import { expect, test } from "@playwright/test";
import { PASSWORD } from "./helpers";

const outbox = () => process.env.E2E_OUTBOX;

function latestCode() {
  const files = readdirSync(outbox()).filter((f) => f.endsWith(".eml")).sort();
  const text = readFileSync(path.join(outbox(), files.at(-1)), "utf8");
  return /kodi: (\d{6})/.exec(text)?.[1];
}

test("parolni email kodi orqali tiklash", async ({ page }) => {
  await page.goto("/login");
  await page.getByRole("button", { name: "Parolni unutdingizmi?" }).click();
  await expect(page.getByRole("heading", { name: "Parolni tiklash" })).toBeVisible();

  await page.getByLabel("Email").fill("KASSIR@example.uz");
  await page.getByLabel("Telefon raqam").fill("90 111 22 33");
  await page.getByRole("button", { name: "Kod yuborish" }).click();
  await expect(page.getByText("emailingizga tasdiqlash kodi yuborildi")).toBeVisible();

  await expect.poll(() => readdirSync(outbox()).length).toBeGreaterThan(0);
  const code = latestCode();
  expect(code).toMatch(/^\d{6}$/);

  await page.getByLabel("Emailga kelgan kod").fill(code === "000000" ? "111111" : "000000");
  await page.getByLabel("Yangi parol", { exact: true }).fill("Tiklangan-Parol-77");
  await page.getByLabel("Yangi parolni takrorlang").fill("Tiklangan-Parol-77");
  await page.getByRole("button", { name: "Parolni tiklash" }).click();
  await expect(page.getByText(/Kod noto'g'ri\. Yana 4 ta/)).toBeVisible();

  await page.getByLabel("Emailga kelgan kod").fill(code);
  await page.getByRole("button", { name: "Parolni tiklash" }).click();
  await expect(page.getByText("Parol yangilandi. Yangi parol bilan kiring.")).toBeVisible();

  await page.getByLabel("Login").fill("e2e-kassir");
  await page.getByLabel("Parol").fill(PASSWORD);
  await page.getByRole("button", { name: "Kirish" }).click();
  await expect(page.getByRole("alert")).toHaveText("Login yoki parol noto'g'ri");
  await page.getByLabel("Parol").fill("Tiklangan-Parol-77");
  await page.getByRole("button", { name: "Kirish" }).click();
  // First login of this account: a 4-digit PIN is chosen and confirmed.
  await expect(page.getByRole("heading", { name: "PIN kod o‘rnating" })).toBeVisible();
  await page.keyboard.type("1234");
  await expect(page.getByText("Bu PIN juda oson")).toBeVisible();
  await page.keyboard.type("5937");
  await expect(page.getByRole("heading", { name: "PIN kodni takrorlang" })).toBeVisible();
  await page.keyboard.type("5937");
  await expect(page.getByRole("navigation", { name: "Asosiy menyu" })).toBeVisible();
});

test("noma'lum email ham bir xil javob oladi va xat ketmaydi", async ({ page }) => {
  const before = readdirSync(outbox()).length;
  await page.goto("/login");
  await page.getByRole("button", { name: "Parolni unutdingizmi?" }).click();
  await page.getByLabel("Email").fill("begona@example.uz");
  await page.getByLabel("Telefon raqam").fill("90 999 99 99");
  await page.getByRole("button", { name: "Kod yuborish" }).click();
  await expect(page.getByText("emailingizga tasdiqlash kodi yuborildi")).toBeVisible();
  expect(readdirSync(outbox()).length).toBe(before);
  await page.getByRole("button", { name: "← Kirishga qaytish" }).click();
  await expect(page.getByRole("heading", { name: "Tizimga kirish" })).toBeVisible();
});
