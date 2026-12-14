import "katex/dist/katex.min.css";
import "./estilo.css";

import { registerSW } from "virtual:pwa-register";
import { configurarVoltar, ehNativo } from "./nativo";

import { criarEditorTextbook, type Editor, EditorTexto } from "./editor";
import * as estado from "./estado";
import { config } from "./estado";
import { blocoResultado, itemCalculando, itemHistorico } from "./exibicao";
import { abrirGrafico } from "./grafico";
import { Motor } from "./motor";
import { abrirEstatistica } from "./estatistica";
import { abrirFinancas } from "./financas";
import { abrirGeometria } from "./geometria";
import { abrirPlanilha } from "./planilha";
import { abrirProgramas } from "./programas";
import { abrirRedes } from "./redes";
import { abrirCatalogo, abrirConfiguracoes, abrirVariaveis } from "./paineis";
import { PilhaRPN } from "./rpn";
import { abrirSolve } from "./solve";
import { montarTeclado, type Tecla } from "./teclado";
import type { Formula, ItemCatalogo, ModoEntrada, Resultado, Vista } from "./tipos";

const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const telaHistorico = $<HTMLElement>("historico");
const telaPilha = $<HTMLElement>("pilha");
const formulario = $<HTMLFormElement>("formulario");
const hostEditor = $<HTMLDivElement>("editor-host");
const botaoCalcular = $<HTMLButtonElement>("calcular");
const teclado = $<HTMLDivElement>("teclado");
const aviso = $<HTMLDivElement>("aviso");
const estadoMotor = $<HTMLSpanElement>("estado");

// no APK e no app desktop os arquivos já são locais: o service worker não é necessário
if (!ehNativo()) registerSW({ immediate: true });
void configurarVoltar();

const base = new URL("./", document.baseURI).href;
const motor = new Motor(base, () => estado.sessao());

const editorTexto = new EditorTexto($<HTMLInputElement>("expressao"));
let editorTextbook: Editor | null = null;
let editor: Editor = editorTexto;
let pronto = false;

const historicos: Record<Vista, Resultado[]> = {
  home: estado.historico("home"),
  cas: estado.historico("cas"),
};
const pilhas: Record<Vista, PilhaRPN> = {
  home: novaPilha("home"),
  cas: novaPilha("cas"),
};
const entradasAnteriores: string[] = [];
let posicaoAnterior = 0;
let catalogo: ItemCatalogo[] | null = null;
let formulas: Formula[] | null = null;

function novaPilha(vista: Vista): PilhaRPN {
  const pilha = new PilhaRPN(
    estado.pilhaRpn(vista),
    (expr) => motor.avaliar(expr, { ...estado.opcoes(), modo: vista }),
    () => {
      estado.salvarPilhaRpn(vista, pilha.itens);
      if (vista === config.vista) desenharPilha();
    },
  );
  return pilha;
}

// ------------------------------------------------------------------ motor

motor
  .iniciado()
  .then((versao) => {
    pronto = true;
    estadoMotor.className = "estado pronto";
    estadoMotor.textContent = "Pronto";
    estadoMotor.title = versao;
    editor.habilitar(true);
    botaoCalcular.disabled = false;
    editor.focar();
  })
  .catch((erro: Error) => {
    estadoMotor.className = "estado erro";
    estadoMotor.textContent = "Falha ao carregar";
    estadoMotor.title = erro.message;
  });

async function persistirSessao(): Promise<void> {
  estado.salvarSessao(await motor.exportarSessao());
}

function falha(entrada: string, erro: string): Resultado {
  return {
    ok: false, entrada, exato: "", aproximado: "", latex: "", latex_aproximado: "",
    erro, avisos: [], definiu: "",
  }; // prettier-ignore
}

function mostrarAviso(msg: string): void {
  aviso.textContent = msg;
  aviso.hidden = false;
  clearTimeout(Number(aviso.dataset.timer));
  aviso.dataset.timer = String(setTimeout(() => (aviso.hidden = true), 4000));
}

// ------------------------------------------------------------------ desenho

function aoReusar(texto: string, latex?: string): void {
  editor.inserir({ texto, latex });
}

function desenharHistorico(): void {
  const itens = historicos[config.vista];
  telaHistorico.replaceChildren();
  if (!itens.length) {
    const dica = document.createElement("div");
    dica.className = "dica";
    dica.innerHTML =
      config.vista === "cas"
        ? `<p><strong>CAS</strong>: cálculo simbólico, resultado exato.</p>
           <p>Exemplos: <code>diff(x^3, x)</code>, <code>integrate(x*sin(x), x, 0, pi)</code>,
           <code>solve(x^2 - 5x + 6 = 0, x)</code>, <code>f(x) := x^2 + 1</code>.</p>`
        : `<p><strong>Home</strong>: cálculo numérico.</p>
           <p>Exemplos: <code>R := 50</code>, <code>w2dbm({0.001, 1, 10})</code>,
           <code>10∠45° + 5</code>, <code>wavelength(2.4e9, 4.4)</code>.</p>`;
    dica.insertAdjacentHTML(
      "beforeend",
      `<p>Clique numa expressão ou resultado para reutilizá-lo. <kbd>↑</kbd>/<kbd>↓</kbd>
       navegam pelo que você digitou. O botão <strong>Cat</strong> lista todos os comandos.</p>`,
    );
    telaHistorico.append(dica);
    return;
  }
  for (const r of itens) telaHistorico.append(itemHistorico(r, config.vista, aoReusar));
  telaHistorico.lastElementChild?.scrollIntoView({ block: "end" });
}

function desenharPilha(): void {
  const itens = pilhas[config.vista].itens;
  telaPilha.replaceChildren();
  const niveis = Math.max(4, itens.length);
  for (let nivel = niveis; nivel >= 1; nivel--) {
    const linha = document.createElement("div");
    linha.className = "nivel";
    const rotulo = document.createElement("span");
    rotulo.className = "nivel-rotulo";
    rotulo.textContent = `${nivel}:`;
    linha.append(rotulo);
    const r = itens[itens.length - nivel];
    if (r) {
      linha.dataset.exato = r.exato;
      linha.append(blocoResultado(r, config.vista));
    }
    telaPilha.append(linha);
  }
  telaPilha.scrollTop = telaPilha.scrollHeight;
}

function atualizarCabecalho(): void {
  for (const v of ["home", "cas"] as Vista[]) {
    $(`vista-${v}`).setAttribute("aria-selected", String(v === config.vista));
  }
  document.querySelectorAll<HTMLButtonElement>("[data-entrada]").forEach((b) => {
    b.setAttribute("aria-pressed", String(b.dataset.entrada === config.entrada));
  });
  $("modo-angulo").textContent = config.angulo === "rad" ? "RAD" : "DEG";
  const nomes = { padrao: "Padrão", fixo: "Fixo", cientifico: "Cient.", engenharia: "Eng." };
  const casas = config.formato === "padrao" ? "" : ` ${config.casas}`;
  $("info-formato").textContent =
    nomes[config.formato] + casas + (config.complexo === "polar" ? " · r∠θ" : "");
  teclado.hidden = !config.teclado;
  $("alternar-teclado").setAttribute("aria-pressed", String(config.teclado));
}

function desenharTudo(): void {
  atualizarCabecalho();
  const rpn = config.entrada === "rpn";
  telaHistorico.hidden = rpn;
  telaPilha.hidden = !rpn;
  if (rpn) desenharPilha();
  else desenharHistorico();
  montarTeclado(teclado, rpn, teclar, Number(teclado.dataset.pagina ?? 0));
}

// ------------------------------------------------------------------ modos

async function definirEntrada(modo: ModoEntrada): Promise<void> {
  config.entrada = modo;
  estado.salvarConfig();
  if (modo === "txt") {
    if (!editorTextbook) {
      try {
        editorTextbook = await criarEditorTextbook(base, () => void enviar());
      } catch (erro) {
        mostrarAviso(`Modo Textbook indisponível: ${(erro as Error).message}`);
        return definirEntrada("alg");
      }
    }
    editor = editorTextbook;
  } else {
    editor = editorTexto;
  }
  hostEditor.replaceChildren(editor.elemento);
  editor.habilitar(pronto);
  editorTexto.elemento.placeholder = modo === "rpn" ? "Número ou expressão, ENTER empilha" : "Expressão…";
  desenharTudo();
  editor.focar();
}

function definirVista(vista: Vista): void {
  config.vista = vista;
  estado.salvarConfig();
  desenharTudo();
  editor.focar();
}

// ------------------------------------------------------------------ cálculo

async function enviar(): Promise<void> {
  if (!pronto) return;
  if (config.entrada === "rpn") return rpnEnter();
  const valor = editor.valor();
  if (!valor) return;
  editor.limpar();
  if (config.entrada === "alg") {
    entradasAnteriores.push(valor);
    posicaoAnterior = entradasAnteriores.length;
  }
  await calcularEMostrar(valor, config.entrada === "txt");
  editor.focar();
}

async function calcularEMostrar(valor: string, latex = false): Promise<void> {
  telaHistorico.querySelector(".dica")?.remove();
  const provisorio = itemCalculando(valor);
  telaHistorico.append(provisorio);
  provisorio.scrollIntoView({ block: "end" });

  const vista = config.vista;
  let r: Resultado;
  try {
    r = latex ? await motor.avaliarLatex(valor, estado.opcoes()) : await motor.avaliar(valor, estado.opcoes());
  } catch (erro) {
    r = falha(valor, (erro as Error).message);
  }
  historicos[vista].push(r);
  estado.salvarHistorico(vista, historicos[vista]);
  const item = itemHistorico(r, vista, aoReusar);
  provisorio.replaceWith(item);
  item.scrollIntoView({ block: "end" });
  if (r.ok) await persistirSessao();
}

// ------------------------------------------------------------------ RPN

const pilha = () => pilhas[config.vista];
const RE_NUMERO = /^[-+]?(\d+\.?\d*|\.\d+)(e[-+]?\d+)?$/i;

// As operações da pilha esperam o motor; quem digita rápido pode disparar a próxima
// antes da anterior terminar. Por isso elas rodam em fila, na ordem das teclas.
let filaRpn: Promise<void> = Promise.resolve();

function rpnEnfileirar(tarefa: () => Promise<void>): Promise<void> {
  filaRpn = filaRpn.then(tarefa, tarefa);
  return filaRpn;
}

async function rpnExecutar(acao: () => Promise<Resultado | void> | void): Promise<void> {
  try {
    const r = await acao();
    if (r && !r.ok) mostrarAviso(r.erro);
  } catch (erro) {
    mostrarAviso((erro as Error).message);
  }
}

/** Não chamar de dentro de uma tarefa da fila (esperaria por si mesma): lá, use rpnExecutar. */
function rpnOperar(acao: () => Promise<Resultado | void> | void): Promise<void> {
  return rpnEnfileirar(() => rpnExecutar(acao));
}

/** Tira o texto do editor já (para o que for digitado em seguida não se perder) e o
 *  empilha na vez dele; devolve false (e o texto ao editor, se ainda vazio) em caso de erro. */
function rpnEmpilharEditor(): () => Promise<boolean> {
  if (editor.vazio()) return async () => true;
  const valor = editor.valor();
  editor.limpar();
  return async () => {
    const r = await pilha().empilhar(valor);
    if (r.ok) return true;
    mostrarAviso(r.erro);
    if (editor.vazio()) editor.inserir({ texto: valor });
    return false;
  };
}

function rpnEnter(): Promise<void> {
  if (editor.vazio()) return rpnOperar(() => pilha().duplicar());
  const empilhar = rpnEmpilharEditor();
  return rpnEnfileirar(async () => void (await empilhar()));
}

function rpnBinaria(op: string): Promise<void> {
  const empilhar = rpnEmpilharEditor();
  return rpnEnfileirar(async () => {
    if (await empilhar()) await rpnExecutar(() => pilha().binaria(op));
  });
}

function rpnUnaria(modelo: string): Promise<void> {
  const empilhar = rpnEmpilharEditor();
  return rpnEnfileirar(async () => {
    if (await empilhar()) await rpnExecutar(() => pilha().unaria(modelo));
  });
}

// ------------------------------------------------------------------ teclado

function teclar(t: Tecla): void {
  if (!pronto) return;
  if (config.entrada === "rpn") {
    switch (t.acao) {
      case "enter":
        return void rpnEnter();
      case "swap":
        return void rpnOperar(() => pilha().trocar());
      case "drop":
        return void rpnOperar(() => pilha().descartar());
      case "limpar-pilha":
        return void rpnOperar(() => pilha().limpar());
      case "apagar":
        if (editor.vazio()) return void rpnOperar(() => pilha().descartar());
        return editor.apagar();
    }
    if (t.b) return void rpnBinaria(t.b);
    if (t.u) return void rpnUnaria(t.u);
  }
  switch (t.acao) {
    case "enter":
      return void enviar();
    case "apagar":
      return editor.apagar();
    case "esq":
      return editor.mover(-1);
    case "dir":
      return editor.mover(1);
    case "limpar":
      return editor.limpar();
  }
  if (t.t !== undefined) editor.inserir({ texto: t.t, latex: t.l });
}

// ------------------------------------------------------------------ eventos

formulario.addEventListener("submit", (ev) => {
  ev.preventDefault();
  void enviar();
});

editorTexto.elemento.addEventListener("keydown", (ev) => {
  if (config.entrada === "rpn") {
    const valor = editorTexto.valor();
    if ("+-*/^".includes(ev.key) && ev.key.length === 1 && (valor === "" || RE_NUMERO.test(valor))) {
      ev.preventDefault();
      void rpnBinaria(ev.key);
    } else if (ev.key === "Backspace" && valor === "") {
      ev.preventDefault();
      void rpnOperar(() => pilha().descartar());
    }
    return;
  }
  if (ev.key !== "ArrowUp" && ev.key !== "ArrowDown") return;
  ev.preventDefault();
  const passo = ev.key === "ArrowUp" ? -1 : 1;
  posicaoAnterior = Math.max(0, Math.min(entradasAnteriores.length, posicaoAnterior + passo));
  editorTexto.definir(entradasAnteriores[posicaoAnterior] ?? "");
});

$("vista-home").addEventListener("click", () => definirVista("home"));
$("vista-cas").addEventListener("click", () => definirVista("cas"));
document.querySelectorAll<HTMLButtonElement>("[data-entrada]").forEach((b) => {
  b.addEventListener("click", () => void definirEntrada(b.dataset.entrada as ModoEntrada));
});

$("modo-angulo").addEventListener("click", () => {
  config.angulo = config.angulo === "rad" ? "deg" : "rad";
  estado.salvarConfig();
  atualizarCabecalho();
});

$("alternar-teclado").addEventListener("click", () => {
  config.teclado = !config.teclado;
  estado.salvarConfig();
  atualizarCabecalho();
});

const abrirConfig = () =>
  abrirConfiguracoes(
    config,
    () => {
      estado.salvarConfig();
      atualizarCabecalho();
    },
    {
      limparHistorico: () => {
        historicos[config.vista] = [];
        estado.salvarHistorico(config.vista, []);
        desenharHistorico();
      },
      limparVariaveis: async () => {
        await motor.limparSessao();
        await persistirSessao();
      },
    },
  );
$("abrir-config").addEventListener("click", abrirConfig);
$("info-formato").addEventListener("click", abrirConfig);

$("abrir-catalogo").addEventListener("click", async () => {
  if (!pronto) return;
  catalogo ??= await motor.catalogo();
  abrirCatalogo(
    catalogo,
    (texto) => editor.inserir({ texto }),
    (exemplo) => {
      if (config.entrada === "rpn") void rpnOperar(() => pilha().empilhar(exemplo));
      else void calcularEMostrar(exemplo);
    },
  );
});

$("abrir-solve").addEventListener("click", async () => {
  if (!pronto) return;
  formulas ??= await motor.formulas();
  abrirSolve(formulas, {
    resolver: (id, valores, alvo) => motor.resolverFormula(id, valores, alvo, estado.opcoes()),
    registrar: (formula, alvo, latexAlvo, valor, latex) => {
      const r: Resultado = {
        ok: true, entrada: `Solve ${formula.nome}: ${alvo}`, exato: valor, aproximado: valor,
        latex: `${latexAlvo} = ${latex}`, latex_aproximado: `${latexAlvo} = ${latex}`,
        erro: "", avisos: [], definiu: "",
      }; // prettier-ignore
      historicos[config.vista].push(r);
      estado.salvarHistorico(config.vista, historicos[config.vista]);
      if (config.entrada !== "rpn") desenharHistorico();
    },
    usar: (valor) => editor.inserir({ texto: valor }),
    guardar: async (nome, valor) => {
      const r = await motor.avaliar(`${nome} := ${valor}`, estado.opcoes());
      if (!r.ok) return r.erro;
      await persistirSessao();
      return null;
    },
  });
});

$("abrir-grafico").addEventListener("click", () => {
  if (!pronto) return;
  abrirGrafico({ motor });
});

$("abrir-redes").addEventListener("click", () => {
  if (!pronto) return;
  abrirRedes({ motor });
});

$("abrir-estatistica").addEventListener("click", () => {
  if (!pronto) return;
  abrirEstatistica({ motor });
});

$("abrir-financas").addEventListener("click", () => {
  if (!pronto) return;
  abrirFinancas({ motor });
});

$("abrir-planilha").addEventListener("click", () => {
  if (!pronto) return;
  abrirPlanilha({ motor, opcoes: () => estado.opcoes(), aoExportar: persistirSessao });
});

$("abrir-geometria").addEventListener("click", () => {
  if (!pronto) return;
  abrirGeometria({ motor, opcoes: () => estado.opcoes(), aoGuardar: persistirSessao });
});

$("abrir-programas").addEventListener("click", () => {
  if (!pronto) return;
  abrirProgramas({
    motor,
    opcoes: () => estado.opcoes(),
    inserir: (texto) => editor.inserir({ texto }),
    aoExecutar: persistirSessao,
  });
});

$("abrir-variaveis").addEventListener("click", async () => {
  if (!pronto) return;
  abrirVariaveis(
    await motor.variaveis(),
    (nome) => editor.inserir({ texto: nome }),
    async (nome) => {
      await motor.apagarVariavel(nome);
      await persistirSessao();
      return motor.variaveis();
    },
  );
});

void definirEntrada(config.entrada);
