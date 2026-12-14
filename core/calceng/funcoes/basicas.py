"""Funções gerais com sintaxe no estilo HP (cálculo, listas, matrizes).

Estas substituem ou complementam as do SymPy quando a sintaxe dele é pouco
prática numa calculadora, como integrate(f, (x, a, b)) → integrate(f, x, a, b).
"""

from __future__ import annotations

import sympy as sp

from calceng.lista import Lista
from calceng.registro import funcao

sum_py = sum  # o sum do Python, antes de a calculadora definir o seu


def normalizar(valor):
    """Converte resultados Python (list, dict, bool…) em objetos da calculadora."""
    if isinstance(valor, sp.Basic) and not isinstance(valor, sp.Tuple):
        return valor
    if isinstance(valor, Lista):
        return valor
    if isinstance(valor, list | tuple | set | sp.Tuple):
        itens = list(valor)
        if isinstance(valor, set):
            itens = sorted(itens, key=sp.default_sort_key)
        return Lista(*[normalizar(v) for v in itens])
    if isinstance(valor, dict):
        itens = sorted(valor.items(), key=lambda kv: sp.default_sort_key(sp.sympify(kv[0])))
        if itens and all(sp.sympify(k).is_number for k, _ in itens):
            # ex.: factorint(360) = {2: 3, 3: 2, 5: 1} → tabela [[2, 3], [3, 2], [5, 1]]
            return sp.Matrix([[sp.sympify(k), normalizar(v)] for k, v in itens])
        return Lista(*[sp.Eq(k, normalizar(v), evaluate=False) for k, v in itens])
    if isinstance(valor, bool):
        return sp.true if valor else sp.false
    return sp.sympify(valor)


def _exigir_lista(valor, nome: str) -> Lista:
    if not isinstance(valor, Lista):
        raise ValueError(f"{nome} espera uma lista, como {{1, 2, 3}}")
    return valor


# ---------------------------------------------------------------- Cálculo


@funcao(
    "Cálculo",
    "Integral indefinida, ou definida de a até b",
    sintaxe="integrate(f, x, [a, b])",
    exemplo="integrate(x*sin(x), x, 0, pi)",
)
def integrate(f, x=None, a=None, b=None):
    if x is None:
        return sp.integrate(f)
    if a is None and b is None:
        return sp.integrate(f, x)
    if a is None or b is None:
        raise ValueError("integral definida precisa dos dois limites: integrate(f, x, a, b)")
    return sp.integrate(f, (x, a, b))


@funcao(
    "Cálculo",
    "Somatório de f para k de a até b, ou soma dos elementos de uma lista",
    sintaxe="sum(f, k, a, b) | sum(lista)",
    exemplo="sum(1/k^2, k, 1, oo)",
)
def sum(f, k=None, a=None, b=None):  # noqa: A001  (nome da calculadora)
    if isinstance(f, Lista) and k is None:
        return sp.Add(*f.args)
    if isinstance(f, sp.MatrixBase) and k is None:
        return sp.Add(*f)  # todos os elementos (ex.: intervalo A1:C3 da planilha)
    if k is None or a is None or b is None:
        raise ValueError("use sum(f, k, a, b) ou sum({…})")
    return sp.summation(f, (k, a, b))


@funcao(
    "Cálculo",
    "Produtório de f para k de a até b, ou produto dos elementos de uma lista",
    sintaxe="product(f, k, a, b) | product(lista)",
    exemplo="product(k, k, 1, 5)",
)
def product(f, k=None, a=None, b=None):
    if isinstance(f, Lista) and k is None:
        return sp.Mul(*f.args)
    if isinstance(f, sp.MatrixBase) and k is None:
        return sp.Mul(*f)
    if k is None or a is None or b is None:
        raise ValueError("use product(f, k, a, b) ou product({…})")
    return sp.product(f, (k, a, b))


# ---------------------------------------------------------------- Álgebra


@funcao(
    "Álgebra",
    "Resolve uma equação ou sistema; devolve a lista de soluções",
    sintaxe="solve(eq, [x]) | solve({eq1, eq2}, {x, y})",
    exemplo="solve(x^2 - 5x + 6 = 0, x)",
)
def solve(eq, *variaveis):
    eqs = list(eq.args) if isinstance(eq, Lista) else eq
    vs = []
    for v in variaveis:
        vs.extend(v.args if isinstance(v, Lista) else [v])
    return normalizar(sp.solve(eqs, *vs))


# ---------------------------------------------------------------- Lógica


@funcao(
    "Lógica",
    "Se a condição for verdadeira, a; senão, b. Com condição simbólica, devolve a função "
    "por partes",
    sintaxe="ifte(condição, a, b)",
    exemplo="ifte(3 > 2, 10, 20)",
)
def ifte(condicao, a, b):
    c = sp.sympify(condicao)
    if c is sp.true:
        return a
    if c is sp.false:
        return b
    if c.is_number:  # número: 0 é falso, o resto verdadeiro (como nas planilhas)
        return b if c == 0 else a
    return sp.Piecewise((a, c), (b, True))


# ---------------------------------------------------------------- Listas


@funcao(
    "Listas",
    "Quantos elementos da lista (ou matriz) são números; com condição em x, quantos a satisfazem",
    sintaxe="count(lista, [condição em x])",
    exemplo="count({1, 5, 8, 12}, x > 4)",
)
def count(lista, condicao=None):
    if isinstance(lista, sp.MatrixBase):
        itens = list(lista)
    else:
        itens = list(_exigir_lista(lista, "count").args)
    if condicao is None:
        return sp.Integer(sum_py(1 for v in itens if getattr(v, "is_number", False)))
    x = sp.Symbol("x")
    total = 0
    for v in itens:
        r = sp.sympify(condicao).subs(x, v)
        if r not in (sp.true, sp.false):
            raise ValueError("a condição precisa usar só x e dar verdadeiro ou falso")
        total += r is sp.true
    return sp.Integer(total)


@funcao("Listas", "Quantidade de elementos de uma lista", exemplo="size({4, 5, 6})")
def size(lista):
    return sp.Integer(len(_exigir_lista(lista, "size")))


@funcao("Listas", "Lista em ordem crescente", exemplo="sort({3, 1, 2})")
def sort(lista):
    return Lista(*sorted(_exigir_lista(lista, "sort").args, key=sp.default_sort_key))


@funcao("Listas", "Lista em ordem inversa", exemplo="reverse({1, 2, 3})")
def reverse(lista):
    return Lista(*reversed(_exigir_lista(lista, "reverse").args))


@funcao("Listas", "Junta duas listas", exemplo="concat({1, 2}, {3})")
def concat(a, b):
    return Lista(*_exigir_lista(a, "concat").args, *_exigir_lista(b, "concat").args)


@funcao(
    "Listas",
    "Gera a lista de expr para var de a até b, com passo opcional",
    exemplo="seq(k^2, k, 1, 5)",
)
def seq(expr, var, a, b, passo=1):
    a, b, passo = sp.sympify(a), sp.sympify(b), sp.sympify(passo)
    if passo == 0:
        raise ValueError("passo não pode ser zero")
    n = sp.floor((b - a) / passo)
    if not n.is_number or n > 10_000:
        raise ValueError("seq: até 10 000 elementos")
    return Lista(*[expr.subs(var, a + k * passo) for k in range(int(n) + 1)])


@funcao(
    "Números",
    "Arredonda para n casas decimais (n pode ser negativo: round(1234, -2) = 1200)",
    sintaxe="round(x, [n=0])",
    exemplo="round(pi, 3)",
    por_elemento=True,
)
def round(x, n=0):  # noqa: A001
    x, n = sp.sympify(x), sp.sympify(n)
    if not n.is_integer:
        raise ValueError("round: o número de casas deve ser inteiro")
    if not x.is_number:
        raise ValueError("round: só para números")
    if x.is_real is False:
        return round(sp.re(x), n) + sp.I * round(sp.im(x), n)
    escala = sp.Integer(10) ** n
    # meio para longe do zero (como as calculadoras), e não o "meio para o par" do Python
    return sp.sign(x) * sp.floor(sp.Abs(x) * escala + sp.Rational(1, 2)) / escala


@funcao(
    "Listas",
    "Maior valor (argumentos ou lista)",
    sintaxe="max(a, b, …) | max(lista)",
    exemplo="max({3, 9, 2})",
)
def max(*args):  # noqa: A001
    if len(args) == 1 and isinstance(args[0], Lista):
        args = args[0].args
    return sp.Max(*args)


@funcao(
    "Listas",
    "Menor valor (argumentos ou lista)",
    sintaxe="min(a, b, …) | min(lista)",
    exemplo="min(4, 1, 7)",
)
def min(*args):  # noqa: A001
    if len(args) == 1 and isinstance(args[0], Lista):
        args = args[0].args
    return sp.Min(*args)


# ---------------------------------------------------------------- Matrizes


@funcao("Matrizes", "Matriz identidade n×n", exemplo="identity(3)")
def identity(n):
    return sp.eye(int(n))
