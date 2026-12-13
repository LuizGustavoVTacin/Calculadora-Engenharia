"""Resolução de triângulos (como o app Triangle Solver da HP Prime).

Lados a, b, c opostos aos ângulos A, B, C. Com três valores, sendo ao menos um lado,
o triângulo fica determinado (LLL, LAL, ALA, LAA) ou tem até duas soluções (LLA, o
caso ambíguo). Todas as funções devolvem {a, b, c, A, B, C}; ângulos na unidade da
calculadora.
"""

from __future__ import annotations

import sympy as sp

from calceng.lista import Lista
from calceng.registro import funcao

_s = sp.sympify
_ANGULOS_SAIDA = (3, 4, 5)  # posições de A, B, C em {a, b, c, A, B, C}
LADOS = ("a", "b", "c")
ANGULOS = ("A", "B", "C")
_OPOSTO = dict(zip(LADOS, ANGULOS, strict=True)) | dict(zip(ANGULOS, LADOS, strict=True))


def _f(x) -> float:
    v = complex(sp.N(_s(x), 30))
    if abs(v.imag) > 1e-12 * max(1.0, abs(v.real)):
        raise ValueError("os valores do triângulo devem ser reais")
    return v.real


def _simplificar(x):
    return sp.simplify(x) if sp.count_ops(x) < 80 else x


def resolver(dados: dict[str, object]) -> list[dict[str, sp.Expr]]:
    """Resolve o triângulo a partir de exatamente três valores (ao menos um lado).

    `dados` mapeia "a", "b", "c" (lados) e "A", "B", "C" (ângulos, em radianos) para
    valores; devolve uma lista com 0, 1 ou 2 soluções completas.
    """
    v = {k: _s(x) for k, x in dados.items() if x is not None}
    if len(v) != 3:
        raise ValueError("informe exatamente três valores (lados e/ou ângulos)")
    lados = [k for k in LADOS if k in v]
    angulos = [k for k in ANGULOS if k in v]
    if not lados:
        raise ValueError("informe ao menos um lado (só com ângulos o tamanho fica indefinido)")
    for k in lados:
        if _f(v[k]) <= 0:
            raise ValueError(f"o lado {k} deve ser positivo")
    for k in angulos:
        if not 0 < _f(v[k]) < _f(sp.pi):
            raise ValueError(f"o ângulo {k} deve estar entre 0 e 180°")

    if len(angulos) == 2:  # ALA ou LAA: o terceiro ângulo sai da soma
        falta = next(k for k in ANGULOS if k not in v)
        v[falta] = sp.pi - v[angulos[0]] - v[angulos[1]]
        if _f(v[falta]) <= 0:
            raise ValueError("a soma dos ângulos passa de 180°")
        lado = lados[0]
        razao = v[lado] / sp.sin(v[_OPOSTO[lado]])  # lei dos senos
        for k in LADOS:
            v.setdefault(k, razao * sp.sin(v[_OPOSTO[k]]))
        return [_completo(v)]

    if len(lados) == 3:  # LLL
        fa, fb, fc = (_f(v[k]) for k in LADOS)
        if fa + fb <= fc or fa + fc <= fb or fb + fc <= fa:
            raise ValueError("esses lados não formam um triângulo (desigualdade triangular)")
        return [_completo(_lll(v))]

    # dois lados e um ângulo
    (angulo,) = angulos
    oposto = _OPOSTO[angulo]
    if oposto not in v:  # LAL: o ângulo está entre os dois lados conhecidos
        l1, l2 = lados
        v[oposto] = sp.sqrt(v[l1] ** 2 + v[l2] ** 2 - 2 * v[l1] * v[l2] * sp.cos(v[angulo]))
        return [_completo(_lll(v))]

    # LLA (caso ambíguo): conhecidos o lado oposto ao ângulo e outro lado
    outro = next(k for k in lados if k != oposto)
    seno = v[outro] * sp.sin(v[angulo]) / v[oposto]
    fs = _f(seno)
    if fs > 1 + 1e-12:
        return []
    # terceiro lado pela lei dos cossenos: x² − 2·outro·cos(α)·x + outro² − oposto² = 0
    base = v[outro] * sp.cos(v[angulo])
    raiz = sp.sqrt(v[oposto] ** 2 - v[outro] ** 2 * sp.sin(v[angulo]) ** 2)
    candidatos = [base] if abs(fs - 1) <= 1e-12 else [base + raiz, base - raiz]
    falta = next(k for k in LADOS if k not in v)
    solucoes = []
    for terceiro in candidatos:
        if _f(terceiro) <= 1e-12:
            continue
        s = dict(v)
        s[falta] = terceiro
        solucoes.append(_completo(_lll(s)))
    return solucoes


def _lll(v: dict) -> dict:
    a, b, c = (v[k] for k in LADOS)
    s = dict(v)
    s.setdefault("A", sp.acos((b**2 + c**2 - a**2) / (2 * b * c)))
    s.setdefault("B", sp.acos((a**2 + c**2 - b**2) / (2 * a * c)))
    s.setdefault("C", sp.acos((a**2 + b**2 - c**2) / (2 * a * b)))
    return s


def _completo(v: dict) -> dict:
    return {k: _simplificar(v[k]) for k in (*LADOS, *ANGULOS)}


def area(s: dict) -> sp.Expr:
    return _simplificar(s["a"] * s["b"] * sp.sin(s["C"]) / 2)


def _lista(s: dict) -> Lista:
    return Lista(*[s[k] for k in (*LADOS, *ANGULOS)])


def _uma(dados: dict) -> Lista:
    solucoes = resolver(dados)
    if not solucoes:
        raise ValueError("não existe triângulo com esses valores")
    return _lista(solucoes[0])


def triangulo(descricao: str, formula: str, exemplo: str, **kw):
    return funcao("Triângulos", descricao, formula, exemplo=exemplo, **kw)


@triangulo(
    "Triângulo pelos três lados: {a, b, c, A, B, C}",
    "lei dos cossenos",
    "trisss(3, 4, 5)",
    retorna_angulo=_ANGULOS_SAIDA,
)
def trisss(a, b, c):
    return _uma({"a": a, "b": b, "c": c})


@triangulo(
    "Triângulo por dois lados e o ângulo entre eles (C, entre a e b): {a, b, c, A, B, C}",
    "c² = a² + b² − 2ab·cos C",
    "trisas(3, 90°, 4)",
    angulos=(1,),
    retorna_angulo=_ANGULOS_SAIDA,
)
def trisas(a, C, b):
    return _uma({"a": a, "b": b, "C": C})


@triangulo(
    "Triângulo por dois ângulos e o lado entre eles (c, entre A e B): {a, b, c, A, B, C}",
    "C = 180° − A − B; lei dos senos",
    "triasa(30°, 10, 60°)",
    angulos=(0, 2),
    retorna_angulo=_ANGULOS_SAIDA,
)
def triasa(A, c, B):
    return _uma({"A": A, "B": B, "c": c})


@triangulo(
    "Triângulo por dois ângulos e o lado oposto ao primeiro (a, oposto a A): {a, b, c, A, B, C}",
    "a/sin A = b/sin B = c/sin C",
    "triaas(30°, 60°, 5)",
    angulos=(0, 1),
    retorna_angulo=_ANGULOS_SAIDA,
)
def triaas(A, B, a):
    return _uma({"A": A, "B": B, "a": a})


@triangulo(
    "Caso ambíguo: lados a e b e o ângulo A (oposto a a). Cada linha é uma solução "
    "[a, b, c, A, B, C] (podem ser 0, 1 ou 2)",
    "sin B = b·sin A/a",
    "trissa(6, 8, 35°)",
    angulos=(2,),
    retorna_angulo=_ANGULOS_SAIDA,
)
def trissa(a, b, A):
    solucoes = resolver({"a": a, "b": b, "A": A})
    if not solucoes:
        raise ValueError("não existe triângulo com esses valores (o lado a é curto demais)")
    return sp.Matrix([[s[k] for k in (*LADOS, *ANGULOS)] for s in solucoes])


@triangulo(
    "Área do triângulo pelos três lados (fórmula de Heron)",
    "S = √(p(p−a)(p−b)(p−c)), p = (a+b+c)/2",
    "triarea(3, 4, 5)",
)
def triarea(a, b, c):
    a, b, c = _s(a), _s(b), _s(c)
    p = (a + b + c) / 2
    return _simplificar(sp.sqrt(p * (p - a) * (p - b) * (p - c)))
