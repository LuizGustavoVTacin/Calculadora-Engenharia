import { expect, test, type Page } from "@playwright/test";

const LOCAL = /^(http:\/\/localhost:4173\/|data:|blob:)/;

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

async function abrir(page: Page): Promise<string[]> {
  const externas = await vigiarRede(page);
  await page.goto("/");
  await expect(page.locator("#estado")).toHaveText("Pronto");
  return externas;
}

async function calcular(page: Page, expressao: string) {
  const campo = page.locator("#expressao");
  await campo.fill(expressao);
  await campo.press("Enter");
  const item = page.locator(".item").last();
  await expect(item).not.toHaveClass(/calculando/);
  return item;
}

test("variáveis e funções continuam lá depois de recarregar", async ({ page }) => {
  const externas = await abrir(page);
  await calcular(page, "R := 50");
  await calcular(page, "par(a, b) := a*b/(a + b)");
  await page.reload();
  await expect(page.locator("#estado")).toHaveText("Pronto");
  await expect(await calcular(page, "par(R, R)")).toHaveAttribute("data-exato", "25");
  // o histórico também foi salvo
  await expect(page.locator(".item")).toHaveCount(3);

  await page.locator("#abrir-variaveis").click();
  await expect(page.locator("#painel-variaveis li")).toHaveCount(2);
  await page.locator("#painel-variaveis .var-apagar").first().click();
  await expect(page.locator("#painel-variaveis li")).toHaveCount(1);
  expect(externas).toEqual([]);
});

test("tela Home é numérica, CAS é simbólica", async ({ page }) => {
  await abrir(page);
  await expect(await calcular(page, "1/3")).toHaveAttribute("data-exato", "1/3");
  await page.locator("#vista-home").click();
  await expect(await calcular(page, "1/3")).toHaveAttribute("data-exato", "0.333333333333");
  const erro = await calcular(page, "x + 1");
  await expect(erro).toHaveClass(/com-erro/);
  await expect(erro).toContainText("variável sem valor");
  // cada tela tem seu próprio histórico
  await page.locator("#vista-cas").click();
  await expect(page.locator(".item")).toHaveCount(1);
});

test("formato de engenharia e forma polar", async ({ page }) => {
  await abrir(page);
  await page.locator("#abrir-config").click();
  await page.locator('select[name="formato"]').selectOption("engenharia");
  await page.locator('input[name="casas"]').fill("2");
  await page.locator('input[name="casas"]').dispatchEvent("change");
  await page.locator('select[name="complexo"]').selectOption("polar");
  await page.locator('select[name="angulo"]').selectOption("deg");
  await page.locator("#painel-config .fechar").click();
  await expect(page.locator("#info-formato")).toHaveText("Eng. 2 · r∠θ");

  await expect(await calcular(page, "dbm2w(-30)")).toHaveAttribute("data-aproximado", "1.00e-6");
  await expect(await calcular(page, "1 + i")).toHaveAttribute("data-aproximado", "1.41∠45.00");
});

test("modo RPN", async ({ page }) => {
  await abrir(page);
  await page.locator('[data-entrada="rpn"]').click();
  const campo = page.locator("#expressao");
  const nivel1 = page.locator(".nivel").last();

  await campo.fill("2");
  await campo.press("Enter");
  await campo.fill("3");
  await campo.press("+"); // operador com número digitado: empilha e soma
  await expect(nivel1).toHaveAttribute("data-exato", "5");

  await page.locator("#alternar-teclado").click();
  await page.locator(".teclado-abas button", { hasText: "f(x)" }).click();
  await page.locator(".tecla", { hasText: "√" }).click();
  await expect(nivel1).toHaveAttribute("data-exato", "sqrt(5)");

  await page.locator(".tecla", { hasText: "ENTER" }).click(); // duplica
  await page.locator(".teclado-abas button", { hasText: "123" }).click();
  await page.locator(".tecla", { hasText: "×" }).click();
  await expect(nivel1).toHaveAttribute("data-exato", "5");

  await page.locator(".tecla", { hasText: "DROP" }).click();
  await expect(nivel1).not.toHaveAttribute("data-exato");
  await expect(page.locator(".aviso")).toBeHidden();
  await page.locator(".tecla", { hasText: "SWAP" }).click();
  await expect(page.locator(".aviso")).toContainText("2 valores");
});

test("modo Textbook (MathLive) sem acessar a internet", async ({ page }) => {
  const externas = await abrir(page);
  await page.locator('[data-entrada="txt"]').click();
  const mf = page.locator("#campo-textbook");
  await expect(mf).toBeVisible();

  await mf.evaluate((el) => {
    (el as unknown as { value: string }).value = "\\frac{1}{2}+\\frac{1}{3}";
  });
  await mf.focus();
  await page.keyboard.press("Enter");
  const item = page.locator(".item").last();
  await expect(item).toHaveAttribute("data-exato", "5/6");
  await expect(item.locator(".item-entrada")).toHaveText("((1)/(2)) + ((1)/(3))");

  // teclado virtual inserindo um modelo com campo a preencher
  await page.locator("#alternar-teclado").click();
  await page.locator(".teclado-abas button", { hasText: "f(x)" }).click();
  await page.locator(".tecla", { hasText: "√" }).click();
  await page.keyboard.type("16");
  await page.keyboard.press("Enter");
  await expect(page.locator(".item").last()).toHaveAttribute("data-exato", "4");

  // derivada digitada no editor
  await mf.evaluate((el) => {
    (el as unknown as { value: string }).value = "\\frac{d}{dx}x^{3}";
  });
  await mf.focus();
  await page.keyboard.press("Enter");
  await expect(page.locator(".item").last()).toHaveAttribute("data-exato", "3*x**2");

  expect(externas).toEqual([]);
});

test("catálogo: buscar e executar um exemplo", async ({ page }) => {
  await abrir(page);
  await page.locator("#abrir-catalogo").click();
  await page.locator("#painel-catalogo .busca").fill("dBm");
  const itens = page.locator("#painel-catalogo .lista-catalogo li");
  await expect(itens.first()).toContainText("dbm2w");
  await itens.first().locator(".cat-exemplo").click();
  await expect(page.locator(".item").last()).toHaveAttribute("data-exato", "1");
});

test("trocar de modo mostra só a tela certa", async ({ page }) => {
  await abrir(page);
  await page.locator('[data-entrada="rpn"]').click();
  await expect(page.locator("#pilha")).toBeVisible();
  await expect(page.locator("#historico")).toBeHidden();
  await page.locator('[data-entrada="alg"]').click();
  await expect(page.locator("#pilha")).toBeHidden();
  await expect(page.locator("#historico")).toBeVisible();
});
