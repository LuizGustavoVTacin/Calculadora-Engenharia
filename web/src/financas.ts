// Painel de finanças: TVM (resolve N, I%YR, PV, PMT ou FV, como a HP), tabelas de
// amortização (Price, SAC, SAM, americano), fluxo de caixa (VPL, TIR, TIRM, payback) e
// conversão de taxas. Sinais da HP: dinheiro recebido é positivo, pago é negativo.

import * as estado from "./estado";
import { corSlot, formatar } from "./grafico";
import type { Motor } from "./motor";
import {
  criarPainel,
  eixo,
  layoutBase,
  moeda,
  pct,
  tabela,
  tema,
  titulo,
  translucida,
  type Painel,
} from "./painel";
import type { RespostaAmortizacao, RespostaFluxo, RespostaTvm, VariavelTvm } from "./tipos";

interface EstadoFinancas {
  aba: string;
  tvm: Record<VariavelTvm, string> & { resolver: VariavelTvm; ppy: string; cpy: string; inicio: boolean };
  amort: { sistema: string; pv: string; i: string; n: string; carencia: string };
  fluxo: { fluxos: string; repeticoes: string; taxa: string; reinvestimento: string };
  taxas: { taxa: string; tipo: string; periodo: string; capitalizacao: string; inflacao: string };
}

function padrao(): EstadoFinancas {
  return {
    aba: "tvm",
    tvm: { n: "360", i: "9", pv: "200000", pmt: "", fv: "0", resolver: "pmt", ppy: "12", cpy: "", inicio: false },
    amort: { sistema: "price", pv: "100000", i: "1", n: "24", carencia: "0" },
    fluxo: { fluxos: "-1000 300 400 500", repeticoes: "", taxa: "10", reinvestimento: "" },
    taxas: { taxa: "12", tipo: "efetiva", periodo: "ano", capitalizacao: "mes", inflacao: "" },
  };
}

const VARIAVEIS: [VariavelTvm, string, string][] = [
  ["n", "N", "número de pagamentos"],
  ["i", "I%YR", "taxa anual em %"],
  ["pv", "PV", "valor presente"],
  ["pmt", "PMT", "pagamento periódico"],
  ["fv", "FV", "valor futuro"],
];

const SISTEMAS: [string, string][] = [
  ["price", "Price (prestações iguais)"],
  ["sac", "SAC (amortizações iguais)"],
  ["sam", "SAM (média Price/SAC)"],
  ["americano", "Americano (só juros; principal no fim)"],
];

const PERIODOS: [string, string][] = [
  ["dia", "ao dia"],
  ["mes", "ao mês"],
  ["bimestre", "ao bimestre"],
  ["trimestre", "ao trimestre"],
  ["semestre", "ao semestre"],
  ["ano", "ao ano"],
];

const CAPITALIZACAO: [string, string][] = [
  ["dia", "diária"],
  ["mes", "mensal"],
  ["bimestre", "bimestral"],
  ["trimestre", "trimestral"],
  ["semestre", "semestral"],
  ["ano", "anual"],
];

/** Barras do diagrama de fluxo de caixa: entradas numa cor, saídas em outra. */
function barrasFluxo(fluxos: number[], nome = "Fluxo") {
  const corEntrada = corSlot(2), corSaida = corSlot(7); // prettier-ignore
  return {
    type: "bar", x: fluxos.map((_, t) => t), y: fluxos, name: nome,
    marker: { color: fluxos.map((v) => (v >= 0 ? corEntrada : corSaida)), line: { color: tema().fundo, width: 1 } },
    hovertemplate: "t = %{x}<br>%{y:,.2f}<extra></extra>",
  }; // prettier-ignore
}

/** Diagrama esquemático (fora de escala, como nos livros): toda seta aparece, mesmo um PMT
 *  de 1 600 ao lado de um PV de 200 000; o valor real fica no rótulo e na dica. Com muitos
 *  períodos, os do meio viram reticências. */
function diagramaEsquematico(fluxos: number[]) {
  const n = fluxos.length;
  const indices: (number | null)[] = n <= 16 ? fluxos.map((_, t) => t) : [0, 1, 2, 3, null, n - 3, n - 2, n - 1];
  const valores = indices.map((t) => (t === null ? 0 : fluxos[t]));
  const maior = Math.max(...valores.map(Math.abs), 1e-300);
  const altura = valores.map((v) => (v === 0 ? 0 : Math.sign(v) * (0.35 + 0.65 * Math.abs(v) / maior)));
  // rótulo no primeiro valor de cada sequência de valores iguais (as reticências não contam)
  const x = indices.map((t) => (t === null ? "…" : String(t)));
  const anotacoes = valores.flatMap((v, k) => {
    const anterior = valores.slice(0, k).filter((_, m) => indices[m] !== null).pop();
    if (v === 0 || (anterior === v && indices[k - 1] !== null)) return [];
    if (anterior === v) return [];
    return [{
      x: x[k], y: altura[k], text: moeda(v), showarrow: false, yshift: v > 0 ? 10 : -10,
      yanchor: v > 0 ? "bottom" : "top", font: { color: tema().texto, size: 11 },
    }]; // prettier-ignore
  });
  const corEntrada = corSlot(2), corSaida = corSlot(7); // prettier-ignore
  const traco = {
    type: "bar", x, y: altura, customdata: valores, name: "Fluxo",
    marker: { color: valores.map((v) => (v >= 0 ? corEntrada : corSaida)) },
    hovertemplate: "t = %{x}<br>%{customdata:,.2f}<extra></extra>",
  }; // prettier-ignore
  return { traco, anotacoes };
}

export function abrirFinancas({ motor }: { motor: Motor }): void {
  const salvo = estado.estadoFinancas() as Partial<EstadoFinancas>;
  const base = padrao();
  const est: EstadoFinancas = {
    ...base,
    ...salvo,
    tvm: { ...base.tvm, ...salvo.tvm },
    amort: { ...base.amort, ...salvo.amort },
    fluxo: { ...base.fluxo, ...salvo.fluxo },
    taxas: { ...base.taxas, ...salvo.taxas },
  };
  const salvar = () => estado.salvarEstadoFinancas(est);
  const MONTAR: Record<string, () => void> = {};
  const p: Painel = criarPainel({
    id: "painel-financas",
    titulo: "Finanças",
    abas: [
      { id: "tvm", nome: "TVM" },
      { id: "amort", nome: "Amortização" },
      { id: "fluxo", nome: "Fluxo de caixa" },
      { id: "taxas", nome: "Taxas" },
    ],
    abaInicial: est.aba,
    aoTrocarAba: (id) => {
      est.aba = id;
      MONTAR[id]();
    },
    salvar,
  });

  // ================================================================ TVM

  MONTAR.tvm = () => {
    const t = est.tvm;
    const saida = p.resultado();
    const grade = document.createElement("div");
    grade.className = "fin-tvm";
    const entradas = new Map<VariavelTvm, HTMLInputElement>();
    for (const [chave, rotulo, dica] of VARIAVEIS) {
      const linha = document.createElement("div");
      linha.className = "fin-tvm-linha";
      const radio = document.createElement("input");
      radio.type = "radio";
      radio.name = "resolver";
      radio.value = chave;
      radio.checked = t.resolver === chave;
      radio.title = `Resolver ${rotulo}`;
      radio.setAttribute("aria-label", `Resolver ${rotulo}`);
      radio.addEventListener("change", () => {
        t.resolver = chave;
        marcar();
        p.agendar(atualizar, 0);
      });
      const entrada = p.entrada(chave, t[chave], (v) => ((t[chave] = v), p.agendar(atualizar)), dica);
      entrada.inputMode = "decimal";
      entradas.set(chave, entrada);
      const nome = document.createElement("span");
      nome.className = "fin-tvm-nome";
      nome.textContent = rotulo;
      linha.append(radio, nome, entrada);
      grade.append(linha);
    }
    const marcar = () => {
      for (const [chave, entrada] of entradas) {
        const alvo = chave === t.resolver;
        entrada.readOnly = alvo;
        entrada.classList.toggle("resolvido", alvo);
        if (alvo) entrada.placeholder = "resolvido";
      }
    };
    marcar();
    const opcoes = document.createElement("div");
    opcoes.className = "amp-entradas";
    opcoes.append(
      p.campo("P/YR", p.entrada("ppy", t.ppy, (v) => ((t.ppy = v), p.agendar(atualizar)))),
      p.campo("C/YR", p.entrada("cpy", t.cpy, (v) => ((t.cpy = v), p.agendar(atualizar)), "= P/YR")),
    );
    const modo = p.seletor(
      "inicio",
      [["fim", "Pagamentos no fim do período (END)"], ["inicio", "Pagamentos no início (BEGIN)"]],
      t.inicio ? "inicio" : "fim",
      (v) => ((t.inicio = v === "inicio"), p.agendar(atualizar, 0)),
    );
    const dica = document.createElement("p");
    dica.className = "solve-dica";
    dica.textContent =
      "Marque a variável a resolver. Sinais: recebido positivo, pago negativo. Aceita expressões (30*12).";
    p.lateral.replaceChildren(grade, opcoes, p.campo("Modo", modo), dica, saida);

    const atualizar = async (g: number) => {
      const pedido = {
        n: t.n, i: t.i, pv: t.pv, pmt: t.pmt, fv: t.fv, resolver: t.resolver, ppy: t.ppy || "1",
        cpy: t.cpy || t.ppy || "1", inicio: t.inicio,
      }; // prettier-ignore
      const r = await p.comAviso(motor.tvm(pedido));
      if (!p.atual(g)) return;
      if (!r.ok) {
        saida.replaceChildren();
        entradas.get(t.resolver)!.value = "";
        return p.mostrarStatus(r.erro, true);
      }
      const valor = r.valores[t.resolver];
      const texto = t.resolver === "n" || t.resolver === "i" ? formatar(valor) : String(Number(valor.toFixed(10)));
      entradas.get(t.resolver)!.value = texto;
      t[t.resolver] = texto;
      salvar();
      p.mostrarStatus(`${VARIAVEIS.find(([k]) => k === t.resolver)![1]} = ${formatar(valor)}`);
      saida.replaceChildren(
        tabela([
          { rotulo: "Taxa por período", valor: pct(r.taxa_periodo) },
          { rotulo: "Taxa efetiva anual", valor: pct(r.taxa_efetiva_anual) },
          { rotulo: "Total dos pagamentos (N·PMT)", valor: moeda(r.total_pagamentos) },
          { rotulo: "Juros totais", valor: moeda(r.juros_totais) },
        ]),
      );
      await desenharTvm(r);
    };
    p.executar(atualizar);
  };

  async function desenharTvm(r: Extract<RespostaTvm, { ok: true }>): Promise<void> {
    if (!r.fluxos.length) {
      p.areas(0);
      return p.mostrarStatus("Gráficos só até 600 períodos");
    }
    const [pFluxo, pSaldo] = p.areas(2);
    const diagrama = diagramaEsquematico(r.fluxos);
    await p.desenhar(
      pFluxo,
      [diagrama.traco],
      layoutBase({
        annotations: diagrama.anotacoes,
        title: titulo("Fluxo de caixa, fora de escala (verde: recebido; vermelho: pago)"),
        xaxis: eixo("Período", { type: "category", showgrid: false }),
        yaxis: eixo("", { showticklabels: false, showgrid: false, range: [-1.3, 1.3], zerolinewidth: 2 }),
        showlegend: false, bargap: 0.55,
      }),
    ); // prettier-ignore
    await p.desenhar(
      pSaldo,
      [
        {
          type: "scatter", mode: "lines", x: r.saldos.map((_, k) => k), y: r.saldos, name: "Saldo",
          line: { color: corSlot(0), width: 2 }, fill: "tozeroy", fillcolor: translucida(corSlot(0), 0.12),
          hovertemplate: "fim do período %{x}<br>saldo %{y:,.2f}<extra></extra>",
        },
      ],
      layoutBase({ title: titulo("Saldo ao fim de cada período"), xaxis: eixo("Período"), yaxis: eixo("Saldo"), showlegend: false }),
    ); // prettier-ignore
  }

  // ================================================================ Amortização

  MONTAR.amort = () => {
    const a = est.amort;
    const saida = p.resultado();
    const linha1 = document.createElement("div");
    linha1.className = "amp-entradas";
    linha1.append(
      p.campo("Valor financiado", p.entrada("pv", a.pv, (v) => ((a.pv = v), p.agendar(atualizar)))),
      p.campo("Taxa por período (%)", p.entrada("i", a.i, (v) => ((a.i = v), p.agendar(atualizar)))),
      p.campo("Prestações", p.entrada("n", a.n, (v) => ((a.n = v), p.agendar(atualizar)))),
      p.campo("Carência (períodos)", p.entrada("carencia", a.carencia, (v) => ((a.carencia = v), p.agendar(atualizar)))),
    );
    p.lateral.replaceChildren(
      p.campo("Sistema", p.seletor("sistema", SISTEMAS, a.sistema, (v) => ((a.sistema = v), p.agendar(atualizar, 0)))),
      linha1,
      saida,
    );
    const atualizar = async (g: number) => {
      const r = await p.comAviso(motor.amortizacao({ ...a }));
      if (!p.atual(g)) return;
      if (!r.ok) {
        saida.replaceChildren();
        return p.mostrarStatus(r.erro, true);
      }
      p.mostrarStatus(r.nome);
      saida.replaceChildren(
        tabela([
          { rotulo: "Total das prestações", valor: moeda(r.totais.prestacoes) },
          { rotulo: "Total de juros", valor: moeda(r.totais.juros) },
          { rotulo: "Total amortizado", valor: moeda(r.totais.amortizacao) },
          { rotulo: "1ª prestação", valor: moeda(r.linhas[1]?.[1]) },
          { rotulo: "Última prestação", valor: moeda(r.linhas[r.linhas.length - 1][1]) },
        ]),
        tabelaAmortizacao(r),
      );
      await desenharAmortizacao(r);
    };
    p.executar(atualizar);
  };

  function tabelaAmortizacao(r: Extract<RespostaAmortizacao, { ok: true }>): HTMLElement {
    const caixa = document.createElement("div");
    caixa.className = "fin-tabela";
    const t = document.createElement("table");
    t.className = "tabela-tocos fin-amortizacao";
    t.innerHTML = "<thead><tr><th>k</th><th>Prestação</th><th>Juros</th><th>Amortização</th><th>Saldo</th></tr></thead>";
    const corpo = document.createElement("tbody");
    for (const [k, prest, juros, amort, saldo] of r.linhas) {
      const tr = document.createElement("tr");
      for (const v of [String(k), moeda(prest), moeda(juros), moeda(amort), moeda(saldo)]) {
        const td = document.createElement("td");
        td.textContent = v;
        tr.append(td);
      }
      corpo.append(tr);
    }
    t.append(corpo);
    caixa.append(t);
    return caixa;
  }

  async function desenharAmortizacao(r: Extract<RespostaAmortizacao, { ok: true }>): Promise<void> {
    const corpo = r.linhas.slice(1);
    const ks = corpo.map((l) => l[0]);
    const [pComp, pSaldo] = p.areas(2);
    await p.desenhar(
      pComp,
      [
        {
          type: "bar", x: ks, y: corpo.map((l) => l[3]), name: "Amortização", marker: { color: corSlot(0) },
          hovertemplate: "k = %{x}<br>amortização %{y:,.2f}<extra></extra>",
        },
        {
          type: "bar", x: ks, y: corpo.map((l) => l[2]), name: "Juros", marker: { color: corSlot(1) },
          hovertemplate: "k = %{x}<br>juros %{y:,.2f}<extra></extra>",
        },
      ],
      layoutBase({
        title: titulo("Composição de cada prestação"), barmode: "stack", bargap: 0.15, xaxis: eixo("Prestação"),
        yaxis: eixo("Valor"),
      }),
    ); // prettier-ignore
    await p.desenhar(
      pSaldo,
      [
        {
          type: "scatter", mode: "lines", x: r.linhas.map((l) => l[0]), y: r.linhas.map((l) => l[4]), name: "Saldo devedor",
          line: { color: corSlot(0), width: 2, shape: "hv" }, fill: "tozeroy", fillcolor: translucida(corSlot(0), 0.12),
          hovertemplate: "após k = %{x}<br>saldo %{y:,.2f}<extra></extra>",
        },
      ],
      layoutBase({ title: titulo("Saldo devedor"), xaxis: eixo("Prestação"), yaxis: eixo("Saldo"), showlegend: false }),
    ); // prettier-ignore
  }

  // ================================================================ Fluxo de caixa

  MONTAR.fluxo = () => {
    const f = est.fluxo;
    const saida = p.resultado();
    const taxasDiv = document.createElement("div");
    taxasDiv.className = "amp-entradas";
    taxasDiv.append(
      p.campo("TMA (% por período)", p.entrada("taxa", f.taxa, (v) => ((f.taxa = v), p.agendar(atualizar)))),
      p.campo(
        "Reinvestimento (%)",
        p.entrada("reinvestimento", f.reinvestimento, (v) => ((f.reinvestimento = v), p.agendar(atualizar)), "= TMA"),
      ),
    );
    p.lateral.replaceChildren(
      p.campo(
        "Fluxos (o primeiro é o fluxo 0)",
        p.area("fluxos", f.fluxos, (v) => ((f.fluxos = v), p.agendar(atualizar)), "-1000 300 400 500"),
      ),
      p.campo(
        "Repetições",
        p.area("repeticoes", f.repeticoes, (v) => ((f.repeticoes = v), p.agendar(atualizar)), "opcional: quantas vezes cada fluxo"),
      ),
      taxasDiv,
      saida,
    );
    const atualizar = async (g: number) => {
      const r = await p.comAviso(motor.fluxoCaixa({ ...f }));
      if (!p.atual(g)) return;
      if (!r.ok) {
        saida.replaceChildren();
        return p.mostrarStatus(r.erro, true);
      }
      p.mostrarStatus(r.avisos.join(" · "));
      const veredito = document.createElement("p");
      veredito.className = `amp-veredito est-veredito ${r.vpl >= 0 ? "mantem" : "rejeita"}`;
      veredito.textContent =
        r.vpl >= 0
          ? `✓ VPL = ${moeda(r.vpl)} ≥ 0: viável à TMA de ${formatar(r.taxa)} %`
          : `✗ VPL = ${moeda(r.vpl)} < 0: inviável à TMA de ${formatar(r.taxa)} %`;
      const periodos = (v: number | null) => (v === null ? "não se paga" : `${formatar(Number(v.toPrecision(8)))} períodos`);
      saida.replaceChildren(
        veredito,
        tabela([
          { rotulo: "VPL", valor: moeda(r.vpl) },
          { rotulo: r.tir.length > 1 ? "TIRs" : "TIR", valor: r.tir.length ? r.tir.map((t) => pct(t)).join("; ") : "—" },
          { rotulo: "TIRM", valor: pct(r.tirm) },
          { rotulo: "Payback simples", valor: periodos(r.payback) },
          { rotulo: "Payback descontado", valor: periodos(r.payback_descontado) },
          { rotulo: "Índice de lucratividade", valor: r.il === null ? "—" : formatar(Number(r.il.toPrecision(8))) },
          { rotulo: "Períodos", valor: String(r.n) },
        ]),
      );
      await desenharFluxo(r);
    };
    p.executar(atualizar);
  };

  async function desenharFluxo(r: Extract<RespostaFluxo, { ok: true }>): Promise<void> {
    const [pFluxo, pPerfil] = p.areas(2);
    const ts = r.fluxos.map((_, t) => t);
    await p.desenhar(
      pFluxo,
      [
        barrasFluxo(r.fluxos, "Fluxo"),
        {
          type: "scatter", mode: "lines+markers", x: ts, y: r.acumulado, name: "Acumulado",
          line: { color: corSlot(0), width: 2 }, marker: { size: 6 },
          hovertemplate: "t = %{x}<br>acumulado %{y:,.2f}<extra></extra>",
        },
        {
          type: "scatter", mode: "lines+markers", x: ts, y: r.acumulado_descontado, name: "Acumulado descontado",
          line: { color: corSlot(1), width: 2, dash: "dash" }, marker: { size: 6 },
          hovertemplate: "t = %{x}<br>descontado %{y:,.2f}<extra></extra>",
        },
      ],
      layoutBase({ title: titulo("Fluxos e saldo acumulado (o payback é onde cruza o zero)"), xaxis: eixo("Período"), yaxis: eixo("Valor"), bargap: 0.3 }),
    ); // prettier-ignore
    const marcas = r.tir.map((t) => ({ x: t, y: 0 }));
    await p.desenhar(
      pPerfil,
      [
        {
          type: "scatter", mode: "lines", x: r.perfil.taxa, y: r.perfil.vpl, name: "VPL(i)",
          line: { color: corSlot(0), width: 2 }, connectgaps: false,
          hovertemplate: "i = %{x:.4g} %<br>VPL %{y:,.2f}<extra></extra>",
        },
        {
          type: "scatter", mode: "markers", x: marcas.map((m) => m.x), y: marcas.map((m) => m.y), name: "TIR",
          marker: { color: corSlot(1), size: 11, line: { color: tema().fundo, width: 2 } },
          hovertemplate: "TIR = %{x:.6g} %<extra></extra>",
        },
        {
          type: "scatter", mode: "markers", x: [r.taxa], y: [r.vpl], name: "TMA",
          marker: { color: corSlot(4), size: 11, symbol: "diamond", line: { color: tema().fundo, width: 2 } },
          hovertemplate: "TMA = %{x} %<br>VPL %{y:,.2f}<extra></extra>",
        },
      ],
      layoutBase({ title: titulo("Perfil do VPL: a TIR é onde a curva cruza o zero"), xaxis: eixo("Taxa (%)"), yaxis: eixo("VPL", { zerolinewidth: 2 }) }),
    ); // prettier-ignore
  }

  // ================================================================ Taxas

  MONTAR.taxas = () => {
    const x = est.taxas;
    const capField = p.campo(
      "Capitalização",
      p.seletor("capitalizacao", CAPITALIZACAO, x.capitalizacao, (v) => ((x.capitalizacao = v), p.agendar(atualizar, 0))),
    );
    const mostrarCap = () => (capField.hidden = x.tipo !== "nominal");
    p.lateral.replaceChildren(
      p.campo("Taxa (%)", p.entrada("taxa", x.taxa, (v) => ((x.taxa = v), p.agendar(atualizar)))),
      p.campo(
        "Tipo",
        p.seletor(
          "tipo",
          [["efetiva", "Efetiva"], ["nominal", "Nominal (proporcional)"], ["continua", "Contínua"]],
          x.tipo,
          (v) => ((x.tipo = v), mostrarCap(), p.agendar(atualizar, 0)),
        ),
      ),
      p.campo("Período da taxa", p.seletor("periodo", PERIODOS, x.periodo, (v) => ((x.periodo = v), p.agendar(atualizar, 0)))),
      capField,
      p.campo("Inflação anual (%)", p.entrada("inflacao", x.inflacao, (v) => ((x.inflacao = v), p.agendar(atualizar)), "opcional, para a taxa real")),
    );
    mostrarCap();
    const atualizar = async (g: number) => {
      const r = await p.comAviso(motor.taxas({ ...x }));
      if (!p.atual(g)) return;
      if (!r.ok) {
        p.areas(0);
        return p.mostrarStatus(r.erro, true);
      }
      p.mostrarStatus("Juros compostos, ano comercial de 360 dias");
      const caixa = document.createElement("div");
      caixa.className = "fin-taxas";
      const ef = document.createElement("table");
      ef.className = "tabela-tocos fin-tabela-taxas";
      ef.innerHTML = "<caption>Taxas efetivas equivalentes</caption>";
      for (const e of r.efetivas) {
        const tr = document.createElement("tr");
        if (e.periodo === x.periodo && x.tipo === "efetiva") tr.className = "selecionado";
        tr.innerHTML = `<th scope="row"></th><td></td>`;
        tr.children[0].textContent = e.rotulo;
        tr.children[1].textContent = pct(e.taxa, 8);
        ef.append(tr);
      }
      const outras = document.createElement("table");
      outras.className = "tabela-tocos fin-tabela-taxas";
      outras.innerHTML = "<caption>Outras formas da mesma taxa</caption>";
      for (const o of r.outras) {
        const tr = document.createElement("tr");
        tr.innerHTML = `<th scope="row"></th><td></td>`;
        tr.children[0].textContent = o.rotulo;
        tr.children[1].textContent = pct(o.taxa, 8);
        outras.append(tr);
      }
      caixa.append(ef, outras);
      p.areas(0);
      p.areaPlots.dataset.quantos = "tabela";
      p.areaPlots.replaceChildren(caixa);
    };
    p.executar(atualizar);
  };
}
