import { defineConfig } from "@playwright/test";

// Localmente usa o Edge já instalado no Windows (sem baixar navegador);
// no CI usa o Chromium do Playwright.
export default defineConfig({
  testDir: "tests",
  timeout: 120_000,
  expect: { timeout: 60_000 },
  reporter: process.env.CI ? "github" : "list",
  use: {
    baseURL: "http://localhost:4173/",
    channel: process.env.CI ? undefined : "msedge",
    serviceWorkers: "allow",
  },
  webServer: {
    command: "npm run preview",
    url: "http://localhost:4173/",
    reuseExistingServer: !process.env.CI,
    timeout: 60_000,
  },
});
