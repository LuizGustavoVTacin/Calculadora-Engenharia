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

  await expect(await calcular(page, "1/10^6")).toHaveAttribute("data-aproximado", "1.00e-6");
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

  // o teclado já vem aberto ao lado do histórico, com números e funções à vista
  await page.locator(".teclado-abas button", { hasText: "f(x)" }).click();
  await page.locator(".tecla", { hasText: "√" }).click();
  await expect(nivel1).toHaveAttribute("data-exato", "sqrt(5)");

  await page.locator(".tecla", { hasText: "ENTER" }).click(); // duplica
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
  await page.locator("#painel-catalogo .busca").fill("zscore");
  const itens = page.locator("#painel-catalogo .lista-catalogo li");
  await expect(itens.first()).toContainText("zscore");
  await itens.first().locator(".cat-exemplo").click();
  await expect(page.locator(".item").last()).toHaveAttribute("data-exato", "3/2");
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

test("Solve: divisor de tensão para qualquer variável", async ({ page }) => {
  const externas = await abrir(page);
  await page.locator("#abrir-solve").click();
  const painel = page.locator("#painel-solve");
  await painel.locator('select[name="formula"]').selectOption("divisor");
  for (const [nome, valor] of [["Vi", "12"], ["R1", "10k"], ["R2", "10k"]]) {
    await painel.locator(`input[name="${nome}"]`).fill(valor);
  }
  await painel.locator("button", { hasText: "Resolver" }).click();
  const solucao = painel.locator(".solve-solucao").first();
  await expect(solucao).toHaveAttribute("data-valor", /^6(\.0*)?$/);
  await expect(painel.locator('input[name="Vo"]')).toHaveValue(/^6(\.0*)?$/);

  // agora resolve para R1: marca R1 como incógnita (o valor dele é ignorado)
  await painel.locator('input[name="Vo"]').fill("3");
  await painel.locator('tr[data-variavel="R1"] input[type="radio"]').check();
  await painel.locator("button", { hasText: "Resolver" }).click();
  await expect(painel.locator(".solve-solucao").first()).toHaveAttribute("data-valor", /^(29999\.999|30000)/);

  await painel.locator(".solve-solucao button", { hasText: "Guardar em R1" }).click();
  await expect(painel.locator(".solve-solucao button", { hasText: "Guardado" })).toBeVisible();
  await painel.locator(".fechar").click();

  // a solução entrou no histórico e a variável pode ser usada
  await expect(page.locator(".item").last()).toContainText(/^Solve Divisor de tensão.*: R1/);
  const r = await calcular(page, "round(R1)");
  await expect(r).toHaveAttribute("data-exato", "30000");
  expect(externas).toEqual([]);
});

test("RPN: digitar rápido não perde nem reordena valores", async ({ page }) => {
  await abrir(page);
  await page.locator('[data-entrada="rpn"]').click();
  const campo = page.locator("#expressao");
  // sem esperar o motor entre as teclas: 10 ENTER 4 ENTER 3 − ×  → 10·(4 − 3) = 10
  await campo.pressSequentially("10");
  await campo.press("Enter");
  await campo.pressSequentially("4");
  await campo.press("Enter");
  await campo.pressSequentially("3");
  await campo.press("-");
  await campo.press("*");
  await expect(page.locator(".nivel").last()).toHaveAttribute("data-exato", "10");
  await expect(page.locator(".nivel[data-exato]")).toHaveCount(1);
});

test("Solve: captura de tela", async ({ page }) => {
  await abrir(page);
  await page.locator("#abrir-solve").click();
  const painel = page.locator("#painel-solve");
  await painel.locator('select[name="formula"]').selectOption("ressonancia");
  for (const [nome, valor] of [["L", "10m"], ["C", "100n"]]) {
    await painel.locator(`input[name="${nome}"]`).fill(valor);
  }
  await painel.locator("button", { hasText: "Resolver" }).click();
  await expect(painel.locator(".solve-solucao")).toHaveCount(1);
  await page.screenshot({ path: "test-results/solve.png" });
});

test("Gráficos: função, erro por traço, tabela e sliders", async ({ page }) => {
  const externas = await abrir(page);
  await page.evaluate(() => localStorage.removeItem("calceng.grafico"));
  await page.locator("#abrir-grafico").click();
  const painel = page.locator("#painel-grafico");
  const plot = painel.locator(".plot");
  // traço padrão sin(x): uma curva desenhada
  await expect(plot.locator(".scatterlayer .trace")).toHaveCount(1);

  const expr = painel.locator('.traco[data-id="1"] input[name="expr"]');
  await expr.fill("a*x^2 + sin(x");
  await expect(painel.locator('.traco[data-id="1"] .traco-erro')).toContainText("Erro");
  await expr.fill("a*x^2");
  await expect(painel.locator('.traco[data-id="1"] .traco-erro')).toBeEmpty();
  // o parâmetro livre a ganhou um slider
  const valorA = painel.locator('.slider[data-nome="a"] .slider-valor');
  await expect(valorA).toBeVisible();
  await valorA.fill("3");
  await valorA.dispatchEvent("change");

  // segundo traço: paramétrica
  await painel.locator('[data-acao="adicionar"]').click();
  const t2 = painel.locator('.traco[data-id="2"]');
  await t2.locator('select[name="tipo"]').selectOption("parametrica");
  await t2.locator('input[name="expr"]').fill("cos(t)");
  await t2.locator('input[name="expr2"]').fill("sin(t)");
  await expect(plot.locator(".scatterlayer .trace")).toHaveCount(2);

  // visão Tabela: F1 = 3x², X2/Y2 da paramétrica
  await painel.locator('[data-vista="tabela"]').click();
  const linhas = painel.locator(".tabela-grafico tbody tr");
  await expect(linhas).toHaveCount(20);
  await expect(painel.locator(".tabela-grafico thead th")).toHaveText(["x / t", "F1", "X2", "Y2"]);
  await expect(linhas.nth(2).locator("td").first()).toHaveText("12");

  // o estado continua lá ao reabrir
  await painel.locator(".fechar").click();
  await page.locator("#abrir-grafico").click();
  await expect(painel.locator('.traco[data-id="1"] input[name="expr"]')).toHaveValue("a*x^2");
  expect(externas).toEqual([]);
});

test("Gráficos: modelo polar, sequência e região", async ({ page }) => {
  const externas = await abrir(page);
  await page.evaluate(() => localStorage.removeItem("calceng.grafico"));
  await page.locator("#abrir-grafico").click();
  const painel = page.locator("#painel-grafico");
  const plot = painel.locator(".plot");

  await painel.locator("select.modelos").selectOption({ label: "Rosácea r = cos(k·θ)" });
  await expect(plot.locator(".polarlayer .trace")).toHaveCount(1);
  await expect(painel.locator('.slider[data-nome="k"]')).toBeVisible();
  await expect(painel.locator(".traco-erro:not(:empty)")).toHaveCount(0);
  const valorK = painel.locator('.slider[data-nome="k"] .slider-valor');
  await valorK.fill("6");
  await valorK.dispatchEvent("change");
  await expect(painel.locator(".grafico-status")).toHaveText("");
  await page.screenshot({ path: "test-results/grafico-polar.png" });

  await painel.locator("select.modelos").selectOption({ label: "Fibonacci" });
  await expect(plot.locator(".scatterlayer .trace")).toHaveCount(1);
  await expect(plot.locator(".scatterlayer .point")).toHaveCount(15);

  await painel.locator("select.modelos").selectOption({ label: "Região entre curvas" });
  await expect(plot.locator(".heatmaplayer image, .imagelayer image")).toHaveCount(2);
  await expect(plot.locator(".contourlayer .contourlevel path").first()).toBeAttached();
  await page.screenshot({ path: "test-results/grafico-regiao.png" });
  expect(externas).toEqual([]);
});

test("F5: matrizes, EDOs, transformadas e triângulos", async ({ page }) => {
  const externas = await abrir(page);
  await expect(await calcular(page, "eigvals([[2, 1], [1, 2]])")).toHaveAttribute("data-exato", "{1, 3}");
  await expect(await calcular(page, "linsys([[1, 1], [1, -1]], [3, 1])")).toHaveAttribute(
    "data-exato",
    "[[2], [1]]",
  );
  await expect(await calcular(page, "desolve(y'' + y = 0, x, y, {1, 0})")).toHaveAttribute(
    "data-exato",
    "cos(x)",
  );
  await expect(await calcular(page, "ilaplace(1/(s^2 + 3s + 2), s, t)")).toHaveAttribute(
    "data-exato",
    "exp(-t) - exp(-2*t)",
  );
  await expect(await calcular(page, "proot({1, 0, 1})")).toHaveAttribute("data-exato", "{-i, i}");
  // apóstrofo fora de desolve é erro (e não abre uma string Python)
  await expect(await calcular(page, "y' + 1")).toHaveClass(/com-erro/);

  // triângulo em graus: os ângulos da resposta seguem a unidade
  await page.locator("#abrir-config").click();
  await page.locator('select[name="angulo"]').selectOption("deg");
  await page.locator("#painel-config .fechar").click();
  await expect(await calcular(page, "triasa(30, 10, 60)")).toHaveAttribute(
    "data-exato",
    "{5, 5*sqrt(3), 10, 30, 60, 90}",
  );

  // EDO digitada no modo Textbook (MathLive escreve y' como y^{\prime})
  await page.locator('[data-entrada="txt"]').click();
  const mf = page.locator("#campo-textbook");
  await mf.evaluate((el) => {
    (el as unknown as { value: string }).value =
      "\\operatorname{desolve}\\left(y^{\\prime}=xy,x,y,\\left\\lbrace1\\right\\rbrace\\right)";
  });
  await mf.focus();
  await page.keyboard.press("Enter");
  await expect(page.locator(".item").last()).toHaveAttribute("data-exato", "exp(x**2/2)");
  expect(externas).toEqual([]);
});

test("Estatística: 1 e 2 variáveis, inferência e probabilidades", async ({ page }) => {
  const externas = await abrir(page);
  await calcular(page, "L1 := {2, 4, 4, 4, 5, 5, 7, 9, 30}");
  await page.locator("#abrir-estatistica").click();
  const dlg = page.locator("#painel-estatistica");
  const resultado = dlg.locator(".est-resultado");

  // 1 variável, com os dados vindos de uma lista da calculadora
  await dlg.locator('[data-aba="uma"]').click();
  await dlg.locator("textarea[name=dados]").fill("L1");
  await expect(resultado).toContainText("Mediana (Med)5");
  await expect(resultado).toContainText("Q38");
  await expect(dlg.locator(".plot")).toHaveCount(2);

  // 2 variáveis: reta e comparação de modelos
  await dlg.locator('[data-aba="duas"]').click();
  await dlg.locator("textarea[name=x]").fill("1 2 3 4 5");
  await dlg.locator("textarea[name=y]").fill("2.1 3.9 6.2 7.8 10.1");
  await expect(dlg.locator(".est-equacao")).toHaveText("y = 1.99*x + 0.05");
  await expect(dlg.locator(".est-modelos")).toContainText("Potência");

  // inferência: teste t de uma média e o intervalo correspondente
  await dlg.locator('[data-aba="inferencia"]').click();
  await dlg.locator("select[name=teste]").selectOption("t1");
  await dlg.locator("select[name=tipo]").selectOption("teste");
  await dlg.locator("input[name=media]").fill("10.3");
  await dlg.locator("input[name=s]").fill("0.5");
  await dlg.locator("input[name=n]").fill("16");
  await dlg.locator("input[name=mu0]").fill("10");
  await expect(dlg.locator(".est-veredito")).toContainText("rejeita H0");
  await expect(resultado).toContainText("gl15");
  await dlg.locator("select[name=tipo]").selectOption("intervalo");
  await expect(dlg.locator(".est-veredito")).toContainText("[10.0335688068, 10.5664311932]");

  // probabilidades: binomial acumulada
  await dlg.locator('[data-aba="probabilidade"]').click();
  await dlg.locator("select[name=distribuicao]").selectOption("binomial");
  await dlg.locator("select[name=modo]").selectOption("menor");
  await dlg.locator("input[name=b]").fill("3");
  await expect(dlg.locator(".est-probabilidade")).toHaveText("P(X ≤ 3) = 0.171875");

  // distribuições novas: Weibull (1 − e^(−1)) e hipergeométrica
  await dlg.locator("select[name=distribuicao]").selectOption("weibull");
  await dlg.locator("input[name=param0]").fill("2");
  await dlg.locator("input[name=b]").fill("1");
  await expect(dlg.locator(".est-probabilidade")).toHaveText("P(X ≤ 1) = 0.632120558829");
  await dlg.locator("select[name=distribuicao]").selectOption("hipergeometrica");
  await expect(dlg.locator(".est-probabilidade")).toHaveText("P(X ≤ 1) = 0.741899979233");
  await dlg.locator("select[name=distribuicao]").selectOption("binomial");

  // erro aparece no status, sem quebrar o painel
  await dlg.locator("input[name=param1]").fill("2");
  await expect(dlg.locator(".grafico-status")).toContainText("0 ≤ p ≤ 1");
  expect(externas).toEqual([]);
});

test("Finanças: TVM, amortização, fluxo de caixa e taxas", async ({ page }) => {
  const externas = await abrir(page);
  const item = await calcular(page, "tvmpmt(360, 9, 200000, 0, 12)");
  await expect(item).toContainText("-1609.24523389");
  await page.locator("#abrir-financas").click();
  const dlg = page.locator("#painel-financas");
  const resultado = dlg.locator(".est-resultado");

  // TVM: resolve PMT, depois N a partir do PMT encontrado
  await dlg.locator('[data-aba="tvm"]').click();
  await dlg.locator("input[name=n]").fill("30*12");
  await dlg.locator('input[name=resolver][value="pmt"]').check();
  await expect(dlg.locator("input[name=pmt]")).toHaveValue("-1609.2452338896");
  await expect(resultado).toContainText("Juros totais379 328.28");
  await expect(dlg.locator(".plot")).toHaveCount(2);
  await dlg.locator('input[name=resolver][value="n"]').check();
  await expect(dlg.locator("input[name=n]")).toHaveValue("360");

  // amortização SAC: amortização constante
  await dlg.locator('[data-aba="amort"]').click();
  await dlg.locator("select[name=sistema]").selectOption("sac");
  await dlg.locator("input[name=pv]").fill("1000");
  await dlg.locator("input[name=i]").fill("2");
  await dlg.locator("input[name=n]").fill("4");
  await expect(resultado).toContainText("Total de juros50.00");
  await expect(dlg.locator(".fin-amortizacao tbody tr")).toHaveCount(5);

  // fluxo de caixa
  await dlg.locator('[data-aba="fluxo"]').click();
  await dlg.locator("textarea[name=fluxos]").fill("-1000 300 400 500");
  await dlg.locator("input[name=taxa]").fill("10");
  await expect(dlg.locator(".est-veredito")).toContainText("inviável");
  await expect(resultado).toContainText("TIR8.8963395 %");
  await expect(resultado).toContainText("Payback simples2.6 períodos");

  // taxas: 12 % a.a. nominal capitalizada mensalmente = 1 % a.m.
  await dlg.locator('[data-aba="taxas"]').click();
  await dlg.locator("input[name=taxa]").fill("12");
  await dlg.locator("select[name=tipo]").selectOption("nominal");
  await dlg.locator("select[name=periodo]").selectOption("ano");
  await dlg.locator("select[name=capitalizacao]").selectOption("mes");
  await expect(dlg.locator(".fin-taxas")).toContainText("ao mês1 %");
  await expect(dlg.locator(".fin-taxas")).toContainText("ao ano12.68250301 %");

  // erro no status
  await dlg.locator("input[name=taxa]").fill("abc");
  await expect(dlg.locator(".grafico-status")).toHaveClass(/erro/);
  expect(externas).toEqual([]);
});

test("Planilha: fórmulas, erros e exportar para a calculadora", async ({ page }) => {
  const externas = await abrir(page);
  await page.locator("#abrir-planilha").click();
  const dlg = page.locator("#painel-planilha");
  const celula = (r: string) => dlg.locator(`td[data-ref="${r}"]`);
  // exemplo inicial: potência P = R·I² e total
  await expect(celula("C2")).toHaveText("25");
  await expect(celula("C6")).toHaveText("43.45");
  // digitar: número, fórmula com referência e erro
  await celula("E1").click();
  await page.keyboard.type("5");
  await page.keyboard.press("Enter");
  await page.keyboard.type("=E1^2/3");
  await page.keyboard.press("Enter");
  await expect(celula("E2")).toHaveText("25/3");
  await dlg.locator("button[name=exibir]").click();
  await expect(celula("E2")).toHaveText("8.33333333333");
  await page.keyboard.type("=E1+");
  await page.keyboard.press("Enter");
  await expect(celula("E3")).toHaveText("#ERRO");
  // Ctrl+D preenche para baixo ajustando a referência relativa (E1 → E2)
  await celula("G1").click();
  await page.keyboard.type("=E1*10");
  await page.keyboard.press("Enter");
  await celula("G1").click();
  await celula("G2").click({ modifiers: ["Shift"] });
  await page.keyboard.press("Control+d");
  await expect(celula("G2")).toHaveText("83.3333333333");
  await celula("G2").click();
  await expect(dlg.locator("input[name=formula]")).toHaveValue("=E2*10");
  // exportar intervalo
  await dlg.locator("input[name=intervalo]").fill("A2:A4");
  await dlg.locator("input[name=variavel]").fill("R1");
  await dlg.getByRole("button", { name: "→ Variável" }).click();
  await expect(dlg.locator(".grafico-status")).toContainText("R1 := {100, 220, 470}");
  await dlg.locator(".fechar").click();
  const item = await calcular(page, "sum(R1)");
  await expect(item).toContainText("790");
  expect(externas).toEqual([]);
});

test("Geometria: pontos, segmento, arrastar e guardar na calculadora", async ({ page }) => {
  const externas = await abrir(page);
  await page.locator("#abrir-geometria").click();
  const dlg = page.locator("#painel-geometria");
  await dlg.getByRole("button", { name: "Limpar" }).click();
  const svg = dlg.locator("svg.geo-svg");
  const caixa = (await svg.boundingBox())!;
  const cx = caixa.x + caixa.width / 2, cy = caixa.y + caixa.height / 2; // prettier-ignore
  await dlg.locator('[data-ferramenta="ponto"]').click();
  await page.mouse.click(cx - 100, cy); // (−2, 0)
  await page.mouse.click(cx + 100, cy - 100); // (2, 2)
  await dlg.locator('[data-ferramenta="segmento"]').click();
  await page.mouse.click(cx - 100, cy);
  await page.mouse.click(cx + 100, cy - 100);
  const lista = dlg.locator(".geo-lista");
  await expect(lista).toContainText("A = (−2, 0)");
  await expect(lista).toContainText("a = 4.4721 (segmento AB)");
  // arrastar B para (2, 0)
  await dlg.locator('[data-ferramenta="mover"]').click();
  await page.mouse.move(cx + 100, cy - 100);
  await page.mouse.down();
  await page.mouse.move(cx + 100, cy - 50, { steps: 4 });
  await page.mouse.move(cx + 100, cy, { steps: 4 });
  await page.mouse.up();
  await expect(lista).toContainText("a = 4 (segmento AB)");
  // mediatriz de AB: x = 0
  await dlg.locator('[data-ferramenta="mediatriz"]').click();
  await page.mouse.click(cx - 100, cy);
  await page.mouse.click(cx + 100, cy);
  await expect(lista).toContainText("b: x = 0");
  await lista.locator("li").first().getByRole("button", { name: "→" }).click();
  await expect(dlg.locator(".geo-dica")).toContainText("A := [[-2], [0]]");
  expect(externas).toEqual([]);
});

test("Geometria: criar objetos digitando as coordenadas", async ({ page }) => {
  const externas = await abrir(page);
  await page.locator("#abrir-geometria").click();
  const dlg = page.locator("#painel-geometria");
  await dlg.getByRole("button", { name: "Limpar" }).click();
  const modelo = dlg.locator("#geo-modelo");
  const campo = dlg.locator("#geo-coordenadas");
  const lista = dlg.locator(".geo-lista");
  const criar = async (tipo: string, texto: string) => {
    await modelo.selectOption(tipo);
    await campo.fill(texto);
    await campo.press("Enter");
  };

  await criar("ponto", "(1.5, -2)");
  await expect(lista).toContainText("A = (1.5, −2)");
  await criar("ponto", "P = (sqrt(2), 1/2)");
  await expect(lista).toContainText("P = (1.4142, 0.5)");
  await criar("segmento", "(0, 0) (3, 4)");
  await expect(lista).toContainText("a = 5 (segmento BC)");
  await criar("circulo_r", "(1, 2) 3");
  await expect(lista).toContainText("(x − 1)² + (y − 2)² = 9  (r = 3)");
  await criar("poligono", "(0, 0) (4, 0) (4, 3)");
  await expect(lista).toContainText("área = 6, perímetro = 12");
  await criar("distancia", "A P");
  await expect(lista).toContainText("= 2.5015");
  await criar("equacao", "y = 2x + 1");
  await expect(lista).toContainText("x − 0.5y = −0.5");
  await criar("equacao", "x^2 + y^2 - 4x = 5");
  await expect(lista).toContainText("(x − 2)² + y² = 9  (r = 3)");

  // erro explicado, sem criar nada pela metade
  const antes = await lista.locator("li").count();
  await criar("segmento", "(0, 0) Z");
  await expect(dlg.locator(".geo-dica")).toContainText("não existe objeto chamado Z");
  await criar("circulo_r", "(9, 9) -1");
  await expect(dlg.locator(".geo-dica")).toContainText("raio deve ser positivo");
  expect(await lista.locator("li").count()).toBe(antes);

  // editar as coordenadas de um ponto na janela Álgebra: o que depende dele acompanha
  await lista.locator("li", { hasText: "A = (1.5" }).getByRole("button", { name: "✎" }).click();
  await dlg.getByLabel("x de A").fill("1,4142");
  await dlg.getByLabel("y de A").fill("3");
  await dlg.getByLabel("y de A").press("Enter");
  await expect(lista).toContainText("A = (1.4142, 3)");
  await expect(lista).toContainText("= 2.5");
  await page.keyboard.press("Control+z");
  await expect(lista).toContainText("A = (1.5, −2)");
  expect(externas).toEqual([]);
});

test("teclado virtual: páginas de cálculo, estatística e probabilidade", async ({ page }) => {
  const externas = await abrir(page);
  const campo = page.locator("#expressao");
  const tecla = (rotulo: string) => page.locator(".tecla", { hasText: new RegExp(`^${rotulo}$`) });
  const aba = (nome: string) => page.locator(".teclado-abas button", { hasText: nome });
  const ultimo = page.locator(".item").last();

  // em tela larga o teclado fica ao lado do histórico, com os números sempre à mão
  const teclado = (await page.locator("#teclado").boundingBox())!;
  const historico = (await page.locator("#historico").boundingBox())!;
  expect(teclado.x).toBeGreaterThanOrEqual(historico.x + historico.width - 1);
  await expect(tecla("7")).toBeVisible();

  await aba("Cálc").click();
  await expect(tecla("7")).toBeVisible();
  await tecla("taylor").click();
  await expect(campo).toHaveValue("taylor(, x, 0, 5)");
  await expect(page.locator(".teclado-dica")).toContainText("taylor(f, x, a, n)");
  await page.keyboard.type("sin(x)");
  await tecla("↵").click();
  await expect(ultimo).toHaveAttribute("data-exato", "x**5/120 - x**3/6 + x");

  await aba("Estat").click();
  await tecla("x̄").click();
  for (const t of ["2", ",", "4", ",", "9"]) await tecla(t === "," ? "," : t).click();
  await expect(campo).toHaveValue("mean({2, 4, 9})");
  await tecla("⌫").click();
  await tecla("6").click();
  await tecla("↵").click();
  await expect(ultimo).toHaveAttribute("data-exato", "4");

  await aba("Prob").click();
  await tecla("nCr").click();
  await page.keyboard.type("5, 2");
  await tecla("↵").click();
  await expect(ultimo).toHaveAttribute("data-exato", "10");

  // AC limpa a linha; ◀ anda com o cursor
  await campo.fill("12");
  await tecla("◀").click();
  await tecla("3").click();
  await expect(campo).toHaveValue("132");
  await tecla("AC").click();
  await expect(campo).toHaveValue("");

  // funções novas de cálculo e probabilidade pelo campo de texto
  for (const [expr, valor] of [
    ["fmin(x^2 - 4x, x, 0, 5)", "{2, -4}"],
    ["critpoints(x^3 - 3x, x)", "[[-1, 2, -1], [1, -2, 1]]"],
    ["dblint(x*y, x, 0, y, y, 0, 1)", "1/8"],
    ["bayes({1/100, 99/100}, {95/100, 5/100})", "{19/118, 99/118}"],
    ["fivenum({1, 2, 3, 4, 5, 6, 7, 8})", "{1, 5/2, 9/2, 13/2, 8}"],
  ])
    await expect(await calcular(page, expr)).toHaveAttribute("data-exato", valor);
  expect(externas).toEqual([]);
});

test("Programas: função Python vira função da calculadora e sobrevive à recarga", async ({ page }) => {
  const externas = await abrir(page);
  await page.locator("#abrir-programas").click();
  const dlg = page.locator("#painel-programas");
  await dlg.locator("input[name=nome]").fill("teste");
  await dlg.locator("textarea[name=codigo]").fill("def dobro(x):\n    return 2*x\n\nprint(dobro(21))\n");
  await dlg.locator("button[name=executar]").click();
  await expect(dlg.locator(".prog-print")).toHaveText("42\n");
  await expect(dlg.locator(".prog-lista")).toContainText("teste");
  // erro aponta a linha
  await dlg.locator("textarea[name=codigo]").fill("def dobro(x):\n    return 2*x\n\nprint(1/0)\n");
  await dlg.locator("button[name=executar]").click();
  await expect(dlg.locator(".prog-erro")).toHaveText("linha 4: ZeroDivisionError: division by zero");
  await dlg.locator("textarea[name=codigo]").fill("def dobro(x):\n    return 2*x\n");
  await dlg.locator("button[name=executar]").click();
  await dlg.getByRole("button", { name: "dobro(x)" }).click();
  await expect(page.locator("#expressao")).toHaveValue("dobro(");
  let item = await calcular(page, "dobro(4)");
  await expect(item).toContainText("8");
  await page.reload();
  await expect(page.locator("#abrir-programas")).toBeEnabled({ timeout: 90_000 });
  item = await calcular(page, "dobro(x+1)");
  await expect(item).toContainText("2x+2");
  expect(externas).toEqual([]);
});

test("celular: sem rolagem lateral e painéis em tela cheia", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  const externas = await abrir(page);
  const largura = () => page.evaluate(() => document.documentElement.scrollWidth);
  expect(await largura()).toBeLessThanOrEqual(390);
  await expect(page.locator("#calcular")).toBeInViewport();
  // no celular o teclado fica embaixo da entrada e a aba 123 alterna números e funções
  await expect(page.locator(".tecla", { hasText: /^7$/ })).toBeInViewport();
  await page.locator(".teclado-abas button", { hasText: "Cálc" }).click();
  await expect(page.locator(".tecla", { hasText: /^7$/ })).toBeHidden();
  await expect(page.locator(".tecla", { hasText: "taylor" })).toBeInViewport();
  await expect(page.locator(".tecla", { hasText: "⌫" })).toBeInViewport();
  await page.locator(".teclado-abas button", { hasText: "123" }).click();
  await expect(page.locator(".tecla", { hasText: /^7$/ })).toBeInViewport();
  expect(await largura()).toBeLessThanOrEqual(390);
  for (const id of ["abrir-financas", "abrir-geometria", "abrir-programas", "abrir-planilha"]) {
    await page.locator(`#${id}`).scrollIntoViewIfNeeded();
    await page.locator(`#${id}`).click();
    const dlg = page.locator("dialog[open]");
    const caixa = (await dlg.boundingBox())!;
    expect(caixa.width).toBeGreaterThanOrEqual(388);
    await expect(dlg.locator(".fechar")).toBeInViewport();
    await dlg.locator(".fechar").click();
    expect(await largura()).toBeLessThanOrEqual(390);
  }
  expect(externas).toEqual([]);
});
