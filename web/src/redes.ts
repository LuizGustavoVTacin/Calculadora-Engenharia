// Painel de micro-ondas: carta de Smith (cargas, Γ, VSWR, casamento por toco), arquivos
// Touchstone (|Sij| × f, Smith, estabilidade K/μ) e projeto de amplificador (estabilidade,
// ganho máximo, casamento conjugado e círculos de estabilidade).
//
// O arquivo Touchstone é lido no próprio aparelho (FileReader): nada é enviado a lugar nenhum.

import * as estado from "./estado";
import { carregarPlotly, corSlot, css, formatar } from "./grafico";
import type { Motor } from "./motor";
import type {
  AnaliseRede,
  CirculoSmith,
  InfoGama,
  ItemSmith,
  RespostaAmplificador,
} from "./tipos";

type Plotly = Awaited<ReturnType<typeof carregarPlotly>>;
type Aba = "smith" | "touchstone" | "amplificador";

interface ItemUI {
  id: string;
  tipo: "z" | "gama";
  valor: string;
}

interface EstadoRedes {
  aba: Aba;
  z0: string;
  itens: ItemUI[];
  proximoId: number;
  amp: Record<"s11" | "s21" | "s12" | "s22", string>;
  touchstone: { nome: string; texto: string } | null;
  parametros: string[]; // Sij mostrados no gráfico de magnitude
}

const MAX_SALVAR = 1_000_000; // arquivos maiores não são guardados no aparelho

function padrao(): EstadoRedes {
  return {
    aba: "smith",
    z0: "50",
    itens: [{ id: "1", tipo: "z", valor: "60 - 80i" }],
    proximoId: 2,
    // Pozar, exemplo 12.3 (GaAs FET a 4 GHz)
    amp: { s11: "0.72∠-116°", s21: "2.6∠76°", s12: "0.03∠57°", s22: "0.73∠-54°" },
    touchstone: null,
    parametros: [],
  };
}

// ------------------------------------------------------------------ formatação

const fx = (v: number | null | undefined) => (v === null || v === undefined ? "—" : formatar(v));
const polar = (m: number, ang: number) => `${formatar(m)}∠${formatar(Number(ang.toFixed(4)))}°`;
function retangular(re: number, im: number, sufixo = ""): string {
  const sinal = im < 0 ? "−" : "+";
  return `${formatar(re)} ${sinal} ${formatar(Math.abs(im))}j${sufixo}`;
}
const gamaTexto = (g: InfoGama) => polar(g.modulo, g.angulo);

function celulas(linhas: [string, string][]): HTMLTableElement {
  const t = document.createElement("table");
  t.className = "tabela-resultado";
  for (const [k, v] of linhas) {
    const tr = document.createElement("tr");
    const th = document.createElement("th");
    th.scope = "row";
    th.textContent = k;
    const td = document.createElement("td");
    td.textContent = v;
    tr.append(th, td);
    t.append(tr);
  }
  return t;
}

// ------------------------------------------------------------------ Plotly

function tema() {
  const texto = css("--texto"), suave = css("--suave"), borda = css("--borda"), fundo = css("--painel");
  return { texto, suave, borda, fundo };
}

function layoutBase(extra: Record<string, unknown> = {}): Record<string, unknown> {
  const t = tema();
  return {
    paper_bgcolor: t.fundo,
    plot_bgcolor: t.fundo,
    font: { color: t.texto, family: "system-ui, Segoe UI, Roboto, sans-serif", size: 12 },
    margin: { l: 52, r: 16, t: 28, b: 44 },
    legend: { orientation: "h", x: 0, y: 1.02, yanchor: "bottom", bgcolor: "rgba(0,0,0,0)" },
    hoverlabel: { bgcolor: t.fundo, bordercolor: t.borda, font: { color: t.texto } },
    ...extra,
  };
}

function layoutSmith(): Record<string, unknown> {
  const t = tema();
  const eixo = { color: t.suave, gridcolor: t.borda, linecolor: t.suave, tickfont: { size: 10 } };
  return layoutBase({
    margin: { l: 24, r: 24, t: 36, b: 24 },
    smith: { bgcolor: t.fundo, realaxis: eixo, imaginaryaxis: eixo },
    showlegend: true,
  });
}

function eixoCartesiano(titulo: string): Record<string, unknown> {
  const t = tema();
  return {
    title: { text: titulo, font: { size: 12 } },
    color: t.suave, gridcolor: t.borda, zerolinecolor: t.suave, linecolor: t.borda,
    showspikes: true, spikemode: "across", spikethickness: 1, spikecolor: t.suave, spikedash: "dot",
  }; // prettier-ignore
}

const CONFIG = { responsive: true, displaylogo: false, modeBarButtonsToRemove: ["select2d", "lasso2d"] };

function curvaSmith(c: CirculoSmith, nome: string, cor: string, extra: Record<string, unknown> = {}) {
  return {
    type: "scattersmith", mode: "lines", real: c.re, imag: c.im, name: nome,
    line: { color: cor, width: 2, dash: "dash" }, hoverinfo: "skip", ...extra,
  }; // prettier-ignore
}

function pontoSmith(z: [number, number], nome: string, cor: string, texto: string) {
  return {
    type: "scattersmith", mode: "markers", real: [z[0]], imag: [z[1]], name: nome,
    marker: { color: cor, size: 10, line: { color: tema().fundo, width: 2 } },
    hovertemplate: `${nome}<br>${texto}<extra></extra>`,
  }; // prettier-ignore
}

// ------------------------------------------------------------------ painel

export function abrirRedes({ motor }: { motor: Motor }): void {
  document.getElementById("painel-redes")?.remove();
  const est: EstadoRedes = { ...padrao(), ...(estado.estadoRedes() as Partial<EstadoRedes>) };
  const salvar = () => {
    const copia = { ...est };
    if (copia.touchstone && copia.touchstone.texto.length > MAX_SALVAR) copia.touchstone = null;
    estado.salvarEstadoRedes(copia);
  };

  const dlg = document.createElement("dialog");
  dlg.id = "painel-redes";
  dlg.className = "painel painel-grafico";
  dlg.innerHTML = `
    <header>
      <h2>Micro-ondas</h2>
      <div class="segmentado" role="tablist" aria-label="Ferramenta">
        <button type="button" data-aba="smith">Carta de Smith</button>
        <button type="button" data-aba="touchstone">Touchstone</button>
        <button type="button" data-aba="amplificador">Amplificador</button>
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
  let analise: AnaliseRede | null = null;
  let indiceF = 0;

  const plots = () => [...areaPlots.querySelectorAll<HTMLDivElement>(".plot")];
  const redimensionar = () => plotly && plots().forEach((p) => plotly!.Plots.resize(p));
  window.addEventListener("resize", redimensionar);
  dlg.querySelector(".fechar")!.addEventListener("click", () => dlg.close());
  dlg.addEventListener("close", () => {
    if (plotly) plots().forEach((p) => plotly!.purge(p));
    window.removeEventListener("resize", redimensionar);
    dlg.remove();
  });

  function mostrarStatus(texto: string, erro = false): void {
    status.textContent = texto;
    status.classList.toggle("erro", erro);
  }

  /** Cria (ou reaproveita) n áreas de gráfico empilhadas. */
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

  function campo(rotulo: string, input: HTMLInputElement | HTMLSelectElement): HTMLLabelElement {
    const l = document.createElement("label");
    l.className = "campo";
    const s = document.createElement("span");
    s.textContent = rotulo;
    l.append(s, input);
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
    i.addEventListener("input", () => aoMudar(i.value));
    return i;
  }

  let timer: ReturnType<typeof setTimeout> | undefined;
  function agendar(acao: () => Promise<void>, ms = 350): void {
    clearTimeout(timer);
    salvar();
    timer = setTimeout(() => void acao().catch((e: Error) => mostrarStatus(e.message, true)), ms);
  }

  // ================================================================ Carta de Smith

  function montarSmith(): void {
    lateral.replaceChildren();
    lateral.append(campo("Z0 (Ω)", entrada("z0", est.z0, (v) => ((est.z0 = v), agendar(atualizarSmith)))));
    const lista = document.createElement("section");
    lista.className = "tracos";
    lista.setAttribute("aria-label", "Pontos");
    lateral.append(lista);
    const desenharLista = () => lista.replaceChildren(...est.itens.map(linhaItem));
    const linhaItem = (it: ItemUI, k: number): HTMLElement => {
      const div = document.createElement("div");
      div.className = "traco";
      div.dataset.id = it.id;
      div.style.setProperty("--cor-traco", corSlot(k));
      const topo = document.createElement("div");
      topo.className = "traco-topo";
      const nome = document.createElement("span");
      nome.className = "traco-nome";
      nome.textContent = `P${it.id}`;
      const tipo = document.createElement("select");
      tipo.name = "tipo";
      for (const [v, t] of [["z", "Impedância (Ω)"], ["gama", "Coeficiente Γ"]]) {
        const o = document.createElement("option");
        o.value = v;
        o.textContent = t;
        o.selected = v === it.tipo;
        tipo.append(o);
      }
      tipo.addEventListener("change", () => {
        it.tipo = tipo.value as ItemUI["tipo"];
        agendar(atualizarSmith, 0);
      });
      const remover = document.createElement("button");
      remover.type = "button";
      remover.className = "traco-remover";
      remover.textContent = "×";
      remover.title = "Remover ponto";
      remover.addEventListener("click", () => {
        est.itens = est.itens.filter((x) => x !== it);
        desenharLista();
        agendar(atualizarSmith, 0);
      });
      topo.append(nome, tipo, remover);
      const valor = entrada("valor", it.valor, (v) => ((it.valor = v), agendar(atualizarSmith)), "60 - 80i, 0.5∠30°, R + jωL…");
      valor.setAttribute("aria-label", `Valor do ponto P${it.id}`);
      const resultado = document.createElement("div");
      resultado.className = "item-resultado";
      div.append(topo, valor, resultado);
      return div;
    };
    desenharLista();
    const acoes = document.createElement("div");
    acoes.className = "painel-acoes";
    const mais = document.createElement("button");
    mais.type = "button";
    mais.textContent = "+ Ponto";
    mais.addEventListener("click", () => {
      est.itens.push({ id: String(est.proximoId++), tipo: "z", valor: "" });
      desenharLista();
      lista.querySelector<HTMLInputElement>(".traco:last-child input[name=valor]")?.focus();
      salvar();
    });
    acoes.append(mais);
    const dica = document.createElement("p");
    dica.className = "solve-dica";
    dica.textContent =
      "Aceita expressões e variáveis da calculadora (ex.: ZL, 2*pi*1e9*5n*i + 25) e prefixos SI. " +
      "Para cada ponto: Γ, VSWR, perda de retorno e o casamento com toco em paralelo.";
    lateral.append(acoes, dica);
  }

  async function atualizarSmith(): Promise<void> {
    const r = await motor.smith({ z0: est.z0, itens: est.itens });
    const [alvo] = areas(1);
    if (!r.ok) {
      mostrarStatus(r.erro, true);
      return;
    }
    mostrarStatus("");
    const dados: object[] = [];
    r.itens.forEach((it: ItemSmith, k: number) => {
      const caixa = lateral.querySelector<HTMLElement>(`.traco[data-id="${it.id}"] .item-resultado`);
      const div = caixa?.closest<HTMLElement>(".traco");
      div?.classList.toggle("com-erro", !it.ok && Boolean(it.erro));
      if (!caixa) return;
      caixa.replaceChildren();
      if (!it.ok) {
        if (it.erro) caixa.append(Object.assign(document.createElement("div"), { className: "traco-erro", textContent: `Erro: ${it.erro}` }));
        return;
      }
      const cor = corSlot(k);
      const linhas: [string, string][] = [
        ["ZL", it.zl ? retangular(it.zl[0], it.zl[1], " Ω") : "∞"],
        ["z = ZL/Z0", it.z ? retangular(it.z[0], it.z[1]) : "∞"],
        ["Γ", gamaTexto(it)],
        ["VSWR", fx(it.vswr)],
        ["Perda de retorno", it.rl_db === null ? "∞" : `${formatar(it.rl_db)} dB`],
      ];
      caixa.append(celulas(linhas));
      if (it.tocos.length) {
        const t = document.createElement("table");
        t.className = "tabela-tocos";
        t.innerHTML = "<caption>Toco em paralelo (comprimentos em λ)</caption><tr><th>d</th><th>aberto</th><th>curto</th></tr>";
        for (const s of it.tocos) {
          const tr = document.createElement("tr");
          for (const v of [s.d, s.aberto, s.curto]) {
            const td = document.createElement("td");
            td.textContent = formatar(Number(v.toPrecision(6)));
            tr.append(td);
          }
          t.append(tr);
        }
        caixa.append(t);
      }
      dados.push(curvaSmith(it.circulo, `VSWR P${it.id}`, cor, { showlegend: false, line: { color: cor, width: 1, dash: "dot" } }));
      if (it.z) dados.push(pontoSmith(it.z, `P${it.id}`, cor, `Γ = ${gamaTexto(it)}<br>VSWR = ${fx(it.vswr)}`));
    });
    await desenhar(alvo, dados, layoutSmith());
  }

  // ================================================================ Touchstone

  function montarTouchstone(): void {
    lateral.replaceChildren();
    const arquivo = document.createElement("input");
    arquivo.type = "file";
    arquivo.name = "arquivo";
    arquivo.accept = ".s1p,.s2p,.s3p,.s4p,.ts,.snp,text/plain";
    arquivo.addEventListener("change", async () => {
      const f = arquivo.files?.[0];
      if (!f) return;
      if (f.size > 20_000_000) return mostrarStatus("arquivo grande demais (máximo 20 MB)", true);
      est.touchstone = { nome: f.name, texto: await f.text() };
      indiceF = 0;
      salvar();
      void carregarTouchstone();
    });
    lateral.append(campo("Arquivo Touchstone (.s1p, .s2p, …, .ts)", arquivo));
    const info = document.createElement("div");
    info.className = "ts-info";
    lateral.append(info);
    const dica = document.createElement("p");
    dica.className = "solve-dica";
    dica.textContent = "O arquivo é lido no próprio aparelho; nada é enviado pela internet.";
    lateral.append(dica);
  }

  async function carregarTouchstone(): Promise<void> {
    const info = lateral.querySelector<HTMLDivElement>(".ts-info");
    if (!est.touchstone) {
      analise = null;
      areas(0);
      mostrarStatus("Escolha um arquivo Touchstone para ver os parâmetros S.");
      return;
    }
    mostrarStatus("Lendo…");
    const r = await motor.touchstone(est.touchstone.texto, est.touchstone.nome);
    if (!r.ok) {
      analise = null;
      areas(0);
      mostrarStatus(`${est.touchstone.nome}: ${r.erro}`, true);
      return;
    }
    analise = r;
    mostrarStatus("");
    const n = r.portas;
    const todos = Object.keys(r.s);
    if (!est.parametros.length || !est.parametros.every((p) => todos.includes(p))) {
      est.parametros = n <= 2 ? todos : todos.filter((p) => p[0] === p[1] || p === "21");
    }
    indiceF = Math.min(indiceF, r.pontos - 1);
    if (!info) return;
    info.replaceChildren(
      celulas([
        ["Arquivo", est.touchstone.nome],
        ["Portas", String(n)],
        ["Pontos", String(r.pontos)],
        ["Faixa", `${formatar(r.f[0] / 1e9)} a ${formatar(r.f[r.f.length - 1] / 1e9)} GHz`],
        ["Z0", `${formatar(r.z0)} Ω`],
        ["Dados", `${r.parametro} · ${r.formato} · Touchstone ${r.versao}`],
      ]),
    );
    // escolha dos parâmetros mostrados
    const escolha = document.createElement("fieldset");
    escolha.className = "ts-parametros";
    escolha.innerHTML = "<legend>Parâmetros no gráfico</legend>";
    todos.forEach((p) => {
      const l = document.createElement("label");
      const c = document.createElement("input");
      c.type = "checkbox";
      c.value = p;
      c.checked = est.parametros.includes(p);
      c.addEventListener("change", () => {
        est.parametros = todos.filter((x) => (x === p ? c.checked : est.parametros.includes(x)));
        salvar();
        void desenharTouchstone();
      });
      l.append(c, ` S${p}`);
      escolha.append(l);
    });
    info.append(escolha);
    // frequência selecionada (marcador e envio ao amplificador)
    const faixa = document.createElement("input");
    faixa.type = "range";
    faixa.name = "frequencia";
    faixa.min = "0";
    faixa.max = String(r.pontos - 1);
    faixa.value = String(indiceF);
    const rotulo = document.createElement("output");
    const dadosF = document.createElement("div");
    const atualizarF = () => {
      rotulo.textContent = `${formatar(r.f[indiceF] / 1e9)} GHz`;
      const linhas: [string, string][] = todos.filter((p) => n <= 2 || p[0] === p[1] || p === "21").map((p) => {
        const s = r.s[p];
        return [`S${p}`, `${fx(s.db[indiceF])} dB ∠ ${fx(s.fase[indiceF])}°`];
      });
      if (r.quadripolo) {
        const q = r.quadripolo;
        linhas.push(["K", fx(q.k[indiceF])], ["μ", fx(q.mu[indiceF])]);
        linhas.push([q.incondicional[indiceF] ? "MAG" : "MSG", `${fx(q.gmax_db[indiceF])} dB`]);
      }
      dadosF.replaceChildren(celulas(linhas));
    };
    faixa.addEventListener("input", () => {
      indiceF = Number(faixa.value);
      atualizarF();
      void desenharTouchstone();
    });
    const caixaF = document.createElement("div");
    caixaF.className = "ts-frequencia";
    caixaF.append(campo("Frequência", faixa), rotulo, dadosF);
    if (n === 2) {
      const usar = document.createElement("button");
      usar.type = "button";
      usar.textContent = "Projetar amplificador nesta frequência";
      usar.addEventListener("click", () => {
        const s = r.s;
        const v = (p: string) => `${Number(Math.pow(10, (s[p].db[indiceF] ?? -Infinity) / 20).toPrecision(8))}∠${Number((s[p].fase[indiceF] ?? 0).toPrecision(8))}°`;
        est.amp = { s11: v("11"), s21: v("21"), s12: v("12"), s22: v("22") };
        definirAba("amplificador");
      });
      const acoes = document.createElement("div");
      acoes.className = "painel-acoes";
      acoes.append(usar);
      caixaF.append(acoes);
    }
    info.append(caixaF);
    atualizarF();
    await desenharTouchstone();
  }

  async function desenharTouchstone(): Promise<void> {
    const r = analise;
    if (!r) return;
    const ghz = r.f.map((f) => f / 1e9);
    const reflexao = Object.keys(r.s).filter((p) => p[0] === p[1] && est.parametros.includes(p));
    const alvos = areas(r.quadripolo ? 3 : 2);
    const cores = Object.keys(r.s);
    const corDe = (p: string) => corSlot(cores.indexOf(p));
    const marcador = { color: tema().texto, size: 9, symbol: "circle-open", line: { width: 2 } };

    // 1) magnitude em dB × frequência
    const mags: object[] = est.parametros.map((p) => ({
      type: "scatter", mode: "lines", x: ghz, y: r.s[p].db, name: `S${p}`,
      line: { color: corDe(p), width: 2 },
      hovertemplate: `S${p}<br>%{x:.4g} GHz<br>%{y:.4g} dB<extra></extra>`,
    })); // prettier-ignore
    mags.push({
      type: "scatter", mode: "markers", x: est.parametros.map(() => ghz[indiceF]),
      y: est.parametros.map((p) => r.s[p].db[indiceF]), marker: marcador, showlegend: false, hoverinfo: "skip",
    }); // prettier-ignore
    await desenhar(alvos[0], mags, layoutBase({
      xaxis: eixoCartesiano("Frequência (GHz)"), yaxis: eixoCartesiano("|S| (dB)"),
      hovermode: "x unified", showlegend: est.parametros.length > 1,
    })); // prettier-ignore

    // 2) carta de Smith dos parâmetros de reflexão (z = (1 + S)/(1 − S))
    const smith: object[] = [];
    for (const p of reflexao) {
      const s = r.s[p];
      const z = s.re.map((re, k) => {
        const im = s.im[k];
        if (re === null || im === null) return [null, null];
        const den = (1 - re) ** 2 + im ** 2;
        return den < 1e-15 ? [null, null] : [(1 - re * re - im * im) / den, (2 * im) / den];
      });
      smith.push({
        type: "scattersmith", mode: "lines", real: z.map((v) => v[0]), imag: z.map((v) => v[1]),
        name: `S${p}`, line: { color: corDe(p), width: 2 }, text: ghz.map((g) => `${formatar(g)} GHz`),
        hovertemplate: `S${p}<br>%{text}<extra></extra>`,
      }); // prettier-ignore
      const [zr, zi] = z[indiceF];
      if (zr !== null) {
        smith.push({ type: "scattersmith", mode: "markers", real: [zr], imag: [zi], marker: marcador, showlegend: false, hoverinfo: "skip" });
      }
    }
    await desenhar(alvos[1], smith, layoutSmith());

    // 3) estabilidade do quadripolo: K e μ (mesma escala, adimensional)
    if (r.quadripolo) {
      const q = r.quadripolo;
      await desenhar(alvos[2], [
        { type: "scatter", mode: "lines", x: ghz, y: q.k, name: "K (Rollett)", line: { color: corSlot(0), width: 2 } },
        { type: "scatter", mode: "lines", x: ghz, y: q.mu, name: "μ (Edwards-Sinsky)", line: { color: corSlot(1), width: 2 } },
      ], layoutBase({
        xaxis: eixoCartesiano("Frequência (GHz)"), yaxis: eixoCartesiano("Estabilidade"), hovermode: "x unified",
        shapes: [{ type: "line", xref: "paper", x0: 0, x1: 1, y0: 1, y1: 1, line: { color: tema().suave, width: 1, dash: "dash" } }],
        annotations: [{ xref: "paper", x: 0, y: 1, xanchor: "left", yanchor: "top", showarrow: false, text: "estável se K > 1 e |Δ| < 1, ou μ > 1", font: { size: 10, color: tema().suave } }],
      })); // prettier-ignore
    }
  }

  // ================================================================ Amplificador

  function montarAmplificador(): void {
    lateral.replaceChildren();
    const grade = document.createElement("div");
    grade.className = "amp-entradas";
    for (const p of ["s11", "s12", "s21", "s22"] as const) {
      const i = entrada(p, est.amp[p], (v) => ((est.amp[p] = v), agendar(atualizarAmplificador)), "0.72∠-116°");
      grade.append(campo(p.toUpperCase(), i));
    }
    lateral.append(grade);
    const dica = document.createElement("p");
    dica.className = "solve-dica";
    dica.textContent =
      "Parâmetros S do transistor numa frequência (forma polar com ∠ ou retangular). " +
      "Exemplo inicial: Pozar, exemplo 12.3. Também dá para trazer de um arquivo Touchstone.";
    const resultado = document.createElement("div");
    resultado.className = "amp-resultado";
    lateral.append(dica, resultado);
  }

  async function atualizarAmplificador(): Promise<void> {
    const r: RespostaAmplificador = await motor.amplificador(est.amp);
    const caixa = lateral.querySelector<HTMLDivElement>(".amp-resultado");
    const [alvo] = areas(1);
    if (!caixa) return;
    caixa.replaceChildren();
    if (!r.ok) {
      mostrarStatus(r.erro, true);
      return;
    }
    mostrarStatus("");
    const veredito = document.createElement("p");
    veredito.className = `amp-veredito ${r.incondicional ? "estavel" : "instavel"}`;
    veredito.textContent = r.incondicional
      ? "✓ Incondicionalmente estável"
      : "⚠ Potencialmente instável: escolha ΓS e ΓL fora das regiões instáveis";
    const linhas: [string, string][] = [
      ["K", formatar(r.k)],
      ["|Δ|", formatar(r.delta_mod)],
      ["μ", formatar(r.mu)],
      [r.tipo_ganho === "MAG" ? "MAG (ganho máximo disponível)" : "MSG (ganho máximo estável)", `${formatar(r.gmax_db)} dB`],
      ["GTU,max (unilateral)", r.gtu_db === null ? "—" : `${formatar(r.gtu_db)} dB`],
    ];
    const z0 = Number(est.z0) || 50;
    const pontos: object[] = [];
    if (r.gs && r.gl) {
      for (const [nome, g, cor] of [["ΓS", r.gs, corSlot(2)], ["ΓL", r.gl, corSlot(3)]] as const) {
        linhas.push([nome, gamaTexto(g)]);
        if (g.z) {
          linhas.push([`${nome === "ΓS" ? "ZS" : "ZL"} (Z0 = ${formatar(z0)} Ω)`, retangular(g.z[0] * z0, g.z[1] * z0, " Ω")]);
          pontos.push(pontoSmith(g.z, nome, cor, `${nome} = ${gamaTexto(g)}`));
        }
      }
    }
    caixa.append(veredito, celulas(linhas));
    const dados: object[] = [];
    const nomes = { entrada: "Círculo de estabilidade de entrada (plano ΓS)", saida: "Círculo de estabilidade de saída (plano ΓL)" };
    (["entrada", "saida"] as const).forEach((lado, k) => {
      const c = r.circulos[lado];
      if (!c) return;
      dados.push(curvaSmith(c.pontos, nomes[lado], corSlot(k)));
      const nota = document.createElement("p");
      nota.className = "solve-dica";
      nota.textContent = `${nomes[lado]}: centro ${polar(Math.hypot(...c.centro), (Math.atan2(c.centro[1], c.centro[0]) * 180) / Math.PI)}, raio ${formatar(c.raio)}; região estável ${c.estavel_dentro ? "dentro" : "fora"} do círculo.`;
      caixa.append(nota);
    });
    await desenhar(alvo, [...dados, ...pontos], layoutSmith());
  }

  // ================================================================ abas

  function definirAba(aba: Aba): void {
    est.aba = aba;
    salvar();
    dlg.querySelectorAll<HTMLButtonElement>("[data-aba]").forEach((b) => {
      b.setAttribute("aria-selected", String(b.dataset.aba === aba));
      b.setAttribute("aria-pressed", String(b.dataset.aba === aba));
    });
    mostrarStatus("");
    const tarefa =
      aba === "smith"
        ? (montarSmith(), atualizarSmith)
        : aba === "touchstone"
          ? (montarTouchstone(), carregarTouchstone)
          : (montarAmplificador(), atualizarAmplificador);
    void tarefa().catch((e: Error) => mostrarStatus(e.message, true));
  }
  dlg.querySelectorAll<HTMLButtonElement>("[data-aba]").forEach((b) => {
    b.addEventListener("click", () => definirAba(b.dataset.aba as Aba));
  });

  dlg.showModal();
  definirAba(est.aba);
}
