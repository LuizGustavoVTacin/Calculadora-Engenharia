// Painel de estatística: 1 variável (resumo, histograma, box plot), 2 variáveis (dispersão,
// ajustes e resíduos), inferência (testes e intervalos, com a região crítica no gráfico)
// e probabilidades (P(X ≤ b), P(X ≥ a), P(a ≤ X ≤ b) e inversa).
//
// Os dados aceitam números separados por espaço, vírgula, ponto e vírgula ou linha, ou uma
// expressão da calculadora que dê uma lista (L1, seq(k^2, k, 1, 10)…).

import * as estado from "./estado";
import { carregarPlotly, corSlot, css, formatar } from "./grafico";
import type { Motor } from "./motor";
import type { LinhaResumo, RespostaInferencia, RespostaProbabilidade } from "./tipos";

type Plotly = Awaited<ReturnType<typeof carregarPlotly>>;
type Aba = "uma" | "duas" | "inferencia" | "probabilidade";

interface EstadoEstatistica {
  aba: Aba;
  uma: { dados: string; frequencias: string; classes: string };
  duas: { x: string; y: string; modelo: string };
  inferencia: {
    teste: string;
    tipo: "teste" | "intervalo";
    cauda: string;
    alfa: string;
    confianca: string;
    agrupado: boolean;
    campos: Record<string, Record<string, string>>; // por teste
  };
  probabilidade: { distribuicao: string; params: Record<string, string[]>; modo: string; a: string; b: string; p: string };
}

function padrao(): EstadoEstatistica {
  return {
    aba: "uma",
    uma: { dados: "2 4 4 4 5 5 7 9", frequencias: "", classes: "" },
    duas: { x: "1 2 3 4 5", y: "2.1 3.9 6.2 7.8 10.1", modelo: "linear" },
    inferencia: {
      teste: "t1",
      tipo: "teste",
      cauda: "0",
      alfa: "0.05",
      confianca: "0.95",
      agrupado: false,
      campos: {},
    },
    probabilidade: { distribuicao: "normal", params: {}, modo: "entre", a: "-1.96", b: "1.96", p: "0.975" },
  };
}

// ------------------------------------------------------------------ definições

interface Campo {
  chave: string;
  rotulo: string;
  texto?: boolean; // área de texto (dados)
  dica?: string;
  so?: "teste" | "intervalo";
  padrao?: string;
}

interface Teste {
  nome: string;
  campos: Campo[];
  hipotese: string; // parâmetro da hipótese (μ, p, β…)
  referencia: string; // valor de H0 (μ0, 0…)
  soTeste?: boolean;
  agrupado?: boolean;
}

const DADOS_OPCIONAIS = "opcional: os dados (no lugar de x̄, s, n)";

const TESTES: Record<string, Teste> = {
  z1: {
    nome: "Z: 1 média (σ conhecido)",
    hipotese: "μ",
    referencia: "μ0",
    campos: [
      { chave: "media", rotulo: "x̄", padrao: "52" },
      { chave: "sigma", rotulo: "σ", padrao: "6" },
      { chave: "n", rotulo: "n", padrao: "36" },
      { chave: "mu0", rotulo: "μ0", so: "teste", padrao: "50" },
    ],
  },
  t1: {
    nome: "T: 1 média",
    hipotese: "μ",
    referencia: "μ0",
    campos: [
      { chave: "dados", rotulo: "Amostra", texto: true, dica: DADOS_OPCIONAIS },
      { chave: "media", rotulo: "x̄", padrao: "10.3" },
      { chave: "s", rotulo: "s", padrao: "0.5" },
      { chave: "n", rotulo: "n", padrao: "16" },
      { chave: "mu0", rotulo: "μ0", so: "teste", padrao: "10" },
    ],
  },
  z2: {
    nome: "Z: 2 médias (σ conhecidos)",
    hipotese: "μ1 − μ2",
    referencia: "0",
    campos: [
      { chave: "media1", rotulo: "x̄1", padrao: "5.2" },
      { chave: "sigma1", rotulo: "σ1", padrao: "1" },
      { chave: "n1", rotulo: "n1", padrao: "40" },
      { chave: "media2", rotulo: "x̄2", padrao: "4.8" },
      { chave: "sigma2", rotulo: "σ2", padrao: "1.2" },
      { chave: "n2", rotulo: "n2", padrao: "50" },
    ],
  },
  t2: {
    nome: "T: 2 médias",
    hipotese: "μ1 − μ2",
    referencia: "0",
    agrupado: true,
    campos: [
      { chave: "dados1", rotulo: "Amostra 1", texto: true, dica: DADOS_OPCIONAIS },
      { chave: "dados2", rotulo: "Amostra 2", texto: true, dica: DADOS_OPCIONAIS },
      { chave: "media1", rotulo: "x̄1", padrao: "5.35" },
      { chave: "s1", rotulo: "s1", padrao: "0.42" },
      { chave: "n1", rotulo: "n1", padrao: "4" },
      { chave: "media2", rotulo: "x̄2", padrao: "4.425" },
      { chave: "s2", rotulo: "s2", padrao: "0.33" },
      { chave: "n2", rotulo: "n2", padrao: "4" },
    ],
  },
  p1: {
    nome: "Z: 1 proporção",
    hipotese: "p",
    referencia: "p0",
    campos: [
      { chave: "x", rotulo: "x (sucessos)", padrao: "58" },
      { chave: "n", rotulo: "n", padrao: "100" },
      { chave: "p0", rotulo: "p0", so: "teste", padrao: "0.5" },
    ],
  },
  p2: {
    nome: "Z: 2 proporções",
    hipotese: "p1 − p2",
    referencia: "0",
    campos: [
      { chave: "x1", rotulo: "x1", padrao: "45" },
      { chave: "n1", rotulo: "n1", padrao: "100" },
      { chave: "x2", rotulo: "x2", padrao: "30" },
      { chave: "n2", rotulo: "n2", padrao: "100" },
    ],
  },
  chi2gof: {
    nome: "χ²: aderência",
    hipotese: "",
    referencia: "",
    soTeste: true,
    campos: [
      { chave: "observados", rotulo: "Observados", texto: true, padrao: "18 22 20 40" },
      { chave: "esperados", rotulo: "Esperados (contagens ou probabilidades)", texto: true, padrao: "0.25 0.25 0.25 0.25" },
    ],
  },
  chi2ind: {
    nome: "χ²: independência",
    hipotese: "",
    referencia: "",
    soTeste: true,
    campos: [{ chave: "tabela", rotulo: "Tabela (uma linha por categoria)", texto: true, padrao: "20 30\n30 20" }],
  },
  slope: {
    nome: "T: inclinação da regressão",
    hipotese: "β",
    referencia: "0",
    campos: [
      { chave: "x", rotulo: "X", texto: true, padrao: "1 2 3 4 5" },
      { chave: "y", rotulo: "Y", texto: true, padrao: "2.1 3.9 6.2 7.8 10.1" },
    ],
  },
};

interface Distribuicao {
  nome: string;
  params: [string, string][]; // [rótulo, padrão]
  discreta?: boolean;
}

const DISTRIBUICOES: Record<string, Distribuicao> = {
  normal: { nome: "Normal", params: [["μ", "0"], ["σ", "1"]] },
  t: { nome: "t de Student", params: [["ν (gl)", "10"]] },
  chi2: { nome: "Qui-quadrado", params: [["k (gl)", "5"]] },
  f: { nome: "F de Snedecor", params: [["d1", "5"], ["d2", "10"]] },
  exponencial: { nome: "Exponencial", params: [["λ", "1"]] },
  uniforme: { nome: "Uniforme", params: [["a", "0"], ["b", "1"]] },
  rayleigh: { nome: "Rayleigh", params: [["σ", "1"]] },
  rice: { nome: "Rice", params: [["ν", "1"], ["σ", "1"]] },
  binomial: { nome: "Binomial", params: [["n", "10"], ["p", "0.5"]], discreta: true },
  poisson: { nome: "Poisson", params: [["λ", "3"]], discreta: true },
  geometrica: { nome: "Geométrica", params: [["p", "0.2"]], discreta: true },
};

const MODOS: [string, string][] = [
  ["menor", "P(X ≤ b)"],
  ["maior", "P(X ≥ a)"],
  ["entre", "P(a ≤ X ≤ b)"],
  ["inversa", "Inversa: x com P(X ≤ x) = p"],
];

const MODELOS: [string, string][] = [
  ["linear", "Linear: m·x + b"],
  ["quadratico", "Quadrático"],
  ["cubico", "Cúbico"],
  ["exponencial", "Exponencial: a·e^(b·x)"],
  ["logaritmico", "Logarítmico: a + b·ln x"],
  ["potencia", "Potência: a·x^b"],
];

// ------------------------------------------------------------------ utilidades

const fx = (v: number | string | null | undefined) =>
  v === null || v === undefined ? "—" : typeof v === "string" ? v : formatar(v);

function tabela(linhas: LinhaResumo[], classe = "tabela-resultado"): HTMLTableElement {
  const t = document.createElement("table");
  t.className = classe;
  for (const l of linhas) {
    const tr = document.createElement("tr");
    const th = document.createElement("th");
    th.scope = "row";
    th.textContent = l.simbolo && l.simbolo !== l.rotulo ? `${l.rotulo} (${l.simbolo})` : l.rotulo;
    const td = document.createElement("td");
    td.textContent = fx(l.valor);
    tr.append(th, td);
    t.append(tr);
  }
  return t;
}

function tema() {
  return { texto: css("--texto"), suave: css("--suave"), borda: css("--borda"), fundo: css("--painel") };
}

function layoutBase(extra: Record<string, unknown> = {}): Record<string, unknown> {
  const t = tema();
  return {
    paper_bgcolor: t.fundo,
    plot_bgcolor: t.fundo,
    font: { color: t.texto, family: "system-ui, Segoe UI, Roboto, sans-serif", size: 12 },
    margin: { l: 56, r: 16, t: 72, b: 44 },
    // título no alto do quadro e a legenda logo acima da área do gráfico, sem se cruzarem
    legend: { orientation: "h", x: 0, y: 1.01, yanchor: "bottom", bgcolor: "rgba(0,0,0,0)" },
    hoverlabel: { bgcolor: t.fundo, bordercolor: t.borda, font: { color: t.texto } },
    bargap: 0,
    ...extra,
  };
}

function eixo(titulo: string, extra: Record<string, unknown> = {}): Record<string, unknown> {
  const t = tema();
  return {
    title: { text: titulo, font: { size: 12 } },
    color: t.suave, gridcolor: t.borda, zerolinecolor: t.suave, linecolor: t.borda, automargin: true,
    ...extra,
  }; // prettier-ignore
}

const titulo = (texto: string) => ({
  text: texto, font: { size: 13 }, x: 0, xanchor: "left", xref: "paper",
  y: 1, yref: "container", yanchor: "top", pad: { t: 10 },
}); // prettier-ignore

/** Teto do eixo y que ignora o pico infinito da densidade em zero (χ² com gl ≤ 2). */
function tetoDensidade(x: number[], y: number[]): number {
  const lo = x[0], hi = x[x.length - 1]; // prettier-ignore
  const visiveis = y.filter((_, i) => x[i] >= lo + 0.03 * (hi - lo));
  return Math.max(...(visiveis.length ? visiveis : y)) * 1.1;
}
const CONFIG = { responsive: true, displaylogo: false, modeBarButtonsToRemove: ["select2d", "lasso2d"] };

/** Cor com transparência, para áreas sombreadas. */
function translucida(hex: string, alfa: number): string {
  const n = parseInt(hex.slice(1), 16);
  return `rgba(${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255}, ${alfa})`;
}

// ------------------------------------------------------------------ painel

export function abrirEstatistica({ motor }: { motor: Motor }): void {
  document.getElementById("painel-estatistica")?.remove();
  const salvo = estado.estadoEstatistica() as Partial<EstadoEstatistica>;
  const base = padrao();
  const est: EstadoEstatistica = {
    ...base,
    ...salvo,
    uma: { ...base.uma, ...salvo.uma },
    duas: { ...base.duas, ...salvo.duas },
    inferencia: { ...base.inferencia, ...salvo.inferencia },
    probabilidade: { ...base.probabilidade, ...salvo.probabilidade },
  };
  const salvar = () => estado.salvarEstadoEstatistica(est);

  const dlg = document.createElement("dialog");
  dlg.id = "painel-estatistica";
  dlg.className = "painel painel-grafico";
  dlg.innerHTML = `
    <header>
      <h2>Estatística</h2>
      <div class="segmentado" role="tablist" aria-label="Ferramenta">
        <button type="button" data-aba="uma">1 variável</button>
        <button type="button" data-aba="duas">2 variáveis</button>
        <button type="button" data-aba="inferencia">Inferência</button>
        <button type="button" data-aba="probabilidade">Probabilidades</button>
      </div>
      <button type="button" class="fechar" title="Fechar">×</button>
    </header>
    <div class="grafico-corpo">
      <aside class="grafico-lateral"></aside>
      <section class="grafico-area">
        <div class="grafico-status" role="status"></div>
        <div class="plots"></div>
      </section>
    </div>`;
  document.body.append(dlg);

  const lateral = dlg.querySelector<HTMLElement>(".grafico-lateral")!;
  const status = dlg.querySelector<HTMLDivElement>(".grafico-status")!;
  const areaPlots = dlg.querySelector<HTMLDivElement>(".plots")!;
  let plotly: Plotly | null = null;

  const plots = () => [...areaPlots.querySelectorAll<HTMLDivElement>(".plot")];
  const redimensionar = () => plotly && plots().forEach((p) => plotly!.Plots.resize(p));
  window.addEventListener("resize", redimensionar);
  dlg.querySelector(".fechar")!.addEventListener("click", () => dlg.close());
  dlg.addEventListener("close", () => {
    clearTimeout(timer);
    if (plotly) plots().forEach((p) => plotly!.purge(p));
    window.removeEventListener("resize", redimensionar);
    dlg.remove();
  });

  function mostrarStatus(texto: string, erro = false): void {
    status.textContent = texto;
    status.classList.toggle("erro", erro);
  }

  function areas(n: number): HTMLDivElement[] {
    const atuais = plots();
    if (atuais.length !== n) {
      if (plotly) atuais.forEach((p) => plotly!.purge(p));
      areaPlots.replaceChildren(
        ...Array.from({ length: n }, () => Object.assign(document.createElement("div"), { className: "plot" })),
      );
    }
    areaPlots.dataset.quantos = String(n);
    return plots();
  }

  async function desenhar(alvo: HTMLDivElement, dados: object[], layout: object): Promise<void> {
    plotly ??= await carregarPlotly();
    await plotly.react(alvo, dados, layout, CONFIG);
  }

  function campo(rotulo: string, controle: HTMLElement, dica = ""): HTMLLabelElement {
    const l = document.createElement("label");
    l.className = "campo";
    const s = document.createElement("span");
    s.textContent = rotulo;
    l.append(s, controle);
    if (dica) {
      const d = document.createElement("small");
      d.className = "campo-dica";
      d.textContent = dica;
      l.append(d);
    }
    return l;
  }

  function entrada(nome: string, valor: string, aoMudar: (v: string) => void, dica = ""): HTMLInputElement {
    const i = document.createElement("input");
    i.type = "text";
    i.name = nome;
    i.value = valor;
    i.placeholder = dica;
    i.spellcheck = false;
    i.autocapitalize = "off";
    i.inputMode = "decimal";
    i.addEventListener("input", () => aoMudar(i.value));
    return i;
  }

  function area(nome: string, valor: string, aoMudar: (v: string) => void, dica = ""): HTMLTextAreaElement {
    const t = document.createElement("textarea");
    t.name = nome;
    t.value = valor;
    t.placeholder = dica;
    t.rows = 3;
    t.spellcheck = false;
    t.autocapitalize = "off";
    t.className = "dados";
    t.addEventListener("input", () => aoMudar(t.value));
    return t;
  }

  function seletor(nome: string, opcoes: [string, string][], valor: string, aoMudar: (v: string) => void) {
    const s = document.createElement("select");
    s.name = nome;
    for (const [v, t] of opcoes) {
      const o = document.createElement("option");
      o.value = v;
      o.textContent = t;
      o.selected = v === valor;
      s.append(o);
    }
    s.addEventListener("change", () => aoMudar(s.value));
    return s;
  }

  const resultado = () => {
    const r = document.createElement("div");
    r.className = "est-resultado";
    r.setAttribute("aria-live", "polite");
    return r;
  };

  /** Mostra "Calculando…" se o pedido demorar (ex.: inversa de Rice). */
  async function comAviso<T>(pedido: Promise<T>): Promise<T> {
    const aviso = setTimeout(() => mostrarStatus("Calculando…"), 400);
    try {
      return await pedido;
    } finally {
      clearTimeout(aviso);
    }
  }

  let timer: ReturnType<typeof setTimeout> | undefined;
  let geracao = 0; // descarta respostas de pedidos antigos
  function agendar(acao: () => Promise<void>, ms = 350): void {
    clearTimeout(timer);
    salvar();
    timer = setTimeout(() => void acao().catch((e: Error) => mostrarStatus(e.message, true)), ms);
  }

  // ================================================================ 1 variável

  function montarUma(): void {
    const u = est.uma;
    const saida = resultado();
    lateral.replaceChildren(
      campo("Dados", area("dados", u.dados, (v) => ((u.dados = v), agendar(atualizar)), "2 4 4 5 7, ou L1, ou seq(…)")),
      campo(
        "Frequências",
        area("frequencias", u.frequencias, (v) => ((u.frequencias = v), agendar(atualizar)), "opcional: uma por valor"),
      ),
      campo(
        "Classes do histograma",
        entrada("classes", u.classes, (v) => ((u.classes = v), agendar(atualizar)), "automático (Sturges)"),
      ),
      saida,
    );
    const atualizar = async () => {
      const g = ++geracao;
      const classes = parseInt(u.classes, 10);
      const r = await comAviso(motor.estatistica1({
        dados: u.dados,
        frequencias: u.frequencias,
        classes: Number.isFinite(classes) && classes > 0 ? classes : null,
      }));
      if (g !== geracao) return;
      if (!r.ok) {
        saida.replaceChildren();
        return mostrarStatus(r.erro, true);
      }
      mostrarStatus(`n = ${formatar(r.n)}`);
      saida.replaceChildren(tabela(r.resumo));
      const [pHist, pCaixa] = areas(2);
      const h = r.histograma;
      const centros = h.contagens.map((_, k) => (h.bordas[k] + h.bordas[k + 1]) / 2);
      const faixas = h.contagens.map((_, k) => `[${formatar(h.bordas[k])}, ${formatar(h.bordas[k + 1])})`);
      const cor = corSlot(0);
      await desenhar(
        pHist,
        [
          {
            type: "bar", x: centros, y: h.contagens, width: h.contagens.map(() => h.largura), name: "Frequência",
            marker: { color: cor, line: { color: tema().fundo, width: 2 } }, customdata: faixas,
            hovertemplate: "%{customdata}<br>%{y} valores<extra></extra>",
          },
        ],
        layoutBase({ title: titulo("Histograma"), xaxis: eixo("Valor"), yaxis: eixo("Frequência"), showlegend: false }),
      ); // prettier-ignore
      const c = r.caixa;
      if (!c) return void (await desenhar(pCaixa, [], layoutBase({ title: titulo("Box plot (precisa de 2 valores)") })));
      await desenhar(
        pCaixa,
        [
          {
            type: "box", name: "", orientation: "h", y0: "", q1: [c.q1], median: [c.mediana], q3: [c.q3],
            lowerfence: [c.bigode_inf], upperfence: [c.bigode_sup], boxpoints: false,
            fillcolor: translucida(cor, 0.25), line: { color: cor, width: 2 }, hoverinfo: "x",
          },
          {
            type: "scatter", mode: "markers", x: c.atipicos, y: c.atipicos.map(() => ""), name: "Atípicos",
            marker: { color: corSlot(1), size: 9, symbol: "circle-open", line: { width: 2 } },
            hovertemplate: "atípico: %{x}<extra></extra>",
          },
        ],
        layoutBase({
          title: titulo("Box plot (bigodes até 1,5·IQR)"), xaxis: eixo("Valor"),
          yaxis: eixo("", { showticklabels: false }), showlegend: c.atipicos.length > 0,
        }),
      ); // prettier-ignore
    };
    void atualizar().catch((e: Error) => mostrarStatus(e.message, true));
  }

  // ================================================================ 2 variáveis

  function montarDuas(): void {
    const d = est.duas;
    const saida = resultado();
    const xy = document.createElement("div");
    xy.className = "amp-entradas";
    xy.append(
      campo("X", area("x", d.x, (v) => ((d.x = v), agendar(atualizar)), "1 2 3 4")),
      campo("Y", area("y", d.y, (v) => ((d.y = v), agendar(atualizar)), "2 4 5 8")),
    );
    lateral.replaceChildren(
      xy,
      campo("Modelo", seletor("modelo", MODELOS, d.modelo, (v) => ((d.modelo = v), agendar(atualizar, 0)))),
      saida,
    );
    const atualizar = async () => {
      const g = ++geracao;
      const r = await comAviso(motor.estatistica2({ x: d.x, y: d.y, modelo: d.modelo, digitos: 6 }));
      if (g !== geracao) return;
      if (!r.ok) {
        saida.replaceChildren();
        return mostrarStatus(r.erro, true);
      }
      const sel = r.ajustes.find((a) => a.modelo === r.modelo)!;
      mostrarStatus(`y = ${sel.texto}`);
      const eq = document.createElement("p");
      eq.className = "est-equacao";
      eq.textContent = `y = ${sel.texto}`;
      const copiar = document.createElement("button");
      copiar.type = "button";
      copiar.textContent = "Copiar f(x)";
      copiar.title = "Copia a definição f(x) := … para colar na calculadora";
      copiar.addEventListener("click", () => {
        const texto = `f(x) := ${sel.completo}`;
        navigator.clipboard?.writeText(texto).then(
          () => mostrarStatus(`Copiado: ${texto}`),
          () => mostrarStatus(texto),
        );
      });
      const comparacao = document.createElement("table");
      comparacao.className = "tabela-tocos est-modelos";
      comparacao.innerHTML = "<caption>Comparação de modelos</caption><tr><th>Modelo</th><th>R²</th></tr>";
      for (const a of r.ajustes) {
        const tr = document.createElement("tr");
        if (a.modelo === r.modelo) tr.className = "selecionado";
        const nome = document.createElement("td");
        nome.textContent = a.nome;
        const r2 = document.createElement("td");
        r2.textContent = a.ok ? formatar(Number((a.r2 ?? NaN).toPrecision(6))) : "—";
        if (!a.ok) tr.title = a.erro ?? "";
        tr.append(nome, r2);
        comparacao.append(tr);
      }
      saida.replaceChildren(eq, copiar, tabela(r.resumo), comparacao);

      const [pDisp, pRes] = areas(2);
      await desenhar(
        pDisp,
        [
          {
            type: "scatter", mode: "markers", x: r.x, y: r.y, name: "Dados",
            marker: { color: corSlot(0), size: 9, line: { color: tema().fundo, width: 2 } },
            hovertemplate: "(%{x}, %{y})<extra></extra>",
          },
          {
            type: "scatter", mode: "lines", x: sel.curva!.x, y: sel.curva!.y, name: sel.nome,
            line: { color: corSlot(1), width: 2 }, connectgaps: false,
            hovertemplate: "x = %{x}<br>ŷ = %{y}<extra></extra>",
          },
        ],
        layoutBase({ title: titulo("Dispersão e ajuste"), xaxis: eixo("X"), yaxis: eixo("Y") }),
      ); // prettier-ignore
      await desenhar(
        pRes,
        [
          {
            type: "scatter", mode: "markers", x: r.x, y: sel.residuos, name: "Resíduo",
            marker: { color: corSlot(0), size: 8 }, hovertemplate: "x = %{x}<br>y − ŷ = %{y}<extra></extra>",
          },
        ],
        layoutBase({
          title: titulo("Resíduos (y − ŷ)"), xaxis: eixo("X"), yaxis: eixo("Resíduo", { zerolinewidth: 2 }),
          showlegend: false,
        }),
      ); // prettier-ignore
    };
    void atualizar().catch((e: Error) => mostrarStatus(e.message, true));
  }

  // ================================================================ inferência

  function montarInferencia(): void {
    const inf = est.inferencia;
    const saida = resultado();
    const camposTeste = document.createElement("div");
    camposTeste.className = "est-campos";
    const opcoesTeste = document.createElement("div");
    opcoesTeste.className = "est-campos";

    const tipoSel = seletor(
      "tipo",
      [["teste", "Teste de hipótese"], ["intervalo", "Intervalo de confiança"]],
      inf.tipo,
      (v) => ((inf.tipo = v as "teste" | "intervalo"), montarCampos(), agendar(atualizar, 0)),
    );
    lateral.replaceChildren(
      campo(
        "Teste",
        seletor(
          "teste",
          Object.entries(TESTES).map(([k, t]) => [k, t.nome]),
          inf.teste,
          (v) => ((inf.teste = v), montarCampos(), agendar(atualizar, 0)),
        ),
      ),
      campo("Tipo", tipoSel),
      camposTeste,
      opcoesTeste,
      saida,
    );

    function valores(): Record<string, string> {
      const t = TESTES[inf.teste];
      inf.campos[inf.teste] ??= Object.fromEntries(t.campos.map((c) => [c.chave, c.padrao ?? ""]));
      return inf.campos[inf.teste];
    }

    function montarCampos(): void {
      const t = TESTES[inf.teste];
      if (t.soTeste) inf.tipo = "teste";
      tipoSel.value = inf.tipo;
      tipoSel.disabled = Boolean(t.soTeste);
      const v = valores();
      camposTeste.replaceChildren(
        ...t.campos
          .filter((c) => !c.so || c.so === inf.tipo)
          .map((c) => {
            const aoMudar = (x: string) => ((v[c.chave] = x), agendar(atualizar));
            const controle = c.texto
              ? area(c.chave, v[c.chave] ?? "", aoMudar, c.dica)
              : entrada(c.chave, v[c.chave] ?? "", aoMudar);
            return campo(c.rotulo, controle);
          }),
      );
      const extras: HTMLElement[] = [];
      if (inf.tipo === "teste") {
        if (!t.soTeste) {
          const h = t.hipotese, ref = t.referencia; // prettier-ignore
          extras.push(
            campo(
              "Hipótese alternativa H1",
              seletor(
                "cauda",
                [["0", `${h} ≠ ${ref}`], ["-1", `${h} < ${ref}`], ["1", `${h} > ${ref}`]],
                inf.cauda,
                (x) => ((inf.cauda = x), agendar(atualizar, 0)),
              ),
            ),
          );
        }
        extras.push(campo("Nível de significância α", entrada("alfa", inf.alfa, (x) => ((inf.alfa = x), agendar(atualizar)))));
      } else {
        extras.push(
          campo("Nível de confiança C", entrada("confianca", inf.confianca, (x) => ((inf.confianca = x), agendar(atualizar)))),
        );
      }
      if (t.agrupado) {
        const caixa = document.createElement("input");
        caixa.type = "checkbox";
        caixa.name = "agrupado";
        caixa.checked = inf.agrupado;
        caixa.addEventListener("change", () => ((inf.agrupado = caixa.checked), agendar(atualizar, 0)));
        const l = document.createElement("label");
        l.className = "est-opcao";
        l.append(caixa, " Variâncias iguais (agrupado); senão, Welch");
        extras.push(l);
      }
      opcoesTeste.replaceChildren(...extras);
    }

    const atualizar = async () => {
      const g = ++geracao;
      const num = (s: string) => Number(s.replace(",", "."));
      const r = await comAviso(motor.inferencia({
        teste: inf.teste,
        tipo: inf.tipo,
        cauda: Number(inf.cauda),
        alfa: num(inf.alfa),
        confianca: num(inf.confianca),
        agrupado: inf.agrupado,
        campos: valores(),
      }));
      if (g !== geracao) return;
      if (!r.ok) {
        saida.replaceChildren();
        return mostrarStatus(r.erro, true);
      }
      mostrarStatus("");
      await mostrarInferencia(r, saida);
    };
    montarCampos();
    void atualizar().catch((e: Error) => mostrarStatus(e.message, true));
  }

  async function mostrarInferencia(r: Extract<RespostaInferencia, { ok: true }>, saida: HTMLElement) {
    const [alvo] = areas(1);
    if (r.tipo === "intervalo") {
      const [a, b, c] = r.intervalo;
      const veredito = document.createElement("p");
      veredito.className = "amp-veredito est-veredito";
      veredito.textContent = `${formatar(Number((r.confianca * 100).toPrecision(6)))}%: [${formatar(a)}, ${formatar(b)}]`;
      saida.replaceChildren(veredito, tabela(r.linhas));
      const cor = corSlot(0);
      await desenhar(
        alvo,
        [
          {
            type: "scatter", mode: "lines+markers", x: [a, b], y: [0, 0], name: "Intervalo",
            line: { color: cor, width: 4 }, marker: { color: cor, size: 12, symbol: "line-ns-open", line: { width: 3 } },
            hovertemplate: "%{x}<extra></extra>",
          },
          {
            type: "scatter", mode: "markers", x: [c], y: [0], name: "Estimativa",
            marker: { color: corSlot(1), size: 12, line: { color: tema().fundo, width: 2 } },
            hovertemplate: "estimativa: %{x}<extra></extra>",
          },
        ],
        layoutBase({
          title: titulo(`Intervalo de ${formatar(Number((r.confianca * 100).toPrecision(6)))}% de confiança`),
          xaxis: eixo("Valor"), yaxis: eixo("", { showticklabels: false, range: [-1, 1], zeroline: false }),
        }),
      ); // prettier-ignore
      return;
    }
    const veredito = document.createElement("p");
    veredito.className = `amp-veredito est-veredito ${r.rejeita ? "rejeita" : "mantem"}`;
    veredito.textContent = (r.rejeita ? "✗ " : "✓ ") + r.decisao;
    saida.replaceChildren(veredito, tabela(r.linhas));

    const g = r.grafico;
    const corCurva = corSlot(0), corRegiao = corSlot(7), corEstat = corSlot(1); // prettier-ignore
    const dados: object[] = [
      {
        type: "scatter", mode: "lines", x: g.x, y: g.y, name: nomeDistribuicao(g.distribuicao, g.params),
        line: { color: corCurva, width: 2 }, hovertemplate: "%{x}<br>densidade %{y:.4g}<extra></extra>",
      },
    ]; // prettier-ignore
    g.regioes.forEach(([lo, hi], k) => {
      const xs: number[] = [], ys: number[] = []; // prettier-ignore
      g.x.forEach((x, i) => {
        if (x >= lo && x <= hi) xs.push(x), ys.push(g.y[i]);
      });
      dados.push({
        type: "scatter", mode: "lines", x: xs, y: ys, fill: "tozeroy", name: "Região crítica (α)",
        showlegend: k === 0, line: { color: corRegiao, width: 0 }, fillcolor: translucida(corRegiao, 0.35),
        hoverinfo: "skip",
      }); // prettier-ignore
    });
    const topo = tetoDensidade(g.x, g.y) / 1.1;
    dados.push({
      type: "scatter", mode: "lines", x: [g.estatistica, g.estatistica], y: [0, topo * 1.05],
      name: `${g.simbolo} = ${formatar(Number(g.estatistica.toPrecision(6)))}`,
      line: { color: corEstat, width: 2, dash: "dash" }, hovertemplate: `${g.simbolo} = %{x}<extra></extra>`,
    }); // prettier-ignore
    await desenhar(
      alvo,
      dados,
      layoutBase({
        title: titulo("Distribuição sob H0 e região crítica"), xaxis: eixo(g.simbolo),
        yaxis: eixo("Densidade", { range: [0, tetoDensidade(g.x, g.y)] }),
      }),
    ); // prettier-ignore
  }

  function nomeDistribuicao(d: string, p: number[]): string {
    if (d === "normal") return "Normal padrão";
    if (d === "t") return `t (gl = ${formatar(Number(p[0].toPrecision(6)))})`;
    return `χ² (gl = ${formatar(p[0])})`;
  }

  // ================================================================ probabilidades

  function montarProbabilidade(): void {
    const pr = est.probabilidade;
    const saida = resultado();
    const params = document.createElement("div");
    params.className = "amp-entradas";
    const limites = document.createElement("div");
    limites.className = "amp-entradas";

    lateral.replaceChildren(
      campo(
        "Distribuição",
        seletor(
          "distribuicao",
          Object.entries(DISTRIBUICOES).map(([k, d]) => [k, d.nome + (d.discreta ? " (discreta)" : "")]),
          pr.distribuicao,
          (v) => ((pr.distribuicao = v), montarParametros(), agendar(atualizar, 0)),
        ),
      ),
      params,
      campo("Calcular", seletor("modo", MODOS, pr.modo, (v) => ((pr.modo = v), montarLimites(), agendar(atualizar, 0)))),
      limites,
      saida,
    );

    function valoresParams(): string[] {
      const d = DISTRIBUICOES[pr.distribuicao];
      pr.params[pr.distribuicao] ??= d.params.map(([, p]) => p);
      return pr.params[pr.distribuicao];
    }

    function montarParametros(): void {
      const d = DISTRIBUICOES[pr.distribuicao];
      const v = valoresParams();
      params.replaceChildren(
        ...d.params.map(([rotulo], k) =>
          campo(rotulo, entrada(`param${k}`, v[k], (x) => ((v[k] = x), agendar(atualizar)))),
        ),
      );
    }

    function montarLimites(): void {
      const itens: HTMLElement[] = [];
      if (pr.modo === "maior" || pr.modo === "entre")
        itens.push(campo("a", entrada("a", pr.a, (x) => ((pr.a = x), agendar(atualizar)))));
      if (pr.modo === "menor" || pr.modo === "entre")
        itens.push(campo("b", entrada("b", pr.b, (x) => ((pr.b = x), agendar(atualizar)))));
      if (pr.modo === "inversa") itens.push(campo("p", entrada("p", pr.p, (x) => ((pr.p = x), agendar(atualizar)))));
      limites.replaceChildren(...itens);
    }

    const atualizar = async () => {
      const g = ++geracao;
      const r = await comAviso(motor.probabilidade({
        distribuicao: pr.distribuicao,
        params: valoresParams(),
        modo: pr.modo,
        a: pr.a,
        b: pr.b,
        p: pr.p,
      }));
      if (g !== geracao) return;
      if (!r.ok) {
        saida.replaceChildren();
        return mostrarStatus(r.erro, true);
      }
      mostrarStatus("");
      await mostrarProbabilidade(r, saida);
    };
    montarParametros();
    montarLimites();
    void atualizar().catch((e: Error) => mostrarStatus(e.message, true));
  }

  async function mostrarProbabilidade(r: Extract<RespostaProbabilidade, { ok: true }>, saida: HTMLElement) {
    const pr = est.probabilidade;
    const rotuloModo = MODOS.find(([m]) => m === pr.modo)![1];
    const destaque = document.createElement("p");
    destaque.className = "est-probabilidade";
    if (pr.modo === "inversa") {
      destaque.textContent = `x = ${formatar(r.x!)}`;
    } else {
      const expr = rotuloModo.replace(/\ba\b/, pr.a).replace(/\bb\b/, pr.b);
      destaque.textContent = `${expr} = ${formatar(r.probabilidade)}`;
    }
    saida.replaceChildren(destaque);
    if (pr.modo === "inversa" && DISTRIBUICOES[pr.distribuicao].discreta) {
      const nota = document.createElement("p");
      nota.className = "solve-dica";
      nota.textContent = `Menor k com P(X ≤ k) ≥ ${pr.p}; P(X ≤ ${r.x}) = ${formatar(r.probabilidade)}.`;
      saida.append(nota);
    }

    const [alvo] = areas(1);
    const [lo, hi] = r.regiao;
    const cor = corSlot(0), corArea = corSlot(1); // prettier-ignore
    const nome = DISTRIBUICOES[pr.distribuicao].nome;
    if (r.barras) {
      const dentro = r.barras.k.map((k) => k >= lo && k <= hi);
      await desenhar(
        alvo,
        [
          {
            type: "bar", x: r.barras.k, y: r.barras.p, name: nome,
            marker: { color: dentro.map((d) => (d ? corArea : cor)), line: { color: tema().fundo, width: 2 } },
            hovertemplate: "P(X = %{x}) = %{y:.6g}<extra></extra>",
          },
        ],
        layoutBase({
          title: titulo(`${nome}: em destaque, a probabilidade calculada`), xaxis: eixo("k"), yaxis: eixo("P(X = k)"),
          showlegend: false, bargap: 0.15,
        }),
      ); // prettier-ignore
      return;
    }
    const c = r.curva!;
    const xs: number[] = [], ys: number[] = []; // prettier-ignore
    c.x.forEach((x, i) => {
      if (x >= lo && x <= hi) xs.push(x), ys.push(c.y[i]);
    });
    await desenhar(
      alvo,
      [
        {
          type: "scatter", mode: "lines", x: c.x, y: c.y, name: "Densidade", line: { color: cor, width: 2 },
          hovertemplate: "%{x}<br>densidade %{y:.4g}<extra></extra>",
        },
        {
          type: "scatter", mode: "lines", x: xs, y: ys, fill: "tozeroy", name: `Área = ${formatar(r.probabilidade)}`,
          line: { color: corArea, width: 0 }, fillcolor: translucida(corArea, 0.4), hoverinfo: "skip",
        },
      ],
      layoutBase({
        title: titulo(`${nome}: área sombreada = probabilidade`), xaxis: eixo("x"),
        yaxis: eixo("Densidade", { range: [0, tetoDensidade(c.x, c.y)] }),
      }),
    ); // prettier-ignore
  }

  // ================================================================ abas

  const MONTAR: Record<Aba, () => void> = {
    uma: montarUma,
    duas: montarDuas,
    inferencia: montarInferencia,
    probabilidade: montarProbabilidade,
  };

  function trocarAba(aba: Aba): void {
    est.aba = aba;
    salvar();
    geracao++;
    mostrarStatus("");
    areas(0); // sem gráficos da aba anterior enquanto a nova calcula
    for (const b of dlg.querySelectorAll<HTMLButtonElement>("[data-aba]")) {
      b.setAttribute("aria-selected", String(b.dataset.aba === aba));
      b.setAttribute("aria-pressed", String(b.dataset.aba === aba));
    }
    MONTAR[aba]();
  }

  for (const b of dlg.querySelectorAll<HTMLButtonElement>("[data-aba]"))
    b.addEventListener("click", () => trocarAba(b.dataset.aba as Aba));
  dlg.showModal();
  trocarAba(MONTAR[est.aba] ? est.aba : "uma");
}
