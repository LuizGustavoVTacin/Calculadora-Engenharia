// Teclado virtual, em páginas. Cada tecla diz o que inserir no modo algébrico
// (`t`, com "|" para o cursor), no Textbook (`l`, LaTeX com #? como campo) e o
// que fazer no RPN (`b`: operação binária, `u`: função de x com "#").

export interface Tecla {
  r: string; // rótulo
  t?: string;
  l?: string;
  b?: string;
  u?: string;
  acao?: "apagar" | "enter" | "esq" | "dir" | "swap" | "drop" | "limpar-pilha" | "limpar";
  dica?: string;
  classe?: string;
}

const fn = (nome: string, latex = `\\${nome}\\left(#?\\right)`): Tecla => ({
  r: nome,
  t: `${nome}(|)`,
  l: latex,
  u: `${nome}(#)`,
});

const rf = (nome: string, dica: string): Tecla => ({
  r: nome,
  t: `${nome}(|)`,
  l: `\\operatorname{${nome}}\\left(#?\\right)`,
  u: `${nome}(#)`,
  dica,
});

export const PAGINAS: { nome: string; teclas: Tecla[] }[] = [
  {
    nome: "123",
    teclas: [
      { r: "7", t: "7" }, { r: "8", t: "8" }, { r: "9", t: "9" },
      { r: "÷", t: "/", l: "\\frac{#@}{#?}", b: "/", classe: "op" },
      { r: "⌫", acao: "apagar", dica: "Apagar (na pilha RPN vazia: DROP)", classe: "acao" },
      { r: "4", t: "4" }, { r: "5", t: "5" }, { r: "6", t: "6" },
      { r: "×", t: "*", l: "\\cdot", b: "*", classe: "op" },
      { r: "(", t: "(", l: "\\left(#?\\right)" },
      { r: "1", t: "1" }, { r: "2", t: "2" }, { r: "3", t: "3" },
      { r: "−", t: "-", b: "-", classe: "op" },
      { r: ")", t: ")" },
      { r: "0", t: "0" }, { r: ".", t: "." },
      { r: "ᴇ", t: "e", l: "\\times10^{#?}", dica: "Notação científica: 2ᴇ3 = 2000" },
      { r: "+", t: "+", b: "+", classe: "op" },
      { r: "↵", acao: "enter", dica: "Calcular (RPN: ENTER)", classe: "enter" },
    ],
  },
  {
    nome: "f(x)",
    teclas: [
      fn("sin"), fn("cos"), fn("tan"), fn("ln"), fn("log"),
      fn("asin", "\\sin^{-1}\\left(#?\\right)"), fn("acos", "\\cos^{-1}\\left(#?\\right)"),
      fn("atan", "\\tan^{-1}\\left(#?\\right)"),
      { r: "eˣ", t: "exp(|)", l: "e^{#?}", u: "exp(#)" },
      { r: "10ˣ", t: "10^(|)", l: "10^{#?}", u: "10^#" },
      { r: "√", t: "sqrt(|)", l: "\\sqrt{#?}", u: "sqrt(#)" },
      { r: "x²", t: "^2", l: "^{2}", u: "#^2" },
      { r: "xʸ", t: "^", l: "^{#?}", b: "^" },
      { r: "1/x", t: "1/(|)", l: "\\frac{1}{#?}", u: "1/#" },
      { r: "|x|", t: "abs(|)", l: "\\left|#?\\right|", u: "abs(#)" },
      { r: "π", t: "pi", l: "\\pi" }, { r: "e", t: "e", l: "e" }, { r: "i", t: "i", l: "i" },
      { r: "∠", t: "∠", l: "\\angle", dica: "Forma polar: 10∠45°" },
      { r: "°", t: "°", l: "\\degree", dica: "Graus em qualquer modo: sin(30°)" },
    ],
  },
  {
    nome: "CAS",
    teclas: [
      { r: "x", t: "x" }, { r: "y", t: "y" }, { r: "=", t: "=", dica: "Equação" },
      { r: ":=", t: " := ", l: "\\coloneq", dica: "Definir variável ou função" },
      { r: ",", t: ", " },
      { r: "d/dx", t: "diff(|, x)", l: "\\frac{d}{dx}#?", u: "diff(#, x)", dica: "Derivada" },
      { r: "∫", t: "integrate(|, x)", l: "\\int_{#?}^{#?}#?\\,dx", u: "integrate(#, x)", dica: "Integral" },
      { r: "Σ", t: "sum(|, k, 1, n)", l: "\\sum_{k=#?}^{#?}#?", dica: "Somatório" },
      { r: "lim", t: "limit(|, x, 0)", l: "\\lim_{x\\to#?}#?", dica: "Limite" },
      { r: "solve", t: "solve(|, x)", u: "solve(#, x)", dica: "Resolver equação" },
      { r: "{ }", t: "{|}", l: "\\left\\{#?\\right\\}", dica: "Lista" },
      { r: "[ ]", t: "[|]", l: "\\begin{bmatrix}#?\\end{bmatrix}", dica: "Matriz/vetor" },
      { r: "Ans", t: "Ans", l: "\\operatorname{Ans}", dica: "Último resultado" },
      { r: "▶", t: " ▶ ", dica: "Guardar em variável: 5 ▶ a" },
      { r: "!", t: "!", u: "factorial(#)" },
      { r: "simplify", t: "simplify(|)", u: "simplify(#)" },
      { r: "expand", t: "expand(|)", u: "expand(#)" },
      { r: "factor", t: "factor(|)", u: "factor(#)" },
      { r: "◀", acao: "esq", dica: "Cursor para a esquerda" },
      { r: "▷", acao: "dir", dica: "Cursor para a direita" },
    ],
  },
  {
    nome: "RF",
    teclas: [
      rf("dbm2w", "dBm → W"), rf("w2dbm", "W → dBm"), rf("db2lin", "dB → linear"),
      rf("lin2db", "linear → dB"), rf("wavelength", "λ = c0/(f·√εr)"),
      rf("vswr2gamma", "VSWR → |Γ|"), rf("gamma2rl", "|Γ| → perda de retorno"),
      rf("rl2vswr", "Perda de retorno → VSWR"), rf("zl2gamma", "Γ = (ZL − Z0)/(ZL + Z0)"),
      rf("mismatch", "Perda por descasamento"),
      rf("zin", "Impedância de entrada da linha"), rf("qwt", "Transformador λ/4"),
      rf("msw", "Largura da microfita"), rf("msz0", "Z0 da microfita"), rf("z0coax", "Z0 do coaxial"),
      rf("fspl", "Perda no espaço livre"), rf("friis", "Equação de Friis"), rf("ktb", "Ruído térmico kTB"),
      rf("friisnf", "NF em cascata (listas)"), rf("shannon", "Capacidade de Shannon"),
    ],
  },
];

export const LINHA_RPN: Tecla[] = [
  { r: "ENTER", acao: "enter", classe: "enter", dica: "Empilha (vazio: duplica)" },
  { r: "SWAP", acao: "swap", dica: "Troca os níveis 1 e 2" },
  { r: "DROP", acao: "drop", dica: "Descarta o nível 1" },
  { r: "±", u: "-#", t: "-", dica: "Troca o sinal" },
  { r: "CLR", acao: "limpar-pilha", dica: "Limpa a pilha" },
];

export function montarTeclado(
  container: HTMLElement,
  rpn: boolean,
  aoTeclar: (tecla: Tecla) => void,
  paginaInicial = 0,
): void {
  container.replaceChildren();
  const abas = document.createElement("div");
  abas.className = "teclado-abas";
  abas.setAttribute("role", "tablist");
  const grade = document.createElement("div");
  grade.className = "teclado-grade";

  const botao = (t: Tecla) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = `tecla ${t.classe ?? ""}`.trim();
    b.textContent = t.r;
    if (t.dica) b.title = t.dica;
    b.addEventListener("pointerdown", (ev) => ev.preventDefault()); // não tirar o foco do editor
    b.addEventListener("click", () => aoTeclar(t));
    return b;
  };

  const mostrar = (n: number) => {
    abas.querySelectorAll("button").forEach((b, k) => b.setAttribute("aria-selected", String(k === n)));
    grade.replaceChildren();
    if (rpn) {
      const linha = document.createElement("div");
      linha.className = "teclado-linha-rpn";
      LINHA_RPN.forEach((t) => linha.append(botao(t)));
      grade.append(linha);
    }
    PAGINAS[n].teclas.forEach((t) => grade.append(botao(t)));
    container.dataset.pagina = String(n);
  };

  PAGINAS.forEach((p, n) => {
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = p.nome;
    b.setAttribute("role", "tab");
    b.addEventListener("pointerdown", (ev) => ev.preventDefault());
    b.addEventListener("click", () => mostrar(n));
    abas.append(b);
  });

  container.append(abas, grade);
  mostrar(paginaInicial);
}
