// Teclado virtual. O bloco numérico e a linha de edição (cursor, apagar, limpar) ficam sempre
// no mesmo lugar; acima deles, uma grade de funções que troca de página (funções, cálculo,
// álgebra, estatística, probabilidade, letras). Em tela larga o teclado inteiro fica ao lado
// do histórico; no celular, a aba "123" alterna entre os números e a página de funções.
//
// Cada tecla diz o que inserir no modo algébrico (`t`, com "|" para o cursor), no Textbook
// (`l`, LaTeX com #? como campo) e o que fazer no RPN (`b`: operação binária, `u`: função de x
// com "#").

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

/** Função do catálogo: `args` é o que vai entre parênteses, com "|" onde o cursor para (os
 *  demais argumentos já entram com um valor válido); a dica mostra a sintaxe completa. */
function cmd(nome: string, args: string, dica: string, rotulo = nome): Tecla {
  const campos = args.replace(/\{\|?\}/g, "\\left\\{#?\\right\\}").replace("|", "#?");
  const t: Tecla = { r: rotulo, t: `${nome}(${args})`, l: `\\operatorname{${nome}}\\left(${campos}\\right)`, dica };
  // no RPN, função de um argumento só age direto no nível 1 da pilha
  if (args === "|") t.u = `${nome}(#)`;
  else if (args === "|, x") t.u = `${nome}(#, x)`;
  return t;
}

const letra = (r: string, l?: string): Tecla => ({ r, t: r, l });

export const NUMERICO: Tecla[] = [
  { r: "7", t: "7" }, { r: "8", t: "8" }, { r: "9", t: "9" },
  { r: "÷", t: "/", l: "\\frac{#@}{#?}", b: "/", classe: "op" },
  { r: "(", t: "(", l: "\\left(#?\\right)" },
  { r: "4", t: "4" }, { r: "5", t: "5" }, { r: "6", t: "6" },
  { r: "×", t: "*", l: "\\cdot", b: "*", classe: "op" },
  { r: ")", t: ")" },
  { r: "1", t: "1" }, { r: "2", t: "2" }, { r: "3", t: "3" },
  { r: "−", t: "-", b: "-", classe: "op" },
  { r: ",", t: ", ", dica: "Separa os argumentos de uma função" },
  { r: "0", t: "0" }, { r: ".", t: "." },
  { r: "ᴇ", t: "e", l: "\\times10^{#?}", dica: "Notação científica: 2ᴇ3 = 2000" },
  { r: "+", t: "+", b: "+", classe: "op" },
  { r: "↵", acao: "enter", dica: "Calcular (RPN: ENTER)", classe: "enter" },
];

export const EDICAO: Tecla[] = [
  { r: "◀", acao: "esq", dica: "Cursor para a esquerda (segure para repetir)", classe: "nav" },
  { r: "▶", acao: "dir", dica: "Cursor para a direita (segure para repetir)", classe: "nav" },
  { r: "Ans", t: "Ans", l: "\\operatorname{Ans}", dica: "Último resultado", classe: "nav" },
  { r: "⌫", acao: "apagar", dica: "Apagar (segure para repetir; na pilha RPN vazia: DROP)", classe: "acao" },
  { r: "AC", acao: "limpar", dica: "Limpa a linha de entrada", classe: "acao" },
];

export const PAGINAS: { nome: string; titulo: string; teclas: Tecla[] }[] = [
  {
    nome: "f(x)",
    titulo: "Funções elementares",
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
    nome: "Cálc",
    titulo: "Cálculo",
    teclas: [
      { r: "d/dx", t: "diff(|, x)", l: "\\frac{d}{dx}#?", u: "diff(#, x)", dica: "Derivada" },
      { r: "∫", t: "integrate(|, x)", l: "\\operatorname{integrate}\\left(#?,x\\right)", u: "integrate(#, x)", dica: "Integral indefinida" },
      { r: "∫ₐᵇ", t: "integrate(|, x, 0, 1)", l: "\\int_{#?}^{#?}#?\\,dx", dica: "integrate(f, x, a, b): integral definida de a até b" },
      { r: "Σ", t: "sum(|, k, 1, n)", l: "\\sum_{k=#?}^{#?}#?", dica: "Somatório" },
      { r: "lim", t: "limit(|, x, 0)", l: "\\lim_{x\\to#?}#?", dica: "Limite" },
      cmd("taylor", "|, x, 0, 5", "taylor(f, x, a, n): polinômio de Taylor de grau n em torno de a"),
      cmd("tangent", "|, x, 0", "tangent(f, x, a): reta tangente em x = a", "tang"),
      cmd("critpoints", "|, x", "critpoints(f, x): pontos críticos [x, f(x), tipo]", "crít"),
      cmd("fmin", "|, x, 0, 1", "fmin(f, x, a, b): mínimo de f em [a, b]", "mín"),
      cmd("fmax", "|, x, 0, 1", "fmax(f, x, a, b): máximo de f em [a, b]", "máx"),
      cmd("dblint", "|, x, 0, 1, y, 0, 1", "dblint(f, x, a, b, y, c, d): integral dupla", "∬"),
      cmd("arclen", "|, x, 0, 1", "arclen(f, x, a, b): comprimento de arco", "arco"),
      cmd("areabetween", "|, 0, x, 0, 1", "areabetween(f, g, x, a, b): área entre duas curvas", "área"),
      cmd("volrev", "|, x, 0, 1", "volrev(f, x, a, b): volume de revolução em torno do eixo x", "vol"),
      cmd("nint", "|, x, 0, 1", "nint(f, x, a, b): integral numérica", "∫num"),
      letra("x"), letra("y"), letra("t"),
      { r: "∞", t: "oo", l: "\\infty", dica: "Infinito" },
      { r: "=", t: "=", dica: "Equação" },
    ],
  },
  {
    nome: "Álg",
    titulo: "Álgebra, listas e matrizes",
    teclas: [
      letra("x"), letra("y"),
      { r: "=", t: "=", dica: "Equação" },
      { r: ":=", t: " := ", l: "\\coloneq", dica: "Definir variável ou função: f(x) := x^2" },
      { r: "sto▸", t: " ▶ ", dica: "Guardar em variável: 5 ▶ a" },
      { r: "solve", t: "solve(|, x)", u: "solve(#, x)", dica: "Resolver equação ou sistema" },
      { r: "simpl", t: "simplify(|)", u: "simplify(#)", dica: "Simplificar" },
      { r: "expand", t: "expand(|)", u: "expand(#)", dica: "Expandir" },
      { r: "factor", t: "factor(|)", u: "factor(#)", dica: "Fatorar" },
      cmd("proot", "{|}", "proot({a, b, c…}): raízes do polinômio com esses coeficientes", "raízes"),
      { r: "{ }", t: "{|}", l: "\\left\\{#?\\right\\}", dica: "Lista" },
      { r: "[ ]", t: "[|]", l: "\\begin{bmatrix}#?\\end{bmatrix}", dica: "Matriz/vetor: [[1, 2], [3, 4]]" },
      cmd("det", "|", "det(M): determinante"),
      cmd("inv", "|", "inv(M): matriz inversa"),
      cmd("linsys", "|", "linsys(A, b): resolve o sistema linear A·x = b", "A·x=b"),
      cmd("desolve", "|, x, y", "desolve(equação, x, y, [{y(0), y'(0)}]): equação diferencial", "EDO"),
      cmd("laplace", "|, t, s", "laplace(f, t, s): transformada de Laplace", "ℒ"),
      cmd("ilaplace", "|, s, t", "ilaplace(F, s, t): transformada inversa de Laplace", "ℒ⁻¹"),
      { r: "!", t: "!", u: "factorial(#)", dica: "Fatorial" },
      { r: "%", t: "/100", u: "#/100", dica: "Por cento" },
    ],
  },
  {
    nome: "Estat",
    titulo: "Estatística (dados em listas: {2, 4, 9})",
    teclas: [
      { r: "{ }", t: "{|}", l: "\\left\\{#?\\right\\}", dica: "Lista de dados" },
      cmd("mean", "{|}", "mean({dados}): média", "x̄"),
      cmd("median", "{|}", "median({dados}): mediana", "med"),
      cmd("stddev", "{|}", "stddev({dados}): desvio padrão amostral", "s"),
      cmd("variance", "{|}", "variance({dados}): variância amostral", "s²"),
      cmd("fivenum", "{|}", "fivenum({dados}): mín, Q1, mediana, Q3, máx", "5núm"),
      cmd("percentile", "{|}, 90", "percentile({dados}, p): percentil p (0 a 100)", "perc"),
      cmd("freqtable", "{|}", "freqtable({dados}): tabela de frequências", "freq"),
      cmd("outliers", "{|}", "outliers({dados}): valores discrepantes (1,5·IQR)", "outl"),
      cmd("zscore", "|", "zscore(x, μ, σ): escore z", "z"),
      cmd("corr", "{|}, {}", "corr({X}, {Y}): correlação", "r"),
      cmd("linfit", "{|}, {}", "linfit({X}, {Y}): reta de regressão", "reta"),
      cmd("tint1", "|", "tint1(x̄, s, n, confiança): intervalo de confiança t para a média", "IC t"),
      cmd("ttest1", "|", "ttest1(x̄, μ0, s, n, [cauda]): teste t para uma média", "t 1"),
      cmd("ttest2", "|", "ttest2(x̄1, s1, n1, x̄2, s2, n2, [cauda]): teste t para duas médias", "t 2"),
      cmd("ttestpaired", "{|}, {}", "ttestpaired({antes}, {depois}): teste t pareado", "t par"),
      cmd("anova1", "{|}, {}, {}", "anova1({grupo 1}, {grupo 2}, …): ANOVA de um fator", "anova"),
      cmd("chi2gof", "{|}, {}", "chi2gof({observado}, {esperado}): qui-quadrado de aderência", "χ²"),
      cmd("corrtest", "{|}, {}", "corrtest({X}, {Y}): teste de correlação", "r=0?"),
      cmd("nmean", "|", "nmean(σ, E, confiança): tamanho de amostra para estimar a média", "n"),
    ],
  },
  {
    nome: "Prob",
    titulo: "Probabilidade e distribuições",
    teclas: [
      cmd("comb", "|", "comb(n, k): combinações de n, k a k", "nCr"),
      cmd("perm", "|", "perm(n, k): arranjos de n, k a k", "nPr"),
      { r: "n!", t: "!", u: "factorial(#)", dica: "Fatorial: 5!" },
      cmd("bayes", "{|}, {}", "bayes({P(Hi)}, {P(E|Hi)}): probabilidades a posteriori"),
      cmd("expect", "{|}, {}", "expect({xi}, {pi}): valor esperado", "E[X]"),
      cmd("normcdf", "|, 0, 1", "normcdf(x, μ, σ): normal acumulada P(X ≤ x)", "Φ"),
      cmd("norminv", "|, 0, 1", "norminv(p, μ, σ): inversa da normal", "Φ⁻¹"),
      cmd("normpdf", "|, 0, 1", "normpdf(x, μ, σ): densidade normal", "φ"),
      cmd("tcdf", "|", "tcdf(t, gl): t de Student acumulada", "t"),
      cmd("tinv", "|", "tinv(p, gl): inversa da t de Student", "t⁻¹"),
      cmd("binompdf", "|", "binompdf(k, n, p): binomial P(X = k)", "bin="),
      cmd("binomcdf", "|", "binomcdf(k, n, p): binomial P(X ≤ k)", "bin≤"),
      cmd("poisspdf", "|", "poisspdf(k, λ): Poisson P(X = k)", "poi="),
      cmd("poisscdf", "|", "poisscdf(k, λ): Poisson P(X ≤ k)", "poi≤"),
      cmd("hypgeopdf", "|", "hypgeopdf(k, N, K, n): hipergeométrica P(X = k)", "hiper"),
      cmd("expcdf", "|", "expcdf(x, λ): exponencial acumulada", "exp≤"),
      cmd("unifcdf", "|", "unifcdf(x, a, b): uniforme acumulada", "unif≤"),
      cmd("weibullcdf", "|", "weibullcdf(x, k, λ): Weibull acumulada", "weib≤"),
      cmd("rand", "", "rand(): número aleatório em [0, 1)"),
      cmd("randint", "1, |", "randint(a, b): inteiro aleatório de a até b", "dado"),
    ],
  },
  {
    nome: "abc",
    titulo: "Letras e símbolos",
    teclas: [
      letra("x"), letra("y"), letra("z"), letra("t"), letra("n"),
      letra("a"), letra("b"), letra("c"), letra("k"), letra("m"),
      letra("θ", "\\theta"), letra("ω", "\\omega"), letra("α", "\\alpha"), letra("β", "\\beta"), letra("λ", "\\lambda"),
      letra("μ", "\\mu"), letra("σ", "\\sigma"),
      { r: "<", t: " < " }, { r: ">", t: " > " },
      { r: "␣", t: " ", dica: "Espaço" },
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

// o que está aberto sobrevive ao redesenho da tela (troca de modo, novo resultado…)
let abaNumeros = true; // só importa no celular: números ou página de funções
let paginaFuncoes = 0;

const REPETE = new Set<Tecla["acao"]>(["apagar", "esq", "dir"]);

export function montarTeclado(container: HTMLElement, rpn: boolean, aoTeclar: (tecla: Tecla) => void): void {
  container.replaceChildren();
  const dica = document.createElement("div");
  dica.className = "teclado-dica";
  dica.setAttribute("role", "status");
  const teclou = (t: Tecla) => {
    dica.textContent = t.dica ?? "";
    aoTeclar(t);
  };
  const abas = document.createElement("div");
  abas.className = "teclado-abas";
  abas.setAttribute("role", "tablist");
  const funcoes = document.createElement("div");
  funcoes.className = "teclado-grade teclado-funcoes";
  const edicao = document.createElement("div");
  edicao.className = "teclado-grade teclado-edicao";
  const numerico = document.createElement("div");
  numerico.className = "teclado-grade teclado-numerico";

  const botao = (t: Tecla) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = `tecla ${t.classe ?? ""}`.trim();
    b.textContent = t.r;
    if (t.r.length > 3) b.classList.add("longa");
    if (t.dica) b.title = t.dica;
    if (t.acao) b.dataset.acao = t.acao;
    if (REPETE.has(t.acao)) {
      // segurar repete; o clique sem ponteiro (teclado físico) também vale
      let espera = 0, repeticao = 0; // prettier-ignore
      const parar = () => {
        clearTimeout(espera);
        clearInterval(repeticao);
      };
      b.addEventListener("pointerdown", (ev) => {
        ev.preventDefault(); // não tirar o foco do editor
        parar();
        teclou(t);
        espera = window.setTimeout(() => (repeticao = window.setInterval(() => aoTeclar(t), 60)), 400);
      });
      for (const fim of ["pointerup", "pointerleave", "pointercancel"]) b.addEventListener(fim, parar);
      b.addEventListener("click", (ev) => ev.detail === 0 && teclou(t));
    } else {
      b.addEventListener("pointerdown", (ev) => ev.preventDefault());
      b.addEventListener("click", () => teclou(t));
    }
    return b;
  };

  const mostrar = () => {
    abas.querySelectorAll("button").forEach((b, k) => {
      const numeros = k === 0;
      b.setAttribute("aria-selected", String(numeros ? abaNumeros : !abaNumeros && k - 1 === paginaFuncoes));
      b.classList.toggle("ativa", !numeros && k - 1 === paginaFuncoes);
    });
    const pagina = PAGINAS[paginaFuncoes];
    funcoes.replaceChildren(...pagina.teclas.map(botao));
    funcoes.setAttribute("aria-label", pagina.titulo);
    dica.textContent = pagina.titulo;
    container.dataset.aba = abaNumeros ? "numeros" : "funcoes";
    container.dataset.pagina = pagina.nome;
  };

  const aba = (nome: string, titulo: string, escolher: () => void, classe = "") => {
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = nome;
    b.title = titulo;
    b.className = classe;
    b.setAttribute("role", "tab");
    b.addEventListener("pointerdown", (ev) => ev.preventDefault());
    b.addEventListener("click", () => (escolher(), mostrar()));
    abas.append(b);
  };
  aba("123", "Números e operações", () => (abaNumeros = true), "aba-numeros");
  PAGINAS.forEach((p, n) => aba(p.nome, p.titulo, () => ((abaNumeros = false), (paginaFuncoes = n))));

  if (rpn) {
    const linha = document.createElement("div");
    linha.className = "teclado-grade teclado-linha-rpn";
    linha.append(...LINHA_RPN.map(botao));
    container.append(abas, dica, funcoes, linha);
  } else container.append(abas, dica, funcoes);
  edicao.append(...EDICAO.map(botao));
  numerico.append(...NUMERICO.map(botao));
  container.append(edicao, numerico);
  mostrar();
}
