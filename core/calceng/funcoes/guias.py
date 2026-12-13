"""Guias de onda retangulares e circulares: frequência de corte, constante de propagação,
comprimento de onda no guia, impedância de onda e atenuação (condutor e dielétrico).

Dimensões em metros, frequência em Hz. Guia retangular a × b (a ≥ b), preenchido com
dielétrico de permissividade relativa εr (1 = ar). Referência: Pozar, Microwave
Engineering, cap. 3.
"""

from __future__ import annotations

import mpmath
import sympy as sp

from calceng.constantes import C0, ETA0, MU0
from calceng.registro import funcao

_s = sp.sympify
_POZAR = "Pozar, Microwave Engineering"


def guia(descricao: str, formula: str, exemplo: str, secao: str, **kw):
    return funcao("Guias de onda", descricao, formula, f"{_POZAR}, {secao}", exemplo=exemplo, **kw)


def _modo(m, n) -> tuple[sp.Expr, sp.Expr]:
    m, n = _s(m), _s(n)
    for v, nome in ((m, "m"), (n, "n")):
        if v.is_number and not (v.is_integer and v >= 0):
            raise ValueError(f"{nome} deve ser um inteiro ≥ 0")
    if m == 0 and n == 0:
        raise ValueError("o modo (0, 0) não existe")
    return m, n


def _kc(a, b, m, n):
    m, n = _modo(m, n)
    return sp.sqrt((m * sp.pi / _s(a)) ** 2 + (n * sp.pi / _s(b)) ** 2)


def _k(f, er):
    return 2 * sp.pi * _s(f) * sp.sqrt(_s(er)) / C0


def _beta(f, a, b, m, n, er):
    return sp.sqrt(_k(f, er) ** 2 - _kc(a, b, m, n) ** 2)


def _propaga(f, a, b, m, n, er) -> None:
    k, kc = _k(f, er), _kc(a, b, m, n)
    if (k - kc).is_number and not (k > kc):
        raise ValueError("abaixo da frequência de corte: o modo não se propaga")


@guia(
    "Frequência de corte (Hz) do modo TEmn/TMmn no guia retangular a × b",
    "fc = c/(2π√εr)·√((mπ/a)² + (nπ/b)²)",
    "wgfc(22.86e-3, 10.16e-3, 1, 0)",
    "seç. 3.3",
    sintaxe="wgfc(a, b, m, n, [εr=1])",
)
def wgfc(a, b, m, n, er=1):
    return C0 * _kc(a, b, m, n) / (2 * sp.pi * sp.sqrt(_s(er)))


@guia(
    "Constante de propagação β (rad/m) do modo mn; abaixo do corte o resultado é imaginário "
    "(j·α, atenuação do modo evanescente)",
    "β = √(k² − kc²), k = 2πf√εr/c",
    "wgbeta(10e9, 22.86e-3, 10.16e-3, 1, 0)",
    "seç. 3.3",
    sintaxe="wgbeta(f, a, b, m, n, [εr=1])",
    por_elemento=True,
)
def wgbeta(f, a, b, m, n, er=1):
    return _beta(f, a, b, m, n, er)


@guia(
    "Comprimento de onda no guia (m) do modo mn",
    "λg = 2π/β",
    "wglambdag(10e9, 22.86e-3, 10.16e-3, 1, 0)",
    "seç. 3.3",
    sintaxe="wglambdag(f, a, b, m, n, [εr=1])",
    por_elemento=True,
)
def wglambdag(f, a, b, m, n, er=1):
    _propaga(f, a, b, m, n, er)
    return 2 * sp.pi / _beta(f, a, b, m, n, er)


@guia(
    "Impedância de onda (Ω) do modo TEmn",
    "Z_TE = k·η/β, η = η0/√εr",
    "wgzte(10e9, 22.86e-3, 10.16e-3, 1, 0)",
    "seç. 3.3",
    sintaxe="wgzte(f, a, b, m, n, [εr=1])",
    por_elemento=True,
)
def wgzte(f, a, b, m, n, er=1):
    _propaga(f, a, b, m, n, er)
    return _k(f, er) * ETA0 / sp.sqrt(_s(er)) / _beta(f, a, b, m, n, er)


@guia(
    "Impedância de onda (Ω) do modo TMmn (m, n ≥ 1)",
    "Z_TM = β·η/k, η = η0/√εr",
    "wgztm(20e9, 22.86e-3, 10.16e-3, 1, 1)",
    "seç. 3.3",
    sintaxe="wgztm(f, a, b, m, n, [εr=1])",
    por_elemento=True,
)
def wgztm(f, a, b, m, n, er=1):
    m, n = _modo(m, n)
    if m == 0 or n == 0:
        raise ValueError("os modos TM exigem m ≥ 1 e n ≥ 1")
    _propaga(f, a, b, m, n, er)
    return _beta(f, a, b, m, n, er) * ETA0 / sp.sqrt(_s(er)) / _k(f, er)


@guia(
    "Atenuação por perdas no condutor (Np/m) do modo TE10; σ = condutividade das paredes (S/m)",
    "αc = Rs/(a³·b·β·k·η)·(2bπ² + a³k²), Rs = √(ωμ0/2σ)",
    "wgalphac(10e9, 22.86e-3, 10.16e-3, 5.8e7)",
    "seç. 3.3 (modo TE10)",
    sintaxe="wgalphac(f, a, b, σ, [εr=1])",
    por_elemento=True,
)
def wgalphac(f, a, b, sigma, er=1):
    _propaga(f, a, b, 1, 0, er)
    f, a, b, er = _s(f), _s(a), _s(b), _s(er)
    rs = sp.sqrt(2 * sp.pi * f * MU0 / (2 * _s(sigma)))
    k, beta, eta = _k(f, er), _beta(f, a, b, 1, 0, er), ETA0 / sp.sqrt(er)
    return rs / (a**3 * b * beta * k * eta) * (2 * b * sp.pi**2 + a**3 * k**2)


@guia(
    "Atenuação por perdas no dielétrico (Np/m) do modo mn, com tangente de perdas tanδ",
    "αd = k²·tanδ/(2β)",
    "wgalphad(15e9, 1.07e-2, 0.43e-2, 1, 0, 2.08, 0.0004)",
    "seç. 3.1",
    por_elemento=True,
)
def wgalphad(f, a, b, m, n, er, tand):
    _propaga(f, a, b, m, n, er)
    return _k(f, er) ** 2 * _s(tand) / (2 * _beta(f, a, b, m, n, er))


@guia(
    "Modos do guia retangular com corte abaixo de fmax: cada linha é [m, n, fc] "
    "(TEmn; o TMmn tem o mesmo corte quando m, n ≥ 1)",
    "fc,mn = c/(2√εr)·√((m/a)² + (n/b)²), em ordem crescente",
    "wgmodes(22.86e-3, 10.16e-3, 20e9)",
    "seç. 3.3",
    sintaxe="wgmodes(a, b, fmax, [εr=1])",
)
def wgmodes(a, b, fmax, er=1):
    av, bv, fv, ev = (float(sp.N(_s(x))) for x in (a, b, fmax, er))
    if min(av, bv, fv, ev) <= 0:
        raise ValueError("a, b, fmax e εr devem ser positivos")
    c = float(C0) / (2 * ev**0.5)
    modos = []
    for m in range(0, int(fv / c * av) + 2):
        for n in range(0, int(fv / c * bv) + 2):
            if m == n == 0:
                continue
            fc = c * ((m / av) ** 2 + (n / bv) ** 2) ** 0.5
            if fc <= fv:
                modos.append((fc, m, n))
    if not modos:
        raise ValueError("nenhum modo se propaga abaixo de fmax")
    if len(modos) > 200:
        raise ValueError("modos demais (mais de 200): reduza fmax")
    modos.sort()
    return sp.Matrix([[m, n, sp.Float(fc, 15)] for fc, m, n in modos])


def _zero_bessel(n, m, derivada: bool) -> sp.Float:
    n, m = _s(n), _s(m)
    if not (n.is_integer and n >= 0 and m.is_integer and m >= 1):
        raise ValueError("use n inteiro ≥ 0 e m inteiro ≥ 1")
    # o mpmath conta x = 0 como primeiro zero de J0′, que não é um modo: TE01 usa p′01 = 3,8317
    k = int(m) + 1 if derivada and n == 0 else int(m)
    with mpmath.workdps(30):
        return sp.Float(mpmath.besseljzero(int(n), k, derivative=int(derivada)), 25)


@guia(
    "Frequência de corte (Hz) do modo TEnm no guia circular de raio a (m)",
    "fc = p'nm·c/(2π·a·√εr), p'nm = m-ésimo zero de J'n",
    "cwfcte(10e-3, 1, 1)",
    "seç. 3.4",
    sintaxe="cwfcte(a, n, m, [εr=1])",
)
def cwfcte(a, n, m, er=1):
    return _zero_bessel(n, m, True) * C0 / (2 * sp.pi * _s(a) * sp.sqrt(_s(er)))


@guia(
    "Frequência de corte (Hz) do modo TMnm no guia circular de raio a (m)",
    "fc = pnm·c/(2π·a·√εr), pnm = m-ésimo zero de Jn",
    "cwfctm(10e-3, 0, 1)",
    "seç. 3.4",
    sintaxe="cwfctm(a, n, m, [εr=1])",
)
def cwfctm(a, n, m, er=1):
    return _zero_bessel(n, m, False) * C0 / (2 * sp.pi * _s(a) * sp.sqrt(_s(er)))
