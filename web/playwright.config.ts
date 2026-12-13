import { defineConfig } from "@playwright/test";

// Porta própria (não a 4173 padrão do Vite) para não reaproveitar sem querer o
// servidor de outro projeto aberto na mesma máquina.
export const PORTA = process.env.CALCENG_PORTA ?? "4391";

// Localmente usa o Edge já instalado no Windows (sem baixar navegador);
// no CI usa o Chromium do Playwright.
export default defineConfig({
  testDir: "tests",
  timeout: 120_000,
  expect: { timeout: 60_000 },
  reporter: process.env.CI ? "github" : "list",
  use: {
    baseURL: `http://localhost:${PORTA}/`,
    channel: process.env.CI ? undefined : "msedge",
    serviceWorkers: "allow",
  },
  webServer: {
    command: `npm run preview -- ${PORTA}`,
    url: `http://localhost:${PORTA}/`,
    reuseExistingServer: !process.env.CI,
    timeout: 60_000,
  },
});
