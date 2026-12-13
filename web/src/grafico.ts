// Painel de gráficos: visões Símbolo (lista de traços), Gráfico e Tabela, como nos apps
// Function/Parametric/Polar/Sequence da HP Prime, mais regiões implícitas, sliders para
// os parâmetros livres e modelos prontos de antenas e arranjos.
//
// O núcleo Python amostra as curvas; o Plotly (empacotado no app, carregado só quando o
// painel abre) desenha. Nada vem da internet.

import * as estado from "./estado";
import { config } from "./estado";
import type { Motor } from "./motor";
import type {
  Curva,
  Numeros,
  RespostaGrafico,
  RespostaTabela,
  TipoTraco,
  TracoPedido,
} from "./tipos";

type Plotly = typeof import("plotly.js-dist-min").default;
type ElementoPlotly = HTMLDivElement & { on?: (evento: string, fn: (dados: Record<string, unknown>) => void) => void };

interface TracoUI extends TracoPedido {
  ativo: boolean;
  cor: number; // posição fixa na paleta: a cor acompanha o traço, não a ordem
}

interface Slider {
  valor: number;
  min: number;
  max: number;
  passo: number;
}

/** Campos da janela como o usuário digitou ("" = automático). */
type Janela = Record<
  "xmin" | "xmax" | "ymin" | "ymax" | "tmin" | "tmax" | "θmin" | "θmax" | "nmin" | "nmax" | "piso_db",
  string
>;

export interface EstadoGrafico {
  tracos: TracoUI[];
  janela: Janela;
  sliders: Record<string, Slider>;
  vista: "grafico" | "tabela";
  tabela: { inicio: string; passo: string; linhas: string };
  proporcional: boolean;
  antena: boolean; // eixos polares com 0° no topo e sentido horário
  proximoId: number;
}

const JANELA_PADRAO: Janela = {
  xmin: "-10", xmax: "10", ymin: "", ymax: "", tmin: "", tmax: "", "θmin": "", "θmax": "",
  nmin: "0", nmax: "20", piso_db: "-40",
}; // prettier-ignore

function padrao(): EstadoGrafico {
  return {
    tracos: [novoTraco(1, "funcao", "sin(x)", 0)],
    janela: { ...JANELA_PADRAO },
    sliders: {},
    vista: "grafico",
    tabela: { inicio: "0", passo: "1", linhas: "20" },
    proporcional: false,
    antena: false,
    proximoId: 2,
  };
}

function novoTraco(id: number, tipo: TipoTraco, expr = "", cor = id - 1): TracoUI {
  return { id: String(id), tipo, expr, expr2: "", iniciais: "", db: false, ativo: true, cor: cor % 8 };
}

// ------------------------------------------------------------------ cores

// Paleta categórica validada (ordem fixa; passa nos testes de daltonismo nos dois temas).
const CORES_CLARO = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"];
const CORES_ESCURO = ["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b", "#0aac23", "#9887ef", "#eb6263"];
export const escuro = () => window.matchMedia("(prefers-color-scheme: dark)").matches;
/** Cor da posição k da paleta categórica, no tema atual. */
export const corSlot = (k: number) => (escuro() ? CORES_ESCURO : CORES_CLARO)[k % 8];
const cor = (t: TracoUI) => corSlot(t.cor);
export const css = (nome: string) => getComputedStyle(document.documentElement).getPropertyValue(nome).trim();

// ------------------------------------------------------------------ descrição dos tipos

const TIPOS: Record<TipoTraco, { nome: string; prefixo: string; campos: [string, string][] }> = {
  funcao: { nome: "Função y(x)", prefixo: "F", campos: [["expr", "f(x), ex.: x^2 - 1"]] },
  parametrica: { nome: "Paramétrica", prefixo: "P", campos: [["expr", "x(t)"], ["expr2", "y(t)"]] },
  polar: { nome: "Polar r(θ)", prefixo: "R", campos: [["expr", "r(θ), ex.: 1 + cos(θ)"]] },
  sequencia: {
    nome: "Sequência u(n)",
    prefixo: "U",
    campos: [["expr", "u(n), ex.: u(n-1) + u(n-2)"], ["iniciais", "termos iniciais: 1, 1"]],
  },
  implicita: { nome: "Implícita / inequação", prefixo: "I", campos: [["expr", "em x e y: x^2 + y^2 < 4"]] },
};

const rotulo = (t: TracoUI) => TIPOS[t.tipo].prefixo + t.id;

// ------------------------------------------------------------------ números

const RE_PI = /^([-+]?\d*\.?\d*)\s*\*?\s*(pi|π)(?:\s*\/\s*(\d+\.?\d*))?$/i;

/** Lê um campo da janela: número, ou múltiplo de π (2pi, -pi/2). "" → null. */
function lerNumero(texto: string): number | null {
  const t = texto.trim();
  if (!t) return null;
  const m = RE_PI.exec(t);
  if (m) {
    const k = m[1] === "" || m[1] === "+" ? 1 : m[1] === "-" ? -1 : Number(m[1]);
    return (k * Math.PI) / (m[3] ? Number(m[3]) : 1);
  }
  const v = Number(t.replace(",", "."));
  if (!Number.isFinite(v)) throw new Error(`número inválido: ${t}`);
  return v;
}

export function formatar(v: number | null): string {
  if (v === null) return "—";
  if (v === 0) return "0";
  const d = Math.min(config.digitos, 15);
  const a = Math.abs(v);
  if (a >= 1e-4 && a < 10 ** d) return String(Number(v.toPrecision(d)));
  return v.toExponential(Math.max(d - 1, 0)).replace(/\.?0+e/, "e");
}

const curto = (v: number) => String(Number(v.toPrecision(6)));

// ------------------------------------------------------------------ modelos prontos

interface Modelo {
  nome: string;
  grupo: string;
  montar: (graus: boolean) => Partial<EstadoGrafico> & { tracos: TracoUI[] };
}

function traco(id: number, tipo: TipoTraco, expr: string, extra: Partial<TracoUI> = {}): TracoUI {
  return { ...novoTraco(id, tipo, expr), ...extra };
}

const faixaBeta = (g: boolean): Slider => (g ? { valor: 0, min: -180, max: 180, passo: 5 } : { valor: 0, min: -3.14, max: 3.14, passo: 0.05 }); // prettier-ignore

const MODELOS: Modelo[] = [
  {
    nome: "Dipolo: padrão de campo",
    grupo: "Antenas",
    montar: () => ({
      tracos: [traco(1, "polar", "dipolepat(L, θ)")],
      sliders: { L: { valor: 0.5, min: 0.1, max: 3, passo: 0.05 } },
      antena: true,
    }),
  },
  {
    nome: "Dipolo: padrão em dB",
    grupo: "Antenas",
    montar: () => ({
      tracos: [traco(1, "polar", "dipolepat(L, θ)", { db: true })],
      sliders: { L: { valor: 1.25, min: 0.1, max: 3, passo: 0.05 } },
      antena: true,
    }),
  },
  {
    nome: "Arranjo uniforme (dB)",
    grupo: "Arranjos",
    montar: (g) => ({
      tracos: [traco(1, "polar", "af(N, d, β, θ)", { db: true })],
      sliders: {
        N: { valor: 8, min: 1, max: 32, passo: 1 },
        d: { valor: 0.5, min: 0.05, max: 2, passo: 0.05 },
        β: faixaBeta(g),
      },
      antena: true,
    }),
  },
  {
    nome: "Dolph-Chebyshev × uniforme (dB)",
    grupo: "Arranjos",
    montar: (g) => ({
      tracos: [
        traco(1, "polar", "afw(chebw(N, R), d, β, θ)", { db: true }),
        traco(2, "polar", "af(N, d, β, θ)", { db: true }),
      ],
      sliders: {
        N: { valor: 10, min: 2, max: 32, passo: 1 },
        R: { valor: 30, min: 10, max: 60, passo: 1 },
        d: { valor: 0.5, min: 0.05, max: 1, passo: 0.05 },
        β: faixaBeta(g),
      },
      antena: true,
    }),
  },
  {
    nome: "Binomial × uniforme (dB)",
    grupo: "Arranjos",
    montar: () => ({
      tracos: [
        traco(1, "polar", "afw(binomw(N), d, 0, θ)", { db: true }),
        traco(2, "polar", "af(N, d, 0, θ)", { db: true }),
      ],
      sliders: { N: { valor: 6, min: 2, max: 20, passo: 1 }, d: { valor: 0.5, min: 0.05, max: 1, passo: 0.05 } },
      antena: true,
    }),
  },
  {
    nome: "Varredura do feixe: AF(θ) em dB",
    grupo: "Arranjos",
    montar: (g) => ({
      tracos: [traco(1, "funcao", "20*log(af(N, d, scanbeta(d, θ0), x))")],
      sliders: {
        N: { valor: 8, min: 1, max: 32, passo: 1 },
        d: { valor: 0.5, min: 0.05, max: 2, passo: 0.05 },
        θ0: g ? { valor: 60, min: 0, max: 180, passo: 5 } : { valor: 1.05, min: 0, max: 3.14, passo: 0.05 },
      },
      janela: { ...JANELA_PADRAO, xmin: "0", xmax: g ? "180" : "pi", ymin: "-40", ymax: "0" },
    }),
  },
  {
    nome: "Senoide: a·sin(b·x + c)",
    grupo: "Matemática",
    montar: () => ({
      tracos: [traco(1, "funcao", "a*sin(b*x + c)")],
      sliders: {
        a: { valor: 1, min: 0, max: 5, passo: 0.1 },
        b: { valor: 1, min: 0, max: 5, passo: 0.1 },
        c: { valor: 0, min: -3.14, max: 3.14, passo: 0.05 },
      },
    }),
  },
  {
    nome: "Lissajous",
    grupo: "Matemática",
    montar: () => ({
      tracos: [traco(1, "parametrica", "sin(a*t)", { expr2: "sin(b*t)" })],
      sliders: { a: { valor: 3, min: 1, max: 10, passo: 1 }, b: { valor: 2, min: 1, max: 10, passo: 1 } },
      proporcional: true,
    }),
  },
  {
    nome: "Rosácea r = cos(k·θ)",
    grupo: "Matemática",
    montar: () => ({
      tracos: [traco(1, "polar", "cos(k*θ)")],
      sliders: { k: { valor: 4, min: 1, max: 12, passo: 1 } },
      antena: false,
    }),
  },
  {
    nome: "Fibonacci",
    grupo: "Matemática",
    montar: () => ({
      tracos: [traco(1, "sequencia", "u(n-1) + u(n-2)", { iniciais: "1, 1" })],
      janela: { ...JANELA_PADRAO, nmin: "1", nmax: "15" },
    }),
  },
  {
    nome: "Região entre curvas",
    grupo: "Matemática",
    montar: () => ({
      tracos: [
        traco(1, "implicita", "y > x^2 - 4"),
        traco(2, "implicita", "x^2 + y^2 < 9"),
        traco(3, "implicita", "x^2/16 + y^2/4 = 1"),
      ],
      janela: { ...JANELA_PADRAO, xmin: "-5", xmax: "5", ymin: "-5", ymax: "5" },
      proporcional: true,
    }),
  },
];

// ------------------------------------------------------------------ painel

let plotlyCarregando: Promise<Plotly> | null = null;
export const carregarPlotly = () =>
  (plotlyCarregando ??= import("plotly.js-dist-min").then((m) => (m.default ?? m) as Plotly));

export interface AcoesGrafico {
  motor: Motor;
}

export function abrirGrafico({ motor }: AcoesGrafico): void {
  document.getElementById("painel-grafico")?.remove();
  const est: EstadoGrafico = { ...padrao(), ...(estado.estadoGrafico() as Partial<EstadoGrafico>) };
  est.janela = { ...JANELA_PADRAO, ...est.janela };
  const salvar = () => estado.salvarEstadoGrafico(est);

  const dlg = document.createElement("dialog");
  dlg.id = "painel-grafico";
  dlg.className = "painel painel-grafico";
  dlg.innerHTML = `
    <header>
      <h2>Gráficos</h2>
      <div class="segmentado" role="group" aria-label="Visão">
        <button type="button" data-vista="grafico">Gráfico</button>
        <button type="button" data-vista="tabela">Tabela</button>
      </div>
      <select class="modelos" aria-label="Modelos prontos"><option value="">Modelos…</option></select>
      <button type="button" class="fechar" title="Fechar">×</button>
    </header>
    <div class="grafico-corpo">
      <aside class="grafico-lateral">
        <section class="tracos" aria-label="Traços"></section>
        <div class="painel-acoes">
          <button type="button" data-acao="adicionar">+ Traço</button>
          <button type="button" data-acao="limpar">Limpar tudo</button>
        </div>
        <details class="grafico-parametros" open><summary>Parâmetros</summary><div class="sliders"></div></details>
        <details class="grafico-janela"><summary>Janela</summary><div class="janela"></div></details>
      </aside>
      <section class="grafico-area">
        <div class="grafico-status" role="status"></div>
        <div class="plot"></div>
        <div class="tabela-grafico" hidden>
          <div class="tabela-controles"></div>
          <div class="tabela-rolagem"><table><thead></thead><tbody></tbody></table></div>
        </div>
      </section>
    </div>`;
  document.body.append(dlg);

  const $ = <T extends Element>(sel: string) => dlg.querySelector<T>(sel)!;
  const listaTracos = $<HTMLElement>(".tracos");
  const caixaSliders = $<HTMLDivElement>(".sliders");
  const detalhesParametros = $<HTMLDetailsElement>(".grafico-parametros");
  const caixaJanela = $<HTMLDivElement>(".janela");
  const status = $<HTMLDivElement>(".grafico-status");
  const plot = $<ElementoPlotly>(".plot");
  const areaTabela = $<HTMLDivElement>(".tabela-grafico");
  const seletorModelos = $<HTMLSelectElement>(".modelos");

  let plotly: Plotly | null = null;

  dlg.querySelector(".fechar")!.addEventListener("click", () => dlg.close());
  dlg.addEventListener("close", () => {
    if (plotly) plotly.purge(plot);
    window.removeEventListener("resize", redimensionar);
    dlg.remove();
  });
  const redimensionar = () => plotly && plot.isConnected && plotly.Plots.resize(plot);
  window.addEventListener("resize", redimensionar);

  // -------------------------------------------------------- modelos

  const grupos = new Map<string, HTMLOptGroupElement>();
  MODELOS.forEach((m, k) => {
    let g = grupos.get(m.grupo);
    if (!g) {
      g = document.createElement("optgroup");
      g.label = m.grupo;
      grupos.set(m.grupo, g);
      seletorModelos.append(g);
    }
    const o = document.createElement("option");
    o.value = String(k);
    o.textContent = m.nome;
    g.append(o);
  });
  seletorModelos.addEventListener("change", () => {
    const m = MODELOS[Number(seletorModelos.value)];
    seletorModelos.value = "";
    if (!m) return;
    const novo = m.montar(config.angulo === "deg");
    const base = padrao();
    Object.assign(est, {
      ...base,
      vista: est.vista,
      tabela: est.tabela,
      ...novo,
      sliders: { ...est.sliders, ...(novo.sliders ?? {}) },
      proximoId: novo.tracos.length + 1,
    });
    montarTracos();
    montarJanela();
    agendar(0);
  });

  // -------------------------------------------------------- traços

  function montarTracos(): void {
    listaTracos.replaceChildren(...est.tracos.map(linhaTraco));
  }

  function linhaTraco(t: TracoUI): HTMLElement {
    const div = document.createElement("div");
    div.className = "traco";
    div.dataset.id = t.id;
    div.style.setProperty("--cor-traco", cor(t));

    const topo = document.createElement("div");
    topo.className = "traco-topo";
    const ativo = document.createElement("input");
    ativo.type = "checkbox";
    ativo.checked = t.ativo;
    ativo.title = "Mostrar este traço";
    ativo.addEventListener("change", () => {
      t.ativo = ativo.checked;
      agendar(0);
    });
    const nome = document.createElement("span");
    nome.className = "traco-nome";
    nome.textContent = rotulo(t);
    const tipo = document.createElement("select");
    tipo.name = "tipo";
    tipo.setAttribute("aria-label", `Tipo do traço ${rotulo(t)}`);
    for (const [valor, info] of Object.entries(TIPOS)) {
      const o = document.createElement("option");
      o.value = valor;
      o.textContent = info.nome;
      o.selected = valor === t.tipo;
      tipo.append(o);
    }
    tipo.addEventListener("change", () => {
      t.tipo = tipo.value as TipoTraco;
      div.replaceWith(linhaTraco(t));
      agendar(0);
    });
    const remover = document.createElement("button");
    remover.type = "button";
    remover.className = "traco-remover";
    remover.textContent = "×";
    remover.title = "Remover traço";
    remover.addEventListener("click", () => {
      est.tracos = est.tracos.filter((x) => x !== t);
      div.remove();
      agendar(0);
    });
    topo.append(ativo, nome, tipo, remover);
    div.append(topo);

    for (const [campo, dica] of TIPOS[t.tipo].campos) {
      const inp = document.createElement("input");
      inp.type = "text";
      inp.name = campo;
      inp.spellcheck = false;
      inp.autocapitalize = "off";
      inp.placeholder = dica;
      inp.setAttribute("aria-label", `${rotulo(t)}: ${dica}`);
      inp.value = String(t[campo as "expr" | "expr2" | "iniciais"] ?? "");
      inp.addEventListener("input", () => {
        t[campo as "expr" | "expr2" | "iniciais"] = inp.value;
        agendar();
      });
      div.append(inp);
    }
    if (t.tipo === "polar") {
      const l = document.createElement("label");
      l.className = "traco-opcao";
      const db = document.createElement("input");
      db.type = "checkbox";
      db.name = "db";
      db.checked = t.db;
      db.addEventListener("change", () => {
        t.db = db.checked;
        agendar(0);
      });
      l.append(db, " em dB (normalizado ao máximo)");
      div.append(l);
    }
    const erro = document.createElement("div");
    erro.className = "traco-erro";
    erro.setAttribute("role", "alert");
    div.append(erro);
    return div;
  }

  function corLivre(): number {
    const usadas = new Set(est.tracos.map((t) => t.cor));
    for (let k = 0; k < 8; k++) if (!usadas.has(k)) return k;
    return est.tracos.length % 8;
  }

  $('[data-acao="adicionar"]').addEventListener("click", () => {
    const ultimo = est.tracos.at(-1)?.tipo ?? "funcao";
    const t = novoTraco(est.proximoId++, ultimo, "", corLivre());
    est.tracos.push(t);
    listaTracos.append(linhaTraco(t));
    listaTracos.querySelector<HTMLInputElement>(`.traco[data-id="${t.id}"] input[name=expr]`)?.focus();
    salvar();
  });
  $('[data-acao="limpar"]').addEventListener("click", () => {
    Object.assign(est, { ...padrao(), tracos: [novoTraco(1, "funcao", "", 0)], vista: est.vista });
    montarTracos();
    montarJanela();
    agendar(0);
  });

  // -------------------------------------------------------- sliders

  function montarSliders(nomes: string[]): void {
    detalhesParametros.hidden = nomes.length === 0;
    const existentes = new Map(
      [...caixaSliders.querySelectorAll<HTMLElement>(".slider")].map((el) => [el.dataset.nome!, el]),
    );
    const linhas = nomes.map((nome) => existentes.get(nome) ?? linhaSlider(nome));
    caixaSliders.replaceChildren(...linhas);
  }

  function linhaSlider(nome: string): HTMLElement {
    const s = (est.sliders[nome] ??= { valor: 1, min: -5, max: 5, passo: 0.1 });
    const div = document.createElement("div");
    div.className = "slider";
    div.dataset.nome = nome;
    const rot = document.createElement("span");
    rot.className = "slider-nome";
    rot.textContent = nome;
    const faixa = document.createElement("input");
    faixa.type = "range";
    faixa.setAttribute("aria-label", `Parâmetro ${nome}`);
    const valor = document.createElement("input");
    valor.type = "number";
    valor.className = "slider-valor";
    valor.setAttribute("aria-label", `Valor de ${nome}`);
    const limites = document.createElement("div");
    limites.className = "slider-limites";
    const campoLimite = (rotulo: string, chave: "min" | "max" | "passo") => {
      const l = document.createElement("label");
      const i = document.createElement("input");
      i.type = "number";
      i.value = String(s[chave]);
      i.setAttribute("aria-label", `${rotulo} de ${nome}`);
      i.addEventListener("change", () => {
        const v = Number(i.value);
        if (!Number.isFinite(v) || (chave === "passo" && v <= 0)) return void (i.value = String(s[chave]));
        s[chave] = v;
        aplicar();
      });
      l.append(rotulo, i);
      return l;
    };
    limites.append(campoLimite("mín", "min"), campoLimite("máx", "max"), campoLimite("passo", "passo"));

    const aplicar = () => {
      faixa.min = String(Math.min(s.min, s.valor));
      faixa.max = String(Math.max(s.max, s.valor));
      faixa.step = String(s.passo);
      faixa.value = String(s.valor);
      valor.step = String(s.passo);
      valor.value = curto(s.valor);
    };
    faixa.addEventListener("input", () => {
      s.valor = Number(faixa.value);
      valor.value = curto(s.valor);
      tracarJa();
    });
    valor.addEventListener("change", () => {
      const v = Number(valor.value);
      if (!Number.isFinite(v)) return aplicar();
      s.valor = v;
      aplicar();
      tracarJa();
    });
    aplicar();
    div.append(rot, faixa, valor, limites);
    return div;
  }

  // -------------------------------------------------------- janela

  function montarJanela(): void {
    caixaJanela.replaceChildren();
    const unidade = config.angulo === "deg" ? "°" : "rad";
    const pares: [keyof Janela, keyof Janela, string][] = [
      ["xmin", "xmax", "x"],
      ["ymin", "ymax", "y (vazio = automático)"],
      ["tmin", "tmax", `t (paramétrica; vazio = 0 a ${unidade === "°" ? "360" : "2π"})`],
      ["θmin", "θmax", `θ em ${unidade} (polar; vazio = volta inteira)`],
      ["nmin", "nmax", "n (sequência)"],
    ];
    for (const [a, b, texto] of pares) {
      const linha = document.createElement("div");
      linha.className = "janela-linha";
      const rot = document.createElement("span");
      rot.textContent = texto;
      linha.append(rot, campoJanela(a), campoJanela(b));
      caixaJanela.append(linha);
    }
    const piso = document.createElement("div");
    piso.className = "janela-linha";
    const rot = document.createElement("span");
    rot.textContent = "Piso dos gráficos em dB";
    piso.append(rot, campoJanela("piso_db"));
    caixaJanela.append(piso);

    const opcao = (texto: string, chave: "proporcional" | "antena") => {
      const l = document.createElement("label");
      l.className = "traco-opcao";
      const c = document.createElement("input");
      c.type = "checkbox";
      c.name = chave;
      c.checked = est[chave];
      c.addEventListener("change", () => {
        est[chave] = c.checked;
        agendar(0);
      });
      l.append(c, texto);
      return l;
    };
    caixaJanela.append(
      opcao(" Escala 1:1 (círculos redondos)", "proporcional"),
      opcao(" Polar como antena (0° no topo, sentido horário)", "antena"),
    );
    const restaurar = document.createElement("button");
    restaurar.type = "button";
    restaurar.textContent = "Janela padrão";
    restaurar.addEventListener("click", () => {
      est.janela = { ...JANELA_PADRAO };
      montarJanela();
      agendar(0);
    });
    const acoes = document.createElement("div");
    acoes.className = "painel-acoes";
    acoes.append(restaurar);
    caixaJanela.append(acoes);
  }

  function campoJanela(chave: keyof Janela): HTMLInputElement {
    const i = document.createElement("input");
    i.type = "text";
    i.name = chave;
    i.value = est.janela[chave];
    i.placeholder = chave.endsWith("min") || chave.endsWith("max") ? (chave.endsWith("min") ? "mín" : "máx") : "";
    i.setAttribute("aria-label", chave);
    i.addEventListener("change", () => {
      est.janela[chave] = i.value.trim();
      agendar(0);
    });
    return i;
  }

  function janelaNumerica(): Record<string, number | null> {
    return Object.fromEntries(Object.entries(est.janela).map(([k, v]) => [k, lerNumero(v)]));
  }

  // -------------------------------------------------------- pedido ao núcleo

  const ativos = () => est.tracos.filter((t) => t.ativo);
  const valoresParametros = () =>
    Object.fromEntries(Object.entries(est.sliders).map(([nome, s]) => [nome, s.valor]));
  const pedidoTracos = (): TracoPedido[] =>
    ativos().map(({ id, tipo, expr, expr2, iniciais, db }) => ({ id, tipo, expr, expr2, iniciais, db }));

  let timer: ReturnType<typeof setTimeout> | undefined;
  let ocupado = false;
  let pendente = false;

  /** Redesenha depois de uma pausa na digitação. */
  function agendar(ms = 350): void {
    clearTimeout(timer);
    salvar();
    timer = setTimeout(() => void atualizar(), ms);
  }

  /** Sliders: redesenha já, mas nunca empilha pedidos (o último valor vence). */
  function tracarJa(): void {
    salvar();
    void atualizar();
  }

  async function atualizar(): Promise<void> {
    if (ocupado) {
      pendente = true;
      return;
    }
    ocupado = true;
    try {
      if (est.vista === "grafico") await desenharGrafico();
      else await desenharTabela();
    } catch (erro) {
      mostrarStatus((erro as Error).message, true);
    } finally {
      ocupado = false;
      if (pendente) {
        pendente = false;
        void atualizar();
      }
    }
  }

  function mostrarStatus(texto: string, erro = false): void {
    status.textContent = texto;
    status.classList.toggle("erro", erro);
  }

  function marcarErros(tracos: { id: string; erro?: string }[]): void {
    for (const el of listaTracos.querySelectorAll<HTMLElement>(".traco")) {
      const r = tracos.find((t) => t.id === el.dataset.id);
      const caixa = el.querySelector<HTMLElement>(".traco-erro")!;
      caixa.textContent = r?.erro ? `Erro: ${r.erro}` : "";
      el.classList.toggle("com-erro", Boolean(r?.erro));
    }
  }

  // -------------------------------------------------------- visão Gráfico

  async function desenharGrafico(): Promise<void> {
    const janela = janelaNumerica();
    const [lib, r] = await Promise.all([
      carregarPlotly(),
      motor.grafico(
        { tracos: pedidoTracos(), janela, parametros: valoresParametros() },
        estado.opcoes(),
      ),
    ]);
    plotly = lib;
    if (!r.ok) {
      mostrarStatus(r.erro, true);
      return;
    }
    montarSliders(r.parametros);
    marcarErros(r.tracos.map((t) => ({ id: t.id, erro: t.ok ? undefined : t.erro })));
    mostrarStatus("");
    const { dados, layout } = figura(r, janela);
    await lib.react(plot, dados, layout, {
      responsive: true,
      displaylogo: false,
      scrollZoom: true,
      modeBarButtonsToRemove: ["select2d", "lasso2d", "autoScale2d"],
    });
    plot.dataset.tracos = String(dados.length);
    if (!plot.dataset.ouvindo && plot.on) {
      plot.dataset.ouvindo = "1";
      plot.on("plotly_relayout", aoMudarJanela);
    }
  }

  /** Zoom e arraste no gráfico cartesiano viram a nova janela (e as curvas são reamostradas). */
  function aoMudarJanela(ev: Record<string, unknown>): void {
    if (ev["xaxis.autorange"] || ev["yaxis.autorange"]) {
      est.janela = { ...est.janela, xmin: JANELA_PADRAO.xmin, xmax: JANELA_PADRAO.xmax, ymin: "", ymax: "" };
    } else {
      const x0 = ev["xaxis.range[0]"], x1 = ev["xaxis.range[1]"];
      const y0 = ev["yaxis.range[0]"], y1 = ev["yaxis.range[1]"];
      if (typeof x0 !== "number" || typeof x1 !== "number") return;
      est.janela.xmin = curto(x0);
      est.janela.xmax = curto(x1);
      if (typeof y0 === "number" && typeof y1 === "number") {
        est.janela.ymin = curto(y0);
        est.janela.ymax = curto(y1);
      }
    }
    montarJanela();
    agendar(100);
  }

  function figura(r: Extract<RespostaGrafico, { ok: true }>, janela: Record<string, number | null>) {
    const porId = new Map(est.tracos.map((t) => [t.id, t]));
    const comCurvas = r.tracos.filter(
      (t): t is Extract<typeof t, { ok: true }> => t.ok && (t.curvas.length > 0 || Boolean(t.grade)),
    );
    const soPolar = comCurvas.length > 0 && comCurvas.every((t) => t.tipo === "polar");
    const algumDb = comCurvas.some((t) => t.tipo === "polar" && porId.get(t.id)?.db);
    const piso = janela.piso_db ?? -40;
    const texto = css("--texto"), suave = css("--suave"), borda = css("--borda"), fundo = css("--painel");
    const dados: object[] = [];

    for (const t of comCurvas) {
      const ui = porId.get(t.id)!;
      const c = cor(ui);
      const nome = `${rotulo(ui)}: ${resumo(ui)}`;
      if (t.grade) {
        const g = t.grade;
        if (g.modo === "regiao") {
          // região onde a relação vale, em cor translúcida (null = fora)
          const vale = (v: number | null) =>
            v !== null && (g.relacao === "<" ? v < 0 : g.relacao === "<=" ? v <= 0 : g.relacao === ">" ? v > 0 : v >= 0);
          dados.push({
            type: "heatmap", x: g.x, y: g.y, z: g.z.map((linha) => linha.map((v) => (vale(v) ? 1 : null))),
            name: nome, legendgroup: t.id, showscale: false, opacity: 0.25, zsmooth: false,
            colorscale: [[0, c], [1, c]], hoverinfo: "skip", showlegend: true,
          }); // prettier-ignore
        }
        // borda F = 0: contínua na igualdade e em ≤/≥, tracejada em < e >
        const estrita = g.relacao === "<" || g.relacao === ">";
        dados.push({
          type: "contour", x: g.x, y: g.y, z: g.z, name: nome, legendgroup: t.id,
          showlegend: g.modo === "curva", showscale: false,
          contours: { start: 0, end: 0, size: 1, coloring: "lines" },
          line: { width: 2, color: c, dash: estrita ? "dash" : "solid", smoothing: 1 },
          colorscale: [[0, c], [1, c]], hoverinfo: "skip",
        }); // prettier-ignore
        continue;
      }
      t.curvas.forEach((curva: Curva, k: number) => {
        const comum = { name: nome, legendgroup: t.id, showlegend: k === 0 };
        if (soPolar) {
          dados.push({
            type: "scatterpolar", mode: "lines", r: curva.r, theta: curva.theta, ...comum,
            line: { color: c, width: 2 },
            hovertemplate: `${rotulo(ui)}<br>θ = %{theta:.4g}°<br>r = %{r:.4g}${ui.db ? " dB" : ""}<extra></extra>`,
          }); // prettier-ignore
        } else if (t.tipo === "sequencia") {
          dados.push({
            type: "scatter", mode: "lines+markers", x: curva.x, y: curva.y, ...comum,
            line: { color: c, width: 1, dash: "dot" },
            marker: { color: c, size: 8, line: { color: fundo, width: 2 } },
            hovertemplate: `${rotulo(ui)}<br>n = %{x}<br>u = %{y:.6g}<extra></extra>`,
          }); // prettier-ignore
        } else {
          dados.push({
            type: "scatter", mode: "lines", x: curva.x, y: curva.y, ...comum,
            line: { color: c, width: 2 }, connectgaps: false,
            hovertemplate: `${rotulo(ui)}<br>x = %{x:.6g}<br>y = %{y:.6g}<extra></extra>`,
          }); // prettier-ignore
        }
      });
    }

    const eixo = {
      color: suave, gridcolor: borda, zerolinecolor: suave, linecolor: borda,
      showspikes: true, spikemode: "across", spikethickness: 1, spikecolor: suave, spikedash: "dot",
    }; // prettier-ignore
    const layout: Record<string, unknown> = {
      paper_bgcolor: fundo,
      plot_bgcolor: fundo,
      font: { color: texto, family: "system-ui, Segoe UI, Roboto, sans-serif", size: 12 },
      margin: { l: 48, r: 16, t: 16, b: 40 },
      showlegend: dados.length > 1,
      legend: { orientation: "h", x: 0, y: 1.02, yanchor: "bottom", bgcolor: "rgba(0,0,0,0)" },
      hovermode: "closest",
      hoverlabel: { bgcolor: fundo, bordercolor: borda, font: { color: texto } },
      dragmode: "pan",
      uirevision: "grafico",
    };
    if (soPolar) {
      layout.polar = {
        bgcolor: fundo,
        radialaxis: {
          color: suave, gridcolor: borda, linecolor: borda, angle: est.antena ? 135 : 45,
          tickfont: { size: 10 }, ...(algumDb ? { range: [piso, 0], ticksuffix: " dB" } : {}),
        },
        angularaxis: {
          color: suave, gridcolor: borda, linecolor: borda,
          rotation: est.antena ? 90 : 0, direction: est.antena ? "clockwise" : "counterclockwise",
        },
      }; // prettier-ignore
      layout.dragmode = false;
    } else {
      layout.xaxis = { ...eixo, range: [janela.xmin ?? -10, janela.xmax ?? 10] };
      layout.yaxis = {
        ...eixo,
        range: [janela.ymin ?? r.y[0], janela.ymax ?? r.y[1]],
        ...(est.proporcional ? { scaleanchor: "x", scaleratio: 1 } : {}),
      };
    }
    return { dados, layout };
  }

  function resumo(t: TracoUI): string {
    const texto = t.tipo === "parametrica" ? `(${t.expr}, ${t.expr2})` : t.expr;
    return texto.length > 40 ? `${texto.slice(0, 39)}…` : texto;
  }

  // -------------------------------------------------------- visão Tabela

  const controlesTabela = $<HTMLDivElement>(".tabela-controles");
  for (const [chave, texto] of [["inicio", "Início"], ["passo", "Passo"], ["linhas", "Linhas"]] as const) {
    const l = document.createElement("label");
    l.className = "campo";
    const s = document.createElement("span");
    s.textContent = texto;
    const i = document.createElement("input");
    i.type = "text";
    i.name = `tabela-${chave}`;
    i.value = est.tabela[chave];
    i.addEventListener("change", () => {
      est.tabela[chave] = i.value.trim();
      agendar(0);
    });
    l.append(s, i);
    controlesTabela.append(l);
  }

  async function desenharTabela(): Promise<void> {
    const janela = janelaNumerica();
    const r: RespostaTabela = await motor.tabela(
      {
        tracos: pedidoTracos(),
        parametros: valoresParametros(),
        inicio: lerNumero(est.tabela.inicio) ?? 0,
        passo: lerNumero(est.tabela.passo) ?? 1,
        linhas: Number(est.tabela.linhas) || 20,
        nmin: janela.nmin ?? 0,
      },
      estado.opcoes(),
    );
    const cabeca = areaTabela.querySelector("thead")!;
    const corpo = areaTabela.querySelector("tbody")!;
    cabeca.replaceChildren();
    corpo.replaceChildren();
    if (!r.ok) {
      mostrarStatus(r.erro, true);
      return;
    }
    mostrarStatus("");
    montarSliders(r.parametros);
    marcarErros(r.colunas.map((c) => ({ id: c.id, erro: "erro" in c ? c.erro : undefined })));
    const colunas = r.colunas.filter((c): c is typeof c & { valores: Numeros } => "valores" in c);
    const tipos = new Set(ativos().filter((t) => t.tipo !== "implicita").map((t) => t.tipo));
    const nomesVar: Record<string, string> = { funcao: "x", parametrica: "t", polar: "θ", sequencia: "n" };
    const variavel = [...tipos].map((t) => nomesVar[t]).join(" / ") || "x";

    const tr = document.createElement("tr");
    for (const [texto, id] of [[variavel, ""], ...colunas.map((c) => [c.nome, c.id])]) {
      const th = document.createElement("th");
      th.scope = "col";
      th.textContent = texto;
      const t = est.tracos.find((x) => x.id === id);
      if (t) th.style.setProperty("--cor-traco", cor(t));
      tr.append(th);
    }
    cabeca.append(tr);
    r.variavel.forEach((v, k) => {
      const linha = document.createElement("tr");
      const th = document.createElement("th");
      th.scope = "row";
      th.textContent = formatar(v);
      linha.append(th);
      for (const c of colunas) {
        const td = document.createElement("td");
        td.textContent = formatar(c.valores[k]);
        linha.append(td);
      }
      corpo.append(linha);
    });
  }

  // -------------------------------------------------------- vistas

  function definirVista(vista: EstadoGrafico["vista"]): void {
    est.vista = vista;
    dlg.querySelectorAll<HTMLButtonElement>("[data-vista]").forEach((b) => {
      b.setAttribute("aria-pressed", String(b.dataset.vista === vista));
    });
    plot.hidden = vista !== "grafico";
    areaTabela.hidden = vista !== "tabela";
    agendar(0);
    if (vista === "grafico") requestAnimationFrame(redimensionar);
  }
  dlg.querySelectorAll<HTMLButtonElement>("[data-vista]").forEach((b) => {
    b.addEventListener("click", () => definirVista(b.dataset.vista as EstadoGrafico["vista"]));
  });

  montarTracos();
  montarJanela();
  montarSliders([]);
  dlg.showModal();
  mostrarStatus("Desenhando…");
  definirVista(est.vista);
}
