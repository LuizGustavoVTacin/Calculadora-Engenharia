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

test("Solve: Friis para qualquer variável", async ({ page }) => {
  const externas = await abrir(page);
  await page.locator("#abrir-solve").click();
  const painel = page.locator("#painel-solve");
  await painel.locator('select[name="formula"]').selectOption("friis");
  for (const [nome, valor] of [["Pt", "20"], ["Gt", "12"], ["Gr", "3"], ["d", "1k"], ["f", "2.4G"]]) {
    await painel.locator(`input[name="${nome}"]`).fill(valor);
  }
  await painel.locator("button", { hasText: "Resolver" }).click();
  const solucao = painel.locator(".solve-solucao").first();
  await expect(solucao).toHaveAttribute("data-valor", /^-65\.0520080/);
  await expect(painel.locator('input[name="Pr"]')).toHaveValue(/^-65\.0520080/);

  // agora resolve para a distância: marca d como incógnita (o valor dela é ignorado)
  await painel.locator('tr[data-variavel="d"] input[type="radio"]').check();
  await painel.locator("button", { hasText: "Resolver" }).click();
  await expect(painel.locator(".solve-solucao").first()).toHaveAttribute("data-valor", /^(999\.99999|1000)/);

  await painel.locator(".solve-solucao button", { hasText: "Guardar em d" }).click();
  await expect(painel.locator(".solve-solucao button", { hasText: "Guardado" })).toBeVisible();
  await painel.locator(".fechar").click();

  // a solução entrou no histórico e a variável pode ser usada
  await expect(page.locator(".item").last()).toContainText(/^Solve Equação de Friis.*: d/);
  const r = await calcular(page, "round(d)");
  await expect(r).toHaveAttribute("data-exato", "1000");
  expect(externas).toEqual([]);
});

test("funções de RF no modo algébrico", async ({ page }) => {
  await abrir(page);
  await expect(await calcular(page, "zin(100, 50, 1/4)")).toHaveAttribute("data-exato", "25");
  await expect(await calcular(page, "round(hata(900, 30, 1.5, 1), 1)")).toHaveAttribute("data-aproximado", "126.4");
  await expect(await calcular(page, "vswr2gamma(2)")).toHaveAttribute("data-exato", "1/3");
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
  await painel.locator('select[name="formula"]').selectOption("fresnel");
  for (const [nome, valor] of [["n", "1"], ["d1", "5k"], ["d2", "5k"], ["f", "2.4G"]]) {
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

test("Gráficos: modelo de arranjo em polar (dB), sequência e região", async ({ page }) => {
  const externas = await abrir(page);
  await page.evaluate(() => localStorage.removeItem("calceng.grafico"));
  await page.locator("#abrir-grafico").click();
  const painel = page.locator("#painel-grafico");
  const plot = painel.locator(".plot");

  await painel.locator("select.modelos").selectOption({ label: "Dolph-Chebyshev × uniforme (dB)" });
  await expect(plot.locator(".polarlayer .trace")).toHaveCount(2);
  for (const nome of ["N", "R", "d", "β"]) await expect(painel.locator(`.slider[data-nome="${nome}"]`)).toBeVisible();
  await expect(painel.locator(".traco-erro:not(:empty)")).toHaveCount(0);
  const valorN = painel.locator('.slider[data-nome="N"] .slider-valor');
  await valorN.fill("16");
  await valorN.dispatchEvent("change");
  await expect(painel.locator(".grafico-status")).toHaveText("");
  await page.screenshot({ path: "test-results/grafico-arranjo.png" });

  await painel.locator("select.modelos").selectOption({ label: "Fibonacci" });
  await expect(plot.locator(".scatterlayer .trace")).toHaveCount(1);
  await expect(plot.locator(".scatterlayer .point")).toHaveCount(15);

  await painel.locator("select.modelos").selectOption({ label: "Região entre curvas" });
  await expect(plot.locator(".heatmaplayer image, .imagelayer image")).toHaveCount(2);
  await expect(plot.locator(".contourlayer .contourlevel path").first()).toBeAttached();
  await page.screenshot({ path: "test-results/grafico-regiao.png" });
  expect(externas).toEqual([]);
});

// Quadripolo de teste em Touchstone 1.1 (ordem 11 21 12 22), com bloco de ruído no fim.
const S2P = `! FET de teste
# GHz S MA R 50
2 0.80 -90 3.10 110 0.04 40 0.75 -45
4 0.72 -116 2.60 76 0.03 57 0.73 -54
6 0.65 -140 2.10 50 0.03 60 0.70 -70
! dados de ruído
2 0.5 0.6 60 0.3
4 0.7 0.5 120 0.25
`;

test("Micro-ondas: Smith, Touchstone e amplificador", async ({ page }) => {
  const externas = await abrir(page);
  await page.evaluate(() => localStorage.removeItem("calceng.redes"));
  await page.locator("#abrir-redes").click();
  const painel = page.locator("#painel-redes");

  // carta de Smith: carga padrão 60 − j80 Ω
  const p1 = painel.locator('.traco[data-id="1"]');
  await expect(p1.locator(".tabela-resultado")).toContainText("1.2 − 1.6j");
  await expect(p1.locator(".tabela-tocos tr")).toHaveCount(3); // cabeçalho + 2 soluções
  await expect(painel.locator(".plot .main-svg").first()).toBeAttached();
  await p1.locator('input[name="valor"]').fill("50");
  await expect(p1.locator(".tabela-resultado")).toContainText("VSWR1");
  await p1.locator('input[name="valor"]').fill("x x");
  await expect(p1.locator(".traco-erro")).toContainText("Erro");

  // Touchstone lido no aparelho
  await painel.locator('[data-aba="touchstone"]').click();
  await painel.locator('input[name="arquivo"]').setInputFiles({
    name: "fet.s2p", mimeType: "text/plain", buffer: Buffer.from(S2P),
  }); // prettier-ignore
  await expect(painel.locator(".ts-info")).toContainText("2 a 6 GHz");
  await expect(painel.locator(".plot")).toHaveCount(3);
  await painel.locator('input[name="frequencia"]').fill("1");
  await expect(painel.locator(".ts-frequencia output")).toHaveText("4 GHz");
  await expect(painel.locator(".ts-frequencia")).toContainText("MAG");

  // leva os parâmetros de 4 GHz (Pozar, exemplo 12.3) ao amplificador
  await painel.locator("button", { hasText: "Projetar amplificador" }).click();
  await expect(painel.locator('input[name="s21"]')).toHaveValue("2.6∠76°");
  await expect(painel.locator(".amp-veredito")).toContainText("Incondicionalmente estável");
  await expect(painel.locator(".amp-resultado")).toContainText("MAG (ganho máximo disponível)16.71019");
  await page.screenshot({ path: "test-results/amplificador.png" });

  // transistor potencialmente instável (Pozar, exemplo 12.2)
  for (const [p, v] of [["s11", "0.869∠-159°"], ["s12", "0.031∠-9°"], ["s21", "4.25∠61°"], ["s22", "0.507∠-117°"]]) {
    await painel.locator(`input[name="${p}"]`).fill(v);
  }
  await expect(painel.locator(".amp-veredito")).toContainText("Potencialmente instável");
  await expect(painel.locator(".amp-resultado")).toContainText("MSG");
  await page.screenshot({ path: "test-results/amplificador-instavel.png" });

  // ao reabrir, volta na mesma aba com o mesmo arquivo
  await painel.locator(".fechar").click();
  await page.locator("#abrir-redes").click();
  await expect(painel.locator('[data-aba="amplificador"]')).toHaveAttribute("aria-selected", "true");
  await painel.locator('[data-aba="touchstone"]').click();
  await expect(painel.locator(".ts-info")).toContainText("fet.s2p");
  await page.screenshot({ path: "test-results/touchstone.png" });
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
  await lista.locator("li").first().locator("button").click();
  await expect(dlg.locator(".geo-dica")).toContainText("A := [[-2], [0]]");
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
