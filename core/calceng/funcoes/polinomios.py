"""Polinômios por coeficientes (como na HP: {1, -3, 2} = x² − 3x + 2) e teoria dos números.

As funções simbólicas do SymPy (roots, quo, rem, apart, factor…) também estão
disponíveis direto, com descrição no catálogo.
"""

from __future__ import annotations

import sympy as sp
from sympy.ntheory.digits import digits as _digits
from sympy.ntheory.modular import crt as _crt

from calceng.lista import Lista
from calceng.registro import funcao

_s = sp.sympify


def poli(descricao: str, formula: str, exemplo: str, **kw):
    return funcao("Polinômios", descricao, formula, exemplo=exemplo, **kw)


def numeros(descricao: str, formula: str, exemplo: str, **kw):
    return funcao("Números", descricao, formula, exemplo=exemplo, **kw)


def _coeficientes(p, nome: str = "p") -> list:
    if not isinstance(p, Lista) or len(p) == 0:
        raise ValueError(
            f"{nome} deve ser a lista de coeficientes, do maior grau ao menor: {{1, -3, 2}}"
        )
    coef = list(p.args)
    while len(coef) > 1 and coef[0] == 0:
        coef.pop(0)
    return coef


def _inteiro(x, nome: str) -> int:
    x = _s(x)
    if not (x.is_number and x.is_integer):
        raise ValueError(f"{nome} deve ser inteiro")
    return int(x)


# ---------------------------------------------------------------- polinômios


@poli(
    "Raízes (numéricas) do polinômio de coeficientes p",
    "p(x) = p1·xⁿ + … + pn+1 = 0",
    "proot({1, -3, 2})",
)
def proot(p):
    coef = _coeficientes(p)
    if len(coef) == 1:
        raise ValueError("polinômio constante não tem raízes")
    x = sp.Dummy("x")
    poly = sp.Poly(coef, x)
    if poly.free_symbols - {x}:
        raise ValueError("os coeficientes devem ser numéricos")
    return Lista(*poly.nroots(n=15))


@poli(
    "Coeficientes do polinômio mônico com as raízes dadas",
    "(x − r1)(x − r2)…",
    "pcoeff({1, 2})",
)
def pcoeff(r):
    raizes = _coeficientes(r, "r") if isinstance(r, Lista) else None
    if raizes is None:
        raise ValueError("r deve ser a lista de raízes: {1, 2}")
    x = sp.Dummy("x")
    expr = sp.prod([x - v for v in r.args])
    return Lista(*sp.Poly(sp.expand(expr), x).all_coeffs())


@poli("Valor do polinômio de coeficientes p em x (Horner)", "p(x)", "polyval({1, -3, 2}, 5)")
def polyval(p, x):
    coef = _coeficientes(p)
    if isinstance(x, Lista):
        return Lista(*[polyval(p, v) for v in x.args])
    v = sp.Integer(0)
    for c in coef:
        v = v * x + c
    return sp.expand(v)


@poli(
    "Coeficientes do polinômio expr na variável x, do maior grau ao menor",
    "expr = c1·xⁿ + … + cn+1",
    "coeffs(2x^3 - x + 5, x)",
)
def coeffs(expr, x):
    try:
        return Lista(*sp.Poly(sp.expand(expr), x).all_coeffs())
    except sp.PolynomialError as exc:
        raise ValueError(f"não é um polinômio em {x}") from exc


@poli(
    "Polinômio na variável x a partir da lista de coeficientes",
    "c1·xⁿ + … + cn+1",
    "poly2symb({1, -3, 2}, x)",
)
def poly2symb(p, x):
    coef = _coeficientes(p)
    n = len(coef) - 1
    return sp.Add(*[c * x ** (n - k) for k, c in enumerate(coef)])


# ---------------------------------------------------------------- números


@numeros(
    "Potência modular aᵇ mod n (rápida, para números grandes)", "aᵇ mod n", "powmod(3, 200, 13)"
)
def powmod(a, b, n):
    a, b, n = _inteiro(a, "a"), _inteiro(b, "b"), _inteiro(n, "n")
    if n <= 0:
        raise ValueError("n deve ser positivo")
    return sp.Integer(pow(a, b, n))


@numeros("Quociente inteiro (divisão euclidiana)", "a = q·b + r, 0 ≤ r < |b|", "iquo(17, 5)")
def iquo(a, b):
    a, b = _inteiro(a, "a"), _inteiro(b, "b")
    if b == 0:
        raise ZeroDivisionError
    q, r = divmod(a, b)
    if r < 0:  # resto sempre não negativo
        q, r = q + 1, r - b
    return sp.Integer(q)


@numeros(
    "Resto inteiro não negativo da divisão euclidiana", "a = q·b + r, 0 ≤ r < |b|", "irem(17, 5)"
)
def irem(a, b):
    a, b = _inteiro(a, "a"), _inteiro(b, "b")
    if b == 0:
        raise ZeroDivisionError
    return sp.Integer(a % abs(b))


@numeros(
    "Algoritmo de Euclides estendido: {g, x, y} com a·x + b·y = g = mdc(a, b)",
    "a·x + b·y = mdc(a, b)",
    "iegcd(240, 46)",
)
def iegcd(a, b):
    a, b = _inteiro(a, "a"), _inteiro(b, "b")
    x, y, g = sp.gcdex(a, b)
    return Lista(sp.Integer(g), sp.Integer(x), sp.Integer(y))


@numeros(
    "Teorema chinês do resto: {x, M} com x ≡ ri (mod mi) e M = produto dos módulos",
    "x ≡ r1 (mod m1), x ≡ r2 (mod m2), …",
    "crt({2, 3, 2}, {3, 5, 7})",
)
def crt(restos, modulos):
    if (
        not isinstance(restos, Lista)
        or not isinstance(modulos, Lista)
        or len(restos) != len(modulos)
    ):
        raise ValueError("use duas listas do mesmo tamanho: crt({r1, r2…}, {m1, m2…})")
    r = [_inteiro(v, "resto") for v in restos.args]
    m = [_inteiro(v, "módulo") for v in modulos.args]
    resultado = _crt(m, r)
    if resultado is None:
        raise ValueError("as congruências não têm solução comum")
    x, M = resultado
    return Lista(sp.Integer(x), sp.Integer(M))


@numeros(
    "Algarismos de n na base b, do mais significativo ao menos", "n = Σ dk·bᵏ", "todigits(255, 16)"
)
def todigits(n, b):
    n, b = _inteiro(n, "n"), _inteiro(b, "b")
    if b < 2:
        raise ValueError("a base deve ser ≥ 2")
    if n < 0:
        raise ValueError("n deve ser ≥ 0")
    return Lista(*[sp.Integer(d) for d in _digits(n, b)[1:]])


@numeros("Número a partir dos algarismos na base b", "n = Σ dk·bᵏ", "fromdigits({15, 15}, 16)")
def fromdigits(d, b):
    if not isinstance(d, Lista):
        raise ValueError("d deve ser a lista de algarismos: {1, 0, 1}")
    b = _inteiro(b, "b")
    n = 0
    for v in d.args:
        k = _inteiro(v, "algarismo")
        if not 0 <= k < b:
            raise ValueError(f"algarismo {k} inválido na base {b}")
        n = n * b + k
    return sp.Integer(n)
