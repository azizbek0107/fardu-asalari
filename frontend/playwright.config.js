import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { defineConfig, devices } from "@playwright/test";

const PORT = 5192;

const API_PORT = 8022;

const python = process.env.E2E_PYTHON ?? "python";

// Password-reset emails are written here by the API and read by the tests.
export const OUTBOX = process.env.E2E_OUTBOX ?? mkdtempSync(path.join(tmpdir(), "asalari-e2e-mail-"));
process.env.E2E_OUTBOX = OUTBOX;

/**
 * Runs the real stack: PostgreSQL -> FastAPI -> production build of the SPA. Nothing is mocked.
 * The database named in E2E_DATABASE_URL is wiped first; its name must end with "_e2e".
 */
export default defineConfig({
  testDir: "./e2e",
  timeout: 60_000,
  expect: { timeout: 10_000 },
  fullyParallel: false,
  workers: 1,
  forbidOnly: !!process.env.CI,
  reporter: process.env.CI ? [["github"], ["html", { open: "never" }]] : "list",
  use: {
    baseURL: `http://127.0.0.1:${PORT}`,
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
    timezoneId: "Asia/Tashkent",
  },
  projects: [
    {
      name: "chromium",
      use: { ...devices["Desktop Chrome"], channel: process.env.PW_CHANNEL || undefined },
    },
  ],
  webServer: [
    {
      command: `${python} scripts/e2e_server.py`,
      cwd: "../backend",
      url: `http://127.0.0.1:${API_PORT}/health/ready`,
      env: { E2E_PORT: String(API_PORT), E2E_OUTBOX: OUTBOX },
      reuseExistingServer: false,
      timeout: 60_000,
    },
    {
      command: `npx vite preview --port ${PORT}`,
      url: `http://127.0.0.1:${PORT}`,
      env: { API_TARGET: `http://127.0.0.1:${API_PORT}` },
      reuseExistingServer: false,
    },
  ],
});
