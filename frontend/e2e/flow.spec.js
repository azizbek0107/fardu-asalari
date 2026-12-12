import { expect, test } from "@playwright/test";
import { signIn, toast } from "./helpers";

const CUSTOMER = "Dilshod Rahimov";
const HONEY = "Tog‘ asali";

/** One real working day at the apiary, in order: later steps use what earlier ones created. */
test.describe.serial("asosiy ish jarayoni", () => {
  test("1. login", async ({ page }) => {
    await page.goto("/hives");
    await expect(page).toHaveURL(/\/login$/);
    await page.getByLabel("Login").fill("e2e-admin");
    await page.getByLabel("Parol").fill("notogri-parol");
    await page.getByRole("button", { name: "Kirish" }).click();
    await expect(page.getByRole("alert")).toHaveText("Login yoki parol noto'g'ri");
    await page.getByLabel("Parol").fill("E2e-Parol-2026");
    await page.getByRole("button", { name: "Kirish" }).click();
    // Returns to the page that was asked for, and survives a reload.
    await expect(page).toHaveURL(/\/hives$/);
    await page.reload();
    await expect(page.getByRole("heading", { name: "Ari oilalari", level: 1 })).toBeVisible();
    expect(await page.evaluate(() => JSON.stringify(localStorage))).not.toContain("eyJ");
  });

  test("2. mahsulot va ari oilasi", async ({ page }) => {
    await signIn(page);
    await page.goto("/products");
    await page.getByRole("button", { name: "Yangi mahsulot" }).click();
    let dialog = page.getByRole("dialog");
    await dialog.getByLabel("Nomi").fill(HONEY);
    await dialog.getByLabel(/Chakana narx/).fill("150 000");
    await dialog.getByLabel(/Ulgurji narx/).fill("130000");
    await dialog.getByRole("button", { name: "Saqlash" }).click();
    await expect(page.getByRole("heading", { name: HONEY })).toBeVisible();

    await page.goto("/hives");
    await page.getByRole("button", { name: "Yangi oila" }).click();
    dialog = page.getByRole("dialog");
    await dialog.getByLabel("Uya raqami").fill("a-1");
    await dialog.getByLabel("Ari zoti").fill("Karpat");
    await dialog.getByRole("button", { name: "Saqlash" }).click();
    await expect(page.getByRole("heading", { name: "Uya A-1" })).toBeVisible();
    await expect(page.getByRole("img", { name: "Uya A-1 QR kodi" })).toBeVisible();
  });

  test("3. ko‘rik, davolash va hosil taqiqi", async ({ page }) => {
    await signIn(page);
    await page.goto("/hives");
    await page.getByRole("link", { name: "A-1" }).click();
    await expect(page.getByRole("heading", { name: "Uya A-1" })).toBeVisible();
    await page.getByRole("button", { name: "Ko‘rik", exact: true }).click();
    let dialog = page.getByRole("dialog");
    await dialog.getByLabel(/Qurtli ramkalar/).fill("6");
    await dialog.getByLabel(/Asalli ramkalar/).fill("4");
    await dialog.getByLabel(/Oila kuchi/).fill("8");
    await dialog.getByRole("button", { name: "Saqlash" }).click();
    await expect(toast(page, "Ko‘rik yozildi")).toBeVisible();
    await expect(page.getByRole("img", { name: "Kuchi 8 / 10" }).first()).toBeVisible();

    await page.getByRole("button", { name: "Davolash", exact: true }).click();
    dialog = page.getByRole("dialog");
    await dialog.getByLabel("Dori").fill("Oksal kislota");
    await dialog.getByLabel(/Asal olinmaydigan kunlar/).fill("7");
    await dialog.getByRole("button", { name: "Saqlash" }).click();
    await expect(page.getByText(/Asal olinmaydi: .* gacha/)).toBeVisible();
    await expect(page.getByRole("button", { name: "Hosil", exact: true })).toBeDisabled();
  });

  test("4. hosil omborga tushadi", async ({ page }) => {
    await signIn(page);
    await page.goto("/harvests");
    await page.getByRole("button", { name: "Hosilni qayd etish" }).click();
    const dialog = page.getByRole("dialog");
    // The only hive is under treatment: honey pooled from the whole apiary is refused too.
    await dialog.getByLabel(/^Miqdor/).fill("30");
    await dialog.getByRole("button", { name: "Saqlash" }).click();
    await expect(dialog.getByText(/Davolash muddati tugamagan/)).toBeVisible();
    await page.goto("/products");
    await page.getByRole("button", { name: "Qoldiq" }).click();
    const stock = page.getByRole("dialog");
    await stock.getByLabel("Haqiqiy qoldiq").fill("30");
    await stock.getByLabel("Izoh").fill("o‘tgan mavsumdan");
    await stock.getByRole("button", { name: "Saqlash" }).click();
    await expect(page.getByText("30 kg")).toBeVisible();
  });

  test("5. mijoz va nasiya sotuv", async ({ page }) => {
    await signIn(page);
    await page.goto("/customers");
    await page.getByRole("button", { name: "Yangi mijoz" }).click();
    const dialog = page.getByRole("dialog");
    await dialog.getByLabel("F.I.Sh.").fill(CUSTOMER);
    await dialog.getByLabel("Telefon", { exact: false }).first().fill("90 123 45 67");
    await dialog.getByLabel("Turi").selectOption("SHOP");
    await dialog.getByRole("button", { name: "Saqlash" }).click();
    await expect(page.getByRole("heading", { name: CUSTOMER })).toBeVisible();

    await page.getByRole("button", { name: "Sotuv" }).click();
    const sale = page.getByRole("dialog");
    await sale.getByLabel("Mahsulot qo‘shish").selectOption({ index: 1 });
    await sale.getByLabel(`${HONEY}: miqdor`).fill("10");
    await expect(sale.getByText(/^Jami:/)).toContainText("1 300 000");
    await sale.getByLabel("To‘lanadi (so‘m)").fill("300000");
    await sale.getByLabel("To‘lov usuli").selectOption({ label: "Naqd" });
    await sale.getByRole("button", { name: "Sotish" }).click();
    await expect(page.getByRole("dialog", { name: "Chek" })).toContainText("Qoldiq qarz");
    await page.keyboard.press("Escape");
    await page.reload();
    await expect(page.getByText("1 000 000 so‘m").first()).toBeVisible();
  });

  test("6. qarzni to‘lash va hisobot", async ({ page }) => {
    await signIn(page);
    await page.goto("/customers");
    await page.getByRole("link", { name: CUSTOMER }).click();
    await page.getByRole("button", { name: "Qarzni to‘lash" }).click();
    const dialog = page.getByRole("dialog");
    await dialog.getByLabel(/Nasiya sotuv/).selectOption({ index: 1 });
    await expect(dialog.getByLabel(/^Summa/)).toHaveValue("1000000");
    await dialog.getByLabel(/To‘lov usuli/).selectOption({ label: "Karta" });
    await dialog.getByRole("button", { name: "Qabul qilish" }).click();
    await expect(page.getByRole("dialog", { name: "Chek" })).toBeVisible();
    await page.keyboard.press("Escape");
    await page.goto("/reports");
    await page.getByRole("tab", { name: "Ishlab chiqarish va savdo" }).click();
    await expect(page.getByText("1 300 000 so‘m").first()).toBeVisible();
  });
});
