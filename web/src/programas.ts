// Editor de programas Python. "Executar" roda o programa no núcleo (Pyodide) e registra as
// funções públicas dele na calculadora; o programa fica salvo com a sessão. Tab indenta,
// Shift+Tab desindenta, Enter mantém a indentação (e indenta depois de ":"),
// Ctrl+Enter executa.

import * as estado from "./estado";
import type { Motor } from "./motor";
import { botao, criarDialogo } from "./painel";
import type { FuncaoPrograma, Opcoes } from "./tipos";

interface Rascunho {
  nome: string;
  codigo: string;
}

const NOVO = `"""Meu programa."""


def quadrado(x):
    """O quadrado de x."""
    return x**2


print(quadrado(12))
`;

export function abrirProgramas({
  motor,
  opcoes,
  inserir,
  aoExecutar,
}: {
  motor: Motor;
  opcoes: () => Opcoes;
  inserir: (texto: string) => void;
  aoExecutar: () => Promise<void>;
}): void {
  const rasc = estado.estadoProgramas() as Partial<Rascunho>;
  let programas: { nome: string; codigo: string; funcoes: FuncaoPrograma[] }[] = [];
  let exemplos: Record<string, string> = {};
  const salvarRascunho = () => estado.salvarEstadoProgramas({ nome: nome.value, codigo: editor.value });

  const { dlg, corpo } = criarDialogo("painel-programas", "Programas (Python)", "painel-programas");

  // ---- lateral: lista de programas e exemplos
  const lateral = document.createElement("aside");
  lateral.className = "prog-lateral";
  const tituloLista = document.createElement("h3");
  tituloLista.textContent = "Programas salvos";
  const lista = document.createElement("ul");
  lista.className = "prog-lista";
  const novo = botao("+ Novo", "Começa um programa novo", () => {
    nome.value = proximoNome();
    editor.value = NOVO;
    atualizarNumeros();
    salvarRascunho();
    marcarAtual();
    editor.focus();
  });
  const exemplosSel = document.createElement("select");
  exemplosSel.name = "exemplo";
  exemplosSel.addEventListener("change", () => {
    const k = exemplosSel.value;
    if (!k) return;
    nome.value = k;
    editor.value = exemplos[k];
    exemplosSel.value = "";
    atualizarNumeros();
    salvarRascunho();
    marcarAtual();
  });
  const ajuda = document.createElement("details");
  ajuda.className = "prog-ajuda";
  ajuda.innerHTML = `<summary>Como funciona</summary>
    <p>As funções do programa (nome sem <code>_</code> no começo) viram funções da calculadora depois de <b>Executar</b>.</p>
    <p>Já estão disponíveis: SymPy (<code>sp</code> e os nomes do SymPy), <code>math</code>, <code>np</code> (NumPy), todas as funções do catálogo e as constantes.</p>
    <p><code>calc("2*pi*R")</code> avalia na calculadora; <code>valor("R")</code> lê uma variável. <code>print</code> aparece na saída.</p>
    <p>Um laço sem fim é interrompido após 30 s.</p>`;
  lateral.append(tituloLista, lista, novo, exemplosSel, ajuda);

  // ---- editor
  const principal = document.createElement("section");
  principal.className = "prog-principal";
  const topo = document.createElement("div");
  topo.className = "prog-topo";
  const nome = document.createElement("input");
  nome.type = "text";
  nome.name = "nome";
  nome.className = "prog-nome";
  nome.spellcheck = false;
  nome.autocapitalize = "off";
  nome.placeholder = "nome do programa";
  nome.value = rasc.nome || "meuprograma";
  nome.addEventListener("input", () => (salvarRascunho(), marcarAtual()));
  const executar = botao("▶ Executar", "Executa e registra as funções (Ctrl+Enter)", () => void rodar(), "primario");
  executar.name = "executar";
  const apagar = botao("Apagar", "Apaga o programa salvo", () => void apagarAtual());
  topo.append(nome, executar, apagar);

  const caixa = document.createElement("div");
  caixa.className = "prog-editor";
  const numeros = document.createElement("pre");
  numeros.className = "prog-numeros";
  numeros.setAttribute("aria-hidden", "true");
  const editor = document.createElement("textarea");
  editor.name = "codigo";
  editor.className = "prog-codigo";
  editor.spellcheck = false;
  editor.autocapitalize = "off";
  editor.setAttribute("autocorrect", "off");
  editor.wrap = "off";
  editor.value = rasc.codigo ?? NOVO;
  caixa.append(numeros, editor);

  const saida = document.createElement("div");
  saida.className = "prog-saida";
  saida.setAttribute("aria-live", "polite");
  principal.append(topo, caixa, saida);
  corpo.append(lateral, principal);

  function atualizarNumeros(): void {
    const n = editor.value.split("\n").length;
    numeros.textContent = Array.from({ length: n }, (_, k) => k + 1).join("\n");
    numeros.scrollTop = editor.scrollTop;
  }
  editor.addEventListener("input", () => (atualizarNumeros(), salvarRascunho()));
  editor.addEventListener("scroll", () => (numeros.scrollTop = editor.scrollTop));

  function substituir(ini: number, fim: number, texto: string, cursorIni: number, cursorFim = cursorIni): void {
    editor.setRangeText(texto, ini, fim, "end");
    editor.setSelectionRange(cursorIni, cursorFim);
    atualizarNumeros();
    salvarRascunho();
  }

  editor.addEventListener("keydown", (e) => {
    const v = editor.value;
    const ini = editor.selectionStart, fim = editor.selectionEnd; // prettier-ignore
    if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
      e.preventDefault();
      void rodar();
    } else if (e.key === "Tab") {
      e.preventDefault();
      const iniLinha = v.lastIndexOf("\n", ini - 1) + 1;
      if (ini === fim && !e.shiftKey) return substituir(ini, fim, "    ", ini + 4);
      // indenta/desindenta todas as linhas da seleção
      const fimLinha = v.indexOf("\n", fim - (fim > ini && v[fim - 1] === "\n" ? 1 : 0));
      const ate = fimLinha === -1 ? v.length : fimLinha;
      const bloco = v.slice(iniLinha, ate).split("\n");
      const novo = bloco.map((l) => (e.shiftKey ? l.replace(/^ {1,4}/, "") : `    ${l}`)).join("\n");
      substituir(iniLinha, ate, novo, iniLinha, iniLinha + novo.length);
    } else if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      const iniLinha = v.lastIndexOf("\n", ini - 1) + 1;
      const linha = v.slice(iniLinha, ini);
      let recuo = /^\s*/.exec(linha)![0];
      if (/:\s*(#.*)?$/.test(linha)) recuo += "    ";
      else if (/^\s*(return|pass|break|continue|raise)\b/.test(linha)) recuo = recuo.slice(4);
      substituir(ini, fim, `\n${recuo}`, ini + 1 + recuo.length);
    } else if (e.key === "Escape") {
      e.stopPropagation(); // Esc no editor não fecha o painel por engano
      e.preventDefault();
    }
  });

  function proximoNome(): string {
    const usados = new Set(programas.map((p) => p.nome));
    for (let k = 1; ; k++) if (!usados.has(`programa${k}`)) return `programa${k}`;
  }

  function marcarAtual(): void {
    for (const li of lista.querySelectorAll<HTMLLIElement>("li[data-nome]"))
      li.classList.toggle("atual", li.dataset.nome === nome.value.trim());
  }

  function desenharLista(): void {
    lista.replaceChildren();
    if (!programas.length) {
      const li = document.createElement("li");
      li.className = "prog-vazio";
      li.textContent = "Nenhum ainda: escreva e clique em Executar.";
      lista.append(li);
    }
    for (const p of programas) {
      const li = document.createElement("li");
      li.dataset.nome = p.nome;
      const abrir = botao(p.nome, "Abrir no editor", () => {
        nome.value = p.nome;
        editor.value = p.codigo;
        atualizarNumeros();
        salvarRascunho();
        marcarAtual();
        mostrarFuncoes(p.funcoes, []);
      });
      abrir.className = "prog-abrir";
      const fns = document.createElement("small");
      fns.textContent = p.funcoes.map((f) => f.nome).join(", ") || "sem funções";
      li.append(abrir, fns);
      lista.append(li);
    }
    exemplosSel.replaceChildren(
      Object.assign(document.createElement("option"), { value: "", textContent: "Abrir exemplo…" }),
      ...Object.keys(exemplos).map((k) => Object.assign(document.createElement("option"), { value: k, textContent: k })),
    );
    marcarAtual();
  }

  function mostrarFuncoes(funcoes: FuncaoPrograma[], avisos: string[], texto = "", erro = ""): void {
    saida.replaceChildren();
    if (erro) {
      const p = document.createElement("pre");
      p.className = "prog-erro";
      p.textContent = erro;
      saida.append(p);
      const n = /^linha (\d+)/.exec(erro);
      if (n) selecionarLinha(Number(n[1]));
    }
    if (texto) {
      const h = document.createElement("h4");
      h.textContent = "Saída";
      const pre = document.createElement("pre");
      pre.className = "prog-print";
      pre.textContent = texto;
      saida.append(h, pre);
    }
    for (const a of avisos) {
      const p = document.createElement("p");
      p.className = "prog-aviso";
      p.textContent = `⚠ ${a}`;
      saida.append(p);
    }
    if (funcoes.length) {
      const h = document.createElement("h4");
      h.textContent = "Funções na calculadora (clique para usar)";
      const ul = document.createElement("ul");
      ul.className = "prog-funcoes";
      for (const f of funcoes) {
        const li = document.createElement("li");
        const b = botao(f.assinatura, "Inserir na linha de entrada da calculadora", () => {
          inserir(`${f.nome}(`);
          dlg.close();
        });
        li.append(b);
        if (f.doc) {
          const d = document.createElement("span");
          d.textContent = f.doc.split("\n")[0];
          li.append(d);
        }
        ul.append(li);
      }
      saida.append(h, ul);
    }
  }

  function selecionarLinha(n: number): void {
    const linhas = editor.value.split("\n");
    if (n < 1 || n > linhas.length) return;
    const ini = linhas.slice(0, n - 1).reduce((s, l) => s + l.length + 1, 0);
    editor.focus();
    editor.setSelectionRange(ini, ini + linhas[n - 1].length);
    editor.scrollTop = Math.max(0, (n - 4) * parseFloat(getComputedStyle(editor).lineHeight || "18"));
  }

  async function carregar(): Promise<void> {
    const r = await motor.programas();
    if (!r.ok) return;
    programas = r.programas;
    exemplos = r.exemplos;
    desenharLista();
  }

  async function rodar(): Promise<void> {
    const n = nome.value.trim();
    executar.disabled = true;
    const aviso = setTimeout(() => {
      saida.replaceChildren(Object.assign(document.createElement("p"), { className: "prog-aviso", textContent: "Executando…" }));
    }, 300);
    try {
      const r = await motor.executarPrograma(n, editor.value, opcoes());
      clearTimeout(aviso);
      if (r.ok) mostrarFuncoes(r.funcoes, r.avisos, r.saida, "");
      else mostrarFuncoes(r.funcoes ?? [], [], r.saida ?? "", r.erro);
      await aoExecutar();
      await carregar();
    } catch (e) {
      clearTimeout(aviso);
      mostrarFuncoes([], [], "", (e as Error).message);
    } finally {
      executar.disabled = false;
    }
  }

  async function apagarAtual(): Promise<void> {
    const n = nome.value.trim();
    if (!programas.some((p) => p.nome === n)) return mostrarFuncoes([], [], "", `não há programa salvo com o nome ${n}`);
    await motor.apagarPrograma(n);
    await aoExecutar();
    await carregar();
    mostrarFuncoes([], [`programa ${n} apagado (o texto continua no editor)`]);
  }

  dlg.addEventListener("close", salvarRascunho);
  dlg.showModal();
  atualizarNumeros();
  editor.focus();
  void carregar();
}
