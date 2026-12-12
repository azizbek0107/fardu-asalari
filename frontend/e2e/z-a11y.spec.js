import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";
import { signIn } from "./helpers";

const PAGES = ["/", "/hives", "/inspections", "/harvests", "/sales", "/customers", "/payments", "/products", "/reports", "/settings"];

for (const theme of ["light", "dark"]) {
  test(`WCAG A/AA, ${theme}`, async ({ page }) => {
    await page.emulateMedia({ colorScheme: theme });
    const scan = async (name) => {
      const { violations } = await new AxeBuilder({ page })
        .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
        .analyze();
      const found = violations.map(
        (v) => `${name}: ${v.id} — ${v.nodes.map((n) => `${n.target} ${n.any[0]?.message ?? ""}`).join(" | ")}`,
      );
      expect.soft(found).toEqual([]);
    };
    await page.goto("/login");
    await page.getByLabel("Login").waitFor();
    await scan("/login");
    await signIn(page);
    for (const path of PAGES) {
      await page.goto(path);
      await page.locator("main h1").first().waitFor();
      await page.waitForLoadState("networkidle");
      await scan(path);
    }
    await page.goto("/customers");
    await page.getByRole("button", { name: "Yangi mijoz" }).click();
    await page.getByRole("dialog").waitFor();
    await scan("customer dialog");
  });
}
