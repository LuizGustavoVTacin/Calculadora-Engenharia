// Planilha: 26 colunas × 200 linhas. Cada célula guarda o texto digitado (número, texto ou
// fórmula "=…"); o cálculo é do núcleo (calceng.planilha), com as opções e as variáveis da
// calculadora. Navegação de planilha: setas, Enter, Tab, F2, Delete, Shift para selecionar,
// Ctrl+C/V/X, Ctrl+D (preencher para baixo, ajustando referências relativas) e Ctrl+Z.

import * as estado from "./estado";
import type { Motor } from "./motor";
import { botao, criarDialogo } from "./painel";
import type { CelulaCalculada, Opcoes } from "./tipos";

const COLUNAS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ";
const LINHAS = 200;

interface EstadoPlanilha {
  celulas: Record<string, string>;
  exibir: "exato" | "aproximado";
  cursor: string;
}

type Pos = { c: number; l: number }; // coluna 0–25, linha 1–200

const ref = (p: Pos) => `${COLUNAS[p.c]}${p.l}`;
function pos(r: string): Pos {
  return { c: COLUNAS.indexOf(r[0]), l: Number(r.slice(1)) };
}
const limitar = (p: Pos): Pos => ({
  c: Math.max(0, Math.min(COLUNAS.length - 1, p.c)),
  l: Math.max(1, Math.min(LINHAS, p.l)),
});

/** Desloca as referências relativas de uma fórmula (o $ fixa coluna ou linha). */
export function ajustarReferencias(conteudo: string, dc: number, dl: number): string {
  if (!conteudo.trim().startsWith("=")) return conteudo;
  return conteudo.replace(
    /(?<![A-Za-z0-9_$])(\$?)([A-Z])(\$?)([1-9]\d{0,2})(?![A-Za-z0-9_(])/g,
    (_todo, fc: string, col: string, fl: string, lin: string) => {
      const c = fc ? COLUNAS.indexOf(col) : COLUNAS.indexOf(col) + dc;
      const l = fl ? Number(lin) : Number(lin) + dl;
      if (c < 0 || c >= COLUNAS.length || l < 1 || l > 999) return "#REF";
      return `${fc}${COLUNAS[c]}${fl}${l}`;
    },
  );
}

export function abrirPlanilha({
  motor,
  opcoes,
  aoExportar,
}: {
  motor: Motor;
  opcoes: () => Opcoes;
  aoExportar: () => Promise<void>;
}): void {
  const salvo = estado.estadoPlanilha() as Partial<EstadoPlanilha>;
  const est: EstadoPlanilha = {
    celulas: { ...(salvo.celulas ?? {}) },
    exibir: salvo.exibir === "aproximado" ? "aproximado" : "exato",
    cursor: /^[A-Z]\d+$/.test(salvo.cursor ?? "") ? salvo.cursor! : "A1",
  };
  if (!Object.keys(est.celulas).length) {
    Object.assign(est.celulas, {
      A1: "Resistor (Ω)", B1: "Corrente (A)", C1: "Potência (W)",
      A2: "100", B2: "0,5", C2: "=A2*B2^2",
      A3: "220", B3: "0,25", C3: "=A3*B3^2",
      A4: "470", B4: "0,1", C4: "=A4*B4^2",
      B6: "Total", C6: "=sum(C2:C4)",
    }); // prettier-ignore
  }
  let calculadas: Record<string, CelulaCalculada> = {};
  const desfazer: Record<string, string>[] = [];
  let ancora: Pos = pos(est.cursor);
  let cursor: Pos = pos(est.cursor);
  let editando = false;
  let copiado: { texto: string; origem: Pos } | null = null;
  const salvar = () => estado.salvarEstadoPlanilha(est);

  const { dlg, header, corpo } = criarDialogo("painel-planilha", "Planilha", "painel-planilha");

  // ---- barra de fórmula e ferramentas
  const barra = document.createElement("div");
  barra.className = "pl-barra";
  const nomeCelula = document.createElement("span");
  nomeCelula.className = "pl-ref";
  const formula = document.createElement("input");
  formula.type = "text";
  formula.name = "formula";
  formula.className = "pl-formula";
  formula.spellcheck = false;
  formula.autocapitalize = "off";
  formula.placeholder = "número, texto ou =fórmula (ex.: =sum(A1:A5), =R*A2, =sin(30))";
  barra.append(nomeCelula, formula);

  const modoExibir = botao("", "Alterna entre o valor exato e o aproximado", () => {
    est.exibir = est.exibir === "exato" ? "aproximado" : "exato";
    salvar();
    rotularExibir();
    pintar();
    rolagem.focus(); // continuar digitando na grade
  });
  modoExibir.name = "exibir";
  const rotularExibir = () => (modoExibir.textContent = est.exibir === "exato" ? "Exato" : "≈ Decimal");
  rotularExibir();

  const intervaloExp = Object.assign(document.createElement("input"), {
    name: "intervalo", placeholder: "A2:A4", size: 7, spellcheck: false,
  }); // prettier-ignore
  const nomeExp = Object.assign(document.createElement("input"), {
    name: "variavel", placeholder: "L1", size: 5, spellcheck: false,
  }); // prettier-ignore
  const exportar = botao("→ Variável", "Guarda o intervalo como lista (ou matriz) na calculadora", () => void exportarIntervalo());
  const exprImp = Object.assign(document.createElement("input"), {
    name: "importar", placeholder: "L1 ou [[1,2],[3,4]]", size: 12, spellcheck: false,
  }); // prettier-ignore
  const importar = botao("← Colar aqui", "Coloca o valor (lista ou matriz) a partir da célula selecionada", () => void importarExpressao());
  const limpar = botao("Limpar", "Apaga todas as células", () => {
    if (!Object.keys(est.celulas).length) return;
    guardarDesfazer();
    est.celulas = {};
    alterou();
  });
  const ferramentas = document.createElement("div");
  ferramentas.className = "pl-ferramentas";
  const grupoExp = document.createElement("span");
  grupoExp.className = "pl-grupo";
  grupoExp.append(intervaloExp, nomeExp, exportar);
  const grupoImp = document.createElement("span");
  grupoImp.className = "pl-grupo";
  grupoImp.append(exprImp, importar);
  ferramentas.append(modoExibir, grupoExp, grupoImp, limpar);
  header.insertBefore(ferramentas, header.querySelector(".fechar"));

  const status = document.createElement("div");
  status.className = "grafico-status";
  status.setAttribute("role", "status");
  const mostrarStatus = (texto: string, erro = false) => {
    status.textContent = texto;
    status.classList.toggle("erro", erro);
  };

  // ---- grade
  const rolagem = document.createElement("div");
  rolagem.className = "pl-rolagem";
  rolagem.tabIndex = 0;
  const tabela = document.createElement("table");
  tabela.className = "pl-grade";
  const thead = document.createElement("thead");
  const trCab = document.createElement("tr");
  trCab.append(document.createElement("th"));
  for (const c of COLUNAS) {
    const th = document.createElement("th");
    th.textContent = c;
    th.scope = "col";
    trCab.append(th);
  }
  thead.append(trCab);
  const tbody = document.createElement("tbody");
  const tds = new Map<string, HTMLTableCellElement>();
  for (let l = 1; l <= LINHAS; l++) {
    const tr = document.createElement("tr");
    const th = document.createElement("th");
    th.textContent = String(l);
    th.scope = "row";
    tr.append(th);
    for (let c = 0; c < COLUNAS.length; c++) {
      const td = document.createElement("td");
      const r = `${COLUNAS[c]}${l}`;
      td.dataset.ref = r;
      tds.set(r, td);
      tr.append(td);
    }
    tbody.append(tr);
  }
  tabela.append(thead, tbody);
  rolagem.append(tabela);
  corpo.append(barra, rolagem, status);

  // ---- seleção
  function selecao(): { c1: number; c2: number; l1: number; l2: number } {
    return {
      c1: Math.min(ancora.c, cursor.c), c2: Math.max(ancora.c, cursor.c),
      l1: Math.min(ancora.l, cursor.l), l2: Math.max(ancora.l, cursor.l),
    }; // prettier-ignore
  }

  let marcadas: HTMLTableCellElement[] = [];
  function marcar(): void {
    marcadas.forEach((td) => td.classList.remove("sel", "cursor"));
    marcadas = [];
    const s = selecao();
    for (let l = s.l1; l <= s.l2; l++)
      for (let c = s.c1; c <= s.c2; c++) {
        const td = tds.get(`${COLUNAS[c]}${l}`)!;
        td.classList.add("sel");
        marcadas.push(td);
      }
    const td = tds.get(ref(cursor))!;
    td.classList.add("cursor");
    marcadas.push(td);
    const unica = s.c1 === s.c2 && s.l1 === s.l2;
    nomeCelula.textContent = unica ? ref(cursor) : `${COLUNAS[s.c1]}${s.l1}:${COLUNAS[s.c2]}${s.l2}`;
    if (!editando) formula.value = est.celulas[ref(cursor)] ?? "";
    if (!unica) intervaloExp.value = nomeCelula.textContent;
    est.cursor = ref(cursor);
    td.scrollIntoView({ block: "nearest", inline: "nearest" });
    const calc = calculadas[ref(cursor)];
    if (calc?.erro) mostrarStatus(`${ref(cursor)}: ${calc.erro}`, true);
    else if (calc?.exato && calc.aproximado && calc.exato !== calc.aproximado)
      mostrarStatus(`${ref(cursor)} = ${calc.exato} ≈ ${calc.aproximado}`);
    else mostrarStatus("");
  }

  function mover(dc: number, dl: number, estender = false): void {
    cursor = limitar({ c: cursor.c + dc, l: cursor.l + dl });
    if (!estender) ancora = { ...cursor };
    marcar();
  }

  // ---- edição
  function guardarDesfazer(): void {
    desfazer.push({ ...est.celulas });
    if (desfazer.length > 50) desfazer.shift();
  }

  function definir(r: string, texto: string): void {
    if (texto.trim()) est.celulas[r] = texto;
    else delete est.celulas[r];
  }

  function confirmar(): void {
    if (!editando) return;
    editando = false;
    const r = ref(cursor);
    if ((est.celulas[r] ?? "") === formula.value) return;
    guardarDesfazer();
    definir(r, formula.value);
    alterou();
  }

  function alterou(): void {
    salvar();
    pintarBrutas();
    agendar();
  }

  formula.addEventListener("input", () => (editando = true));
  formula.addEventListener("keydown", (e) => {
    if (e.key === "Enter" || e.key === "Tab") {
      e.preventDefault();
      editando = true;
      confirmar();
      if (e.key === "Enter") mover(0, e.shiftKey ? -1 : 1);
      else mover(e.shiftKey ? -1 : 1, 0);
      rolagem.focus();
    } else if (e.key === "Escape") {
      e.preventDefault();
      e.stopPropagation(); // não fecha o diálogo
      editando = false;
      formula.value = est.celulas[ref(cursor)] ?? "";
      rolagem.focus();
    }
  });
  formula.addEventListener("blur", () => confirmar());

  function apagarSelecao(): void {
    const s = selecao();
    guardarDesfazer();
    for (let l = s.l1; l <= s.l2; l++) for (let c = s.c1; c <= s.c2; c++) delete est.celulas[`${COLUNAS[c]}${l}`];
    alterou();
    marcar();
  }

  function textoSelecao(): string {
    const s = selecao();
    const linhas: string[] = [];
    for (let l = s.l1; l <= s.l2; l++) {
      const cols: string[] = [];
      for (let c = s.c1; c <= s.c2; c++) cols.push(est.celulas[`${COLUNAS[c]}${l}`] ?? "");
      linhas.push(cols.join("\t"));
    }
    return linhas.join("\n");
  }

  function colar(texto: string): void {
    const linhas = texto.replace(/\r/g, "").replace(/\n$/, "").split("\n").map((l) => l.split("\t"));
    const s = selecao();
    const origem = copiado && copiado.texto === texto ? copiado.origem : null;
    guardarDesfazer();
    linhas.forEach((cols, i) =>
      cols.forEach((v, j) => {
        const p = { c: s.c1 + j, l: s.l1 + i };
        if (p.c >= COLUNAS.length || p.l > LINHAS) return;
        const ajustado = origem ? ajustarReferencias(v, p.c - (origem.c + j), p.l - (origem.l + i)) : v;
        definir(ref(p), ajustado);
      }),
    );
    alterou();
    marcar();
  }

  function preencherAbaixo(): void {
    const s = selecao();
    if (s.l1 === s.l2) return;
    guardarDesfazer();
    for (let c = s.c1; c <= s.c2; c++) {
      const topo = est.celulas[`${COLUNAS[c]}${s.l1}`] ?? "";
      for (let l = s.l1 + 1; l <= s.l2; l++) definir(`${COLUNAS[c]}${l}`, ajustarReferencias(topo, 0, l - s.l1));
    }
    alterou();
    marcar();
  }

  rolagem.addEventListener("keydown", (e) => {
    if (e.target !== rolagem) return;
    const ctrl = e.ctrlKey || e.metaKey;
    const setas: Record<string, [number, number]> = {
      ArrowUp: [0, -1], ArrowDown: [0, 1], ArrowLeft: [-1, 0], ArrowRight: [1, 0],
    }; // prettier-ignore
    if (e.key in setas) {
      e.preventDefault();
      const [dc, dl] = setas[e.key];
      mover(dc, dl, e.shiftKey);
    } else if (e.key === "Enter") {
      e.preventDefault();
      mover(0, e.shiftKey ? -1 : 1);
    } else if (e.key === "Tab") {
      e.preventDefault();
      mover(e.shiftKey ? -1 : 1, 0);
    } else if (e.key === "Delete" || e.key === "Backspace") {
      e.preventDefault();
      apagarSelecao();
    } else if (e.key === "F2") {
      e.preventDefault();
      editando = true;
      formula.focus();
    } else if (ctrl && e.key.toLowerCase() === "z") {
      e.preventDefault();
      const anterior = desfazer.pop();
      if (anterior) {
        est.celulas = anterior;
        alterou();
        marcar();
      }
    } else if (ctrl && e.key.toLowerCase() === "d") {
      e.preventDefault();
      preencherAbaixo();
    } else if (!ctrl && !e.altKey && e.key.length === 1) {
      // digitar começa a editar a célula, substituindo o conteúdo
      e.preventDefault();
      editando = true;
      ancora = { ...cursor };
      marcar();
      formula.value = e.key;
      formula.focus();
    }
  });
  rolagem.addEventListener("copy", (e) => {
    const texto = textoSelecao();
    const s = selecao();
    copiado = { texto, origem: { c: s.c1, l: s.l1 } };
    e.clipboardData?.setData("text/plain", texto);
    e.preventDefault();
  });
  rolagem.addEventListener("cut", (e) => {
    e.clipboardData?.setData("text/plain", textoSelecao());
    copiado = null;
    e.preventDefault();
    apagarSelecao();
  });
  rolagem.addEventListener("paste", (e) => {
    const texto = e.clipboardData?.getData("text/plain");
    if (!texto) return;
    e.preventDefault();
    colar(texto);
  });

  let arrastando = false;
  tbody.addEventListener("pointerdown", (e) => {
    const td = (e.target as HTMLElement).closest("td");
    if (!td) return;
    confirmar();
    const p = pos(td.dataset.ref!);
    cursor = p;
    if (!e.shiftKey) ancora = { ...p };
    arrastando = true;
    marcar();
    rolagem.focus();
    e.preventDefault();
  });
  tbody.addEventListener("pointerover", (e) => {
    if (!arrastando) return;
    const td = (e.target as HTMLElement).closest("td");
    if (!td) return;
    cursor = pos(td.dataset.ref!);
    marcar();
  });
  const soltar = () => (arrastando = false);
  window.addEventListener("pointerup", soltar);
  tbody.addEventListener("dblclick", () => {
    editando = true;
    formula.focus();
  });

  // ---- cálculo e pintura
  function pintarBrutas(): void {
    // enquanto o núcleo calcula, as células novas mostram o que foi digitado
    for (const [r, td] of tds) {
      const bruto = est.celulas[r];
      if (!bruto) {
        if (td.textContent) td.textContent = "";
        td.className = td.className.replace(/\b(num|txt|erro|formula)\b/g, "").trim();
      }
    }
  }

  function pintar(): void {
    for (const [r, td] of tds) {
      const calc = calculadas[r];
      const bruto = est.celulas[r];
      td.classList.remove("num", "txt", "erro", "formula");
      td.removeAttribute("title");
      if (!bruto) {
        td.textContent = "";
        continue;
      }
      if (!calc) {
        td.textContent = bruto;
        continue;
      }
      if (calc.erro) {
        td.textContent = "#ERRO";
        td.title = calc.erro;
        td.classList.add("erro");
      } else if (calc.tipo === "texto") {
        td.textContent = calc.texto ?? "";
        td.classList.add("txt");
      } else {
        const v = (est.exibir === "exato" ? calc.exato : calc.aproximado) ?? "";
        td.textContent = v;
        td.title = calc.exato !== calc.aproximado ? `${calc.exato} ≈ ${calc.aproximado}` : v;
        td.classList.add("num");
        if (calc.tipo === "formula") td.classList.add("formula");
      }
    }
    marcar();
  }

  let timer: ReturnType<typeof setTimeout> | undefined;
  let geracao = 0;
  function agendar(ms = 120): void {
    clearTimeout(timer);
    timer = setTimeout(() => void recalcular(), ms);
  }

  async function recalcular(extra: object = {}): Promise<string | undefined> {
    const g = ++geracao;
    const r = await motor.planilha({ celulas: est.celulas, ...extra }, opcoes());
    if (g !== geracao) return;
    if (!r.ok) {
      mostrarStatus(r.erro, true);
      return;
    }
    calculadas = r.celulas;
    pintar();
    return r.exportado;
  }

  async function exportarIntervalo(): Promise<void> {
    confirmar();
    try {
      const exportado = await recalcular({
        exportar: { intervalo: intervaloExp.value || nomeCelula.textContent, nome: nomeExp.value.trim() },
      });
      if (exportado) {
        await aoExportar();
        mostrarStatus(`Na calculadora: ${exportado}`);
      }
    } catch (e) {
      mostrarStatus((e as Error).message, true);
    }
  }

  async function importarExpressao(): Promise<void> {
    if (!exprImp.value.trim()) return mostrarStatus("Escreva uma lista, matriz ou variável (ex.: L1)", true);
    const r = await motor.planilhaImportar(exprImp.value, opcoes());
    if (!r.ok) return mostrarStatus(r.erro, true);
    guardarDesfazer();
    r.grade.forEach((linha, i) =>
      linha.forEach((v, j) => {
        const p = { c: cursor.c + j, l: cursor.l + i };
        if (p.c < COLUNAS.length && p.l <= LINHAS) definir(ref(p), v);
      }),
    );
    alterou();
    mostrarStatus(`${r.grade.length}×${r.grade[0]?.length ?? 0} valores colocados a partir de ${ref(cursor)}`);
  }

  dlg.addEventListener("close", () => {
    clearTimeout(timer);
    window.removeEventListener("pointerup", soltar);
    salvar();
  });
  dlg.showModal();
  pintar();
  rolagem.focus();
  void recalcular().catch((e: Error) => mostrarStatus(e.message, true));
}
