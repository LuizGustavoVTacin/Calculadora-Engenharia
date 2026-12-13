"""Catálogo de comandos: funções do SymPy usadas diretamente, sintaxe especial da
calculadora e as funções registradas (REGISTRO), todas com descrição e exemplo."""

from __future__ import annotations

from calceng.constantes import CONSTANTES
from calceng.registro import REGISTRO

# (nome, categoria, sintaxe, descrição, exemplo)
_EMBUTIDOS: list[tuple[str, str, str, str, str]] = [
    # Sintaxe
    (":=", "Sintaxe", "nome := expr", "Define uma variável", "R := 50"),
    (":= (função)", "Sintaxe", "f(x) := expr", "Define uma função", "f(x) := x^2 + 1"),
    ("▶", "Sintaxe", "expr ▶ nome", "Guarda o valor numa variável (como STO▶)", "2.4e9 ▶ f0"),
    ("purge", "Sintaxe", "purge(nome, …)", "Apaga variáveis ou funções", "purge(R)"),
    ("Ans", "Sintaxe", "Ans", "Último resultado", "Ans * 2"),
    ("=", "Sintaxe", "a = b", "Equação (para solve e afins)", "solve(x^2 = 4, x)"),
    ("{ }", "Sintaxe", "{a, b, …}", "Lista; operações valem elemento a elemento", "{1, 2, 3} * 2"),
    ("[ ]", "Sintaxe", "[[a, b], [c, d]]", "Matriz ou vetor", "[[1, 2], [3, 4]]"),
    (
        "∠",
        "Sintaxe",
        "r∠θ",
        "Número complexo na forma polar (θ na unidade de ângulo atual)",
        "10∠45°",
    ),  # fmt: skip
    ("°", "Sintaxe", "θ°", "Ângulo em graus, em qualquer modo", "sin(30°)"),
    # Constantes
    ("pi", "Constantes", "pi | π", "π = 3,14159…", "2*pi"),
    ("e", "Constantes", "e", "Número de Euler, 2,71828…", "e^2"),
    ("i", "Constantes", "i | j", "Unidade imaginária", "(1 + 2j)^2"),
    ("oo", "Constantes", "oo | inf", "Infinito", "limit(1/x, x, oo)"),
    # Funções elementares
    ("sqrt", "Funções", "sqrt(x)", "Raiz quadrada", "sqrt(8)"),
    ("root", "Funções", "root(x, n)", "Raiz n-ésima", "root(27, 3)"),
    ("exp", "Funções", "exp(x)", "Exponencial eˣ", "exp(1)"),
    ("ln", "Funções", "ln(x)", "Logaritmo natural", "ln(e^3)"),
    ("log", "Funções", "log(x, [b])", "Logaritmo base 10, ou base b", "log(1000)"),
    ("abs", "Funções", "abs(x)", "Valor absoluto / módulo", "abs(3 + 4i)"),
    ("factorial", "Funções", "factorial(n) | n!", "Fatorial", "factorial(5)"),
    ("binomial", "Funções", "binomial(n, k)", "Combinações de n, k a k", "binomial(5, 2)"),
    ("floor", "Funções", "floor(x)", "Maior inteiro ≤ x", "floor(2.7)"),
    ("ceiling", "Funções", "ceiling(x)", "Menor inteiro ≥ x", "ceiling(2.1)"),
    ("sign", "Funções", "sign(x)", "Sinal", "sign(-3)"),
    # Trigonometria
    ("sin", "Trigonometria", "sin(x)", "Seno (unidade de ângulo atual)", "sin(pi/6)"),
    ("cos", "Trigonometria", "cos(x)", "Cosseno", "cos(pi/3)"),
    ("tan", "Trigonometria", "tan(x)", "Tangente", "tan(pi/4)"),
    ("asin", "Trigonometria", "asin(x)", "Arco-seno", "asin(1/2)"),
    ("acos", "Trigonometria", "acos(x)", "Arco-cosseno", "acos(0)"),
    ("atan", "Trigonometria", "atan(x)", "Arco-tangente", "atan(1)"),
    (
        "atan2",
        "Trigonometria",
        "atan2(y, x)",
        "Arco-tangente de y/x no quadrante certo",
        "atan2(1, -1)",
    ),  # fmt: skip
    ("sinh", "Trigonometria", "sinh(x)", "Seno hiperbólico", "sinh(0)"),
    ("cosh", "Trigonometria", "cosh(x)", "Cosseno hiperbólico", "cosh(0)"),
    ("tanh", "Trigonometria", "tanh(x)", "Tangente hiperbólica", "tanh(0)"),
    # Cálculo
    ("diff", "Cálculo", "diff(f, x, [n])", "Derivada (n-ésima)", "diff(sin(x)^2, x)"),
    ("limit", "Cálculo", "limit(f, x, a)", "Limite de f quando x → a", "limit(sin(x)/x, x, 0)"),
    (
        "series",
        "Cálculo",
        "series(f, x, [a], [n])",
        "Série de Taylor em torno de a",
        "series(exp(x), x, 0, 5)",
    ),  # fmt: skip
    (
        "nsolve",
        "Cálculo",
        "nsolve(f, x, x0)",
        "Raiz numérica a partir do chute x0",
        "nsolve(cos(x) - x, x, 1)",
    ),  # fmt: skip
    # Álgebra
    ("simplify", "Álgebra", "simplify(expr)", "Simplifica", "simplify(sin(x)^2 + cos(x)^2)"),
    ("expand", "Álgebra", "expand(expr)", "Expande produtos e potências", "expand((x + 1)^3)"),
    ("factor", "Álgebra", "factor(expr)", "Fatora", "factor(x^2 - 5x + 6)"),
    ("apart", "Álgebra", "apart(expr, x)", "Frações parciais", "apart(1/(x^2 - 1), x)"),
    ("together", "Álgebra", "together(expr)", "Junta em uma fração", "together(1/x + 1/y)"),
    # Complexos
    ("re", "Complexos", "re(z)", "Parte real", "re(3 + 4i)"),
    ("im", "Complexos", "im(z)", "Parte imaginária", "im(3 + 4i)"),
    ("arg", "Complexos", "arg(z)", "Argumento (unidade de ângulo atual)", "arg(1 + i)"),
    ("conjugate", "Complexos", "conjugate(z)", "Conjugado", "conjugate(3 + 4i)"),
    ("polar", "Complexos", "polar(r, θ)", "Complexo a partir de módulo e ângulo", "polar(2, pi/2)"),
    # Números
    ("gcd", "Números", "gcd(a, b)", "Máximo divisor comum", "gcd(84, 36)"),
    ("lcm", "Números", "lcm(a, b)", "Mínimo múltiplo comum", "lcm(4, 6)"),
    ("isprime", "Números", "isprime(n)", "Testa se n é primo", "isprime(97)"),
    ("factorint", "Números", "factorint(n)", "Fatoração em primos", "factorint(360)"),
    ("Mod", "Números", "Mod(a, n)", "Resto de a por n", "Mod(17, 5)"),
    # Matrizes
    ("det", "Matrizes", "det(M)", "Determinante", "det([[1, 2], [3, 4]])"),
    ("transpose", "Matrizes", "transpose(M)", "Transposta", "transpose([[1, 2], [3, 4]])"),
    ("trace", "Matrizes", "trace(M)", "Traço", "trace([[1, 2], [3, 4]])"),
]


def nomes_embutidos() -> set[str]:
    """Nomes de funções e constantes documentadas no catálogo (não podem ser redefinidos)."""
    return {n for n, *_ in _EMBUTIDOS if n.isidentifier()}


def catalogo() -> list[dict]:
    itens = [
        {
            "nome": n,
            "categoria": c,
            "sintaxe": s,
            "descricao": d,
            "exemplo": x,
            "formula": "",
            "referencia": "",
        }  # fmt: skip
        for n, c, s, d, x in _EMBUTIDOS
    ]
    itens += [
        {
            "nome": nome,
            "categoria": "Constantes",
            "sintaxe": nome,
            "descricao": f"{desc} [{unid}]" if unid else desc,
            "exemplo": nome,
            "formula": "",
            "referencia": "",
        }
        for nome, (_, desc, unid) in CONSTANTES.items()
    ]
    itens += [
        {
            "nome": i.nome,
            "categoria": i.categoria,
            "sintaxe": i.sintaxe,
            "descricao": i.descricao,
            "exemplo": i.exemplo,
            "formula": i.formula,
            "referencia": i.referencia,
        }  # fmt: skip
        for i in REGISTRO.values()
    ]
    return itens
