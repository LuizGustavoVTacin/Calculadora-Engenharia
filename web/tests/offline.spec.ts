import { expect, test, type Page } from "@playwright/test";

import { PORTA } from "../playwright.config";

const LOCAL = new RegExp(`^(http://localhost:${PORTA}/|data:|blob:)`);

/** Bloqueia e registra qualquer requisição que saia do app. */
async function vigiarRede(page: Page): Promise<string[]> {
  const externas: string[] = [];
  await page.context().route("**/*", (rota) => {
    const url = rota.request().url();
    if (LOCAL.test(url)) return rota.continue();
    externas.push(url);
    return rota.abort();
  });
  return externas;
}

async function esperarPronto(page: Page): Promise<void> {
  await expect(page.locator("#estado")).toHaveText("Pronto");
}

async function calcular(page: Page, expressao: string) {
  const campo = page.locator("#expressao");
  await campo.fill(expressao);
  await campo.press("Enter");
  const item = page.locator(".item").last();
  await expect(item).not.toHaveClass(/calculando/);
  return item;
}

test("calcula sem acessar nada fora do app", async ({ page }) => {
  const externas = await vigiarRede(page);
  await page.goto("/");
  await esperarPronto(page);

  await expect(await calcular(page, "2^10")).toHaveAttribute("data-exato", "1024");
  await expect(await calcular(page, "diff(x^3, x)")).toHaveAttribute("data-exato", "3*x**2");
  await expect(await calcular(page, "dbm2w(30)")).toHaveAttribute("data-exato", "1");
  const lambda = await calcular(page, "wavelength(1e9)");
  await expect(lambda).toHaveAttribute("data-aproximado", "0.299792458");
  await expect(lambda.locator(".katex")).toBeVisible();

  const erro = await calcular(page, "2+");
  await expect(erro).toHaveClass(/com-erro/);

  expect(externas, "requisições para fora do app").toEqual([]);
});

test("modo graus", async ({ page }) => {
  await page.goto("/");
  await esperarPronto(page);
  await page.locator("#modo-angulo").click();
  await expect(page.locator("#modo-angulo")).toHaveText("DEG");
  await expect(await calcular(page, "sin(30)")).toHaveAttribute("data-exato", "1/2");
});

test("funciona em modo avião depois de aberto uma vez", async ({ page, context }) => {
  const externas = await vigiarRede(page);
  await page.goto("/");
  await esperarPronto(page);
  // Espera o service worker terminar de guardar tudo (inclusive o Python) e assumir a página.
  await page.evaluate(async () => {
    await navigator.serviceWorker.ready;
    if (!navigator.serviceWorker.controller) {
      await new Promise((ok) => navigator.serviceWorker.addEventListener("controllerchange", ok));
    }
  });

  await context.setOffline(true);
  await page.reload();
  await esperarPronto(page);
  await expect(await calcular(page, "integrate(2x, x)")).toHaveAttribute("data-exato", "x**2");
  await expect(await calcular(page, "w2dbm(1000)")).toHaveAttribute("data-exato", "60");
  // o Plotly (carregado só ao abrir os gráficos) também veio do cache
  await page.locator("#abrir-grafico").click();
  await expect(page.locator("#painel-grafico .plot .main-svg").first()).toBeAttached();
  expect(externas).toEqual([]);
});
