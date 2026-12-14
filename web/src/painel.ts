// Base dos painéis com abas (estatística, finanças): diálogo, barra lateral de entradas,
// área de gráficos Plotly, status, campos de formulário e agendamento de recálculo.

import { carregarPlotly, css, formatar } from "./grafico";
import type { LinhaResumo } from "./tipos";

export type Plotly = Awaited<ReturnType<typeof carregarPlotly>>;

// ------------------------------------------------------------------ Plotly

export function tema() {
  return { texto: css("--texto"), suave: css("--suave"), borda: css("--borda"), fundo: css("--painel") };
}

export function layoutBase(extra: Record<string, unknown> = {}): Record<string, unknown> {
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

export function eixo(titulo: string, extra: Record<string, unknown> = {}): Record<string, unknown> {
  const t = tema();
  return {
    title: { text: titulo, font: { size: 12 } },
    color: t.suave, gridcolor: t.borda, zerolinecolor: t.suave, linecolor: t.borda, automargin: true,
    ...extra,
  }; // prettier-ignore
}

export const titulo = (texto: string) => ({
  text: texto, font: { size: 13 }, x: 0, xanchor: "left", xref: "paper",
  y: 1, yref: "container", yanchor: "top", pad: { t: 10 },
}); // prettier-ignore

export const CONFIG = { responsive: true, displaylogo: false, modeBarButtonsToRemove: ["select2d", "lasso2d"] };

/** Cor com transparência, para áreas sombreadas. */
export function translucida(hex: string, alfa: number): string {
  const n = parseInt(hex.slice(1), 16);
  return `rgba(${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255}, ${alfa})`;
}

// ------------------------------------------------------------------ formatação

export const fx = (v: number | string | null | undefined) =>
  v === null || v === undefined ? "—" : typeof v === "string" ? v : formatar(v);

/** Valor em dinheiro: duas casas e milhares separados por espaço fino (1 609,25 → "1 609.25"). */
export function moeda(v: number | null | undefined): string {
  if (v === null || v === undefined || !Number.isFinite(v)) return "—";
  const [inteiro, frac] = Math.abs(v).toFixed(2).split(".");
  const grupos = inteiro.replace(/\B(?=(\d{3})+(?!\d))/g, " ");
  return `${v < 0 && Number(v.toFixed(2)) !== 0 ? "−" : ""}${grupos}.${frac}`;
}

export const pct = (v: number | null | undefined, casas = 6) =>
  v === null || v === undefined || !Number.isFinite(v) ? "—" : `${formatar(Number(v.toPrecision(casas + 2)))} %`;

export function tabela(linhas: LinhaResumo[], classe = "tabela-resultado"): HTMLTableElement {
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

// ------------------------------------------------------------------ painel

export interface Aba {
  id: string;
  nome: string;
  montar: () => void;
}

export interface Painel {
  dlg: HTMLDialogElement;
  lateral: HTMLElement;
  areaPlots: HTMLDivElement;
  mostrarStatus(texto: string, erro?: boolean): void;
  areas(n: number): HTMLDivElement[];
  desenhar(alvo: HTMLDivElement, dados: object[], layout: object): Promise<void>;
  campo(rotulo: string, controle: HTMLElement, dica?: string): HTMLLabelElement;
  entrada(nome: string, valor: string, aoMudar: (v: string) => void, dica?: string): HTMLInputElement;
  area(nome: string, valor: string, aoMudar: (v: string) => void, dica?: string): HTMLTextAreaElement;
  seletor(nome: string, opcoes: [string, string][], valor: string, aoMudar: (v: string) => void): HTMLSelectElement;
  resultado(): HTMLDivElement;
  /** Recalcula depois de uma pausa na digitação; descarta respostas antigas. */
  agendar(acao: (geracao: number) => Promise<void>, ms?: number): void;
  /** Roda já (ao montar a aba). */
  executar(acao: (geracao: number) => Promise<void>): void;
  atual(geracao: number): boolean;
  comAviso<T>(pedido: Promise<T>): Promise<T>;
}

export function criarPainel(opcoes: {
  id: string;
  titulo: string;
  abas: Omit<Aba, "montar">[];
  abaInicial: string;
  aoTrocarAba: (id: string) => void;
  salvar: () => void;
}): Painel {
  document.getElementById(opcoes.id)?.remove();
  const dlg = document.createElement("dialog");
  dlg.id = opcoes.id;
  dlg.className = "painel painel-grafico";
  const header = document.createElement("header");
  const h2 = document.createElement("h2");
  h2.textContent = opcoes.titulo;
  const seg = document.createElement("div");
  seg.className = "segmentado";
  seg.setAttribute("role", "tablist");
  seg.setAttribute("aria-label", "Ferramenta");
  for (const a of opcoes.abas) {
    const b = document.createElement("button");
    b.type = "button";
    b.dataset.aba = a.id;
    b.textContent = a.nome;
    seg.append(b);
  }
  const fechar = document.createElement("button");
  fechar.type = "button";
  fechar.className = "fechar";
  fechar.title = "Fechar";
  fechar.textContent = "×";
  header.append(h2, seg, fechar);
  const corpo = document.createElement("div");
  corpo.className = "grafico-corpo";
  corpo.innerHTML = `
    <aside class="grafico-lateral"></aside>
    <section class="grafico-area">
      <div class="grafico-status" role="status"></div>
      <div class="plots"></div>
    </section>`;
  dlg.append(header, corpo);
  document.body.append(dlg);

  const lateral = dlg.querySelector<HTMLElement>(".grafico-lateral")!;
  const status = dlg.querySelector<HTMLDivElement>(".grafico-status")!;
  const areaPlots = dlg.querySelector<HTMLDivElement>(".plots")!;
  let plotly: Plotly | null = null;
  let timer: ReturnType<typeof setTimeout> | undefined;
  let geracao = 0;

  const plots = () => [...areaPlots.querySelectorAll<HTMLDivElement>(".plot")];
  const redimensionar = () => plotly && plots().forEach((p) => plotly!.Plots.resize(p));
  window.addEventListener("resize", redimensionar);
  fechar.addEventListener("click", () => dlg.close());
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

  const falhar = (e: Error) => mostrarStatus(e.message, true);

  const painel: Painel = {
    dlg,
    lateral,
    areaPlots,
    mostrarStatus,
    areas(n) {
      const atuais = plots();
      if (atuais.length !== n || areaPlots.children.length !== n) {
        if (plotly) atuais.forEach((p) => plotly!.purge(p));
        areaPlots.replaceChildren(
          ...Array.from({ length: n }, () => Object.assign(document.createElement("div"), { className: "plot" })),
        );
      }
      areaPlots.dataset.quantos = String(n);
      return plots();
    },
    async desenhar(alvo, dados, layout) {
      plotly ??= await carregarPlotly();
      await plotly.react(alvo, dados, layout, CONFIG);
    },
    campo(rotulo, controle, dica = "") {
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
    },
    entrada(nome, valor, aoMudar, dica = "") {
      const i = document.createElement("input");
      i.type = "text";
      i.name = nome;
      i.value = valor;
      i.placeholder = dica;
      i.spellcheck = false;
      i.autocapitalize = "off";
      i.addEventListener("input", () => aoMudar(i.value));
      return i;
    },
    area(nome, valor, aoMudar, dica = "") {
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
    },
    seletor(nome, itens, valor, aoMudar) {
      const s = document.createElement("select");
      s.name = nome;
      for (const [v, t] of itens) {
        const o = document.createElement("option");
        o.value = v;
        o.textContent = t;
        o.selected = v === valor;
        s.append(o);
      }
      s.addEventListener("change", () => aoMudar(s.value));
      return s;
    },
    resultado() {
      const r = document.createElement("div");
      r.className = "est-resultado";
      r.setAttribute("aria-live", "polite");
      return r;
    },
    agendar(acao, ms = 350) {
      clearTimeout(timer);
      opcoes.salvar();
      timer = setTimeout(() => void acao(++geracao).catch(falhar), ms);
    },
    executar(acao) {
      void acao(++geracao).catch(falhar);
    },
    atual: (g) => g === geracao,
    async comAviso(pedido) {
      const aviso = setTimeout(() => mostrarStatus("Calculando…"), 400);
      try {
        return await pedido;
      } finally {
        clearTimeout(aviso);
      }
    },
  };

  function trocarAba(id: string): void {
    geracao++;
    clearTimeout(timer);
    mostrarStatus("");
    painel.areas(0); // sem gráficos da aba anterior enquanto a nova calcula
    for (const b of dlg.querySelectorAll<HTMLButtonElement>("[data-aba]")) {
      b.setAttribute("aria-selected", String(b.dataset.aba === id));
      b.setAttribute("aria-pressed", String(b.dataset.aba === id));
    }
    opcoes.aoTrocarAba(id);
    opcoes.salvar();
  }
  for (const b of dlg.querySelectorAll<HTMLButtonElement>("[data-aba]"))
    b.addEventListener("click", () => trocarAba(b.dataset.aba!));
  dlg.showModal();
  queueMicrotask(() => trocarAba(opcoes.abas.some((a) => a.id === opcoes.abaInicial) ? opcoes.abaInicial : opcoes.abas[0].id));
  return painel;
}

/** Diálogo simples (sem abas nem gráficos), no mesmo estilo dos painéis. */
export function criarDialogo(id: string, tituloTexto: string, classe = ""): {
  dlg: HTMLDialogElement;
  header: HTMLElement;
  corpo: HTMLDivElement;
} {
  document.getElementById(id)?.remove();
  const dlg = document.createElement("dialog");
  dlg.id = id;
  dlg.className = `painel painel-grafico ${classe}`.trim();
  const header = document.createElement("header");
  const h2 = document.createElement("h2");
  h2.textContent = tituloTexto;
  const fechar = document.createElement("button");
  fechar.type = "button";
  fechar.className = "fechar";
  fechar.title = "Fechar";
  fechar.textContent = "×";
  fechar.addEventListener("click", () => dlg.close());
  header.append(h2, fechar);
  const corpo = document.createElement("div");
  corpo.className = "dialogo-corpo";
  dlg.append(header, corpo);
  dlg.addEventListener("close", () => dlg.remove());
  document.body.append(dlg);
  return { dlg, header, corpo };
}

export function botao(texto: string, titulo: string, acao: () => void, classe = ""): HTMLButtonElement {
  const b = document.createElement("button");
  b.type = "button";
  b.textContent = texto;
  b.title = titulo;
  if (classe) b.className = classe;
  b.addEventListener("click", acao);
  return b;
}
