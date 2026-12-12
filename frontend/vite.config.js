import { existsSync, readFileSync } from "node:fs";
import path from "node:path";
import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

const apiTarget = process.env.API_TARGET ?? "http://127.0.0.1:8020";

const proxy = { "/api": { target: apiTarget, changeOrigin: false } };

// `vite preview` (E2E) sends the production Content-Security-Policy, so a violation fails the tests.
const nginx = path.resolve(import.meta.dirname, "../infrastructure/nginx/security.inc");

const csp = existsSync(nginx) ? /Content-Security-Policy "([^"]+)"/.exec(readFileSync(nginx, "utf8"))?.[1] : undefined;

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: { alias: { "@": path.resolve(import.meta.dirname, "src") } },
  server: { port: 5190, strictPort: true, host: "127.0.0.1", proxy },
  preview: {
    port: 5195,
    strictPort: true,
    host: "127.0.0.1",
    proxy,
    headers: csp ? { "Content-Security-Policy": csp } : {},
  },
  build: {
    sourcemap: false,
    rolldownOptions: {
      output: {
        // Libraries change rarely: a release of the app keeps them in the browser cache.
        codeSplitting: {
          groups: [
            { name: "react", test: /node_modules[\\/](react|react-dom|scheduler|react-router)[\\/]/ },
            { name: "forms", test: /node_modules[\\/](zod|react-hook-form|@hookform)[\\/]/ },
            { name: "ui", test: /node_modules[\\/](@radix-ui|radix-ui|@floating-ui|sonner|tailwind-merge)[\\/]/ },
          ],
        },
      },
    },
  },
  test: {
    environment: "jsdom",
    globals: true,
    setupFiles: ["./src/test/setup.js"],
    include: ["src/**/*.test.{js,jsx}"],
    css: false,
  },
});
