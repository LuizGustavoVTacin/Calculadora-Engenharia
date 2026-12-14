"""Linhas de transmissão: impedância de entrada, stubs, λ/4, coaxial, microfita,
stripline, CPW e casamento com rede L.

Fórmulas quase-estáticas (sem espessura de metalização nem dispersão), como em
Pozar, Microwave Engineering, cap. 2, 3 e 5. Comprimentos em metros; `l_lambda`
é o comprimento em comprimentos de onda (0.25 = λ/4).
"""

from __future__ import annotations

import sympy as sp

from calceng.constantes import ETA0
from calceng.lista import Lista
from calceng.registro import funcao

_s = sp.sympify
_LN10_20 = sp.log(10) / 20  # dB → Np


def linha(descricao: str, formula: str, exemplo: str, por_elemento=True, **kw):
    return funcao("Linhas", descricao, formula, exemplo=exemplo, por_elemento=por_elemento, **kw)


@linha(
    "Impedância de entrada de uma linha de comprimento l (em λ) terminada em ZL; "
    "perda_db opcional = atenuação total da linha (ida)",
    "Zin = Z0·(ZL·cosh γl + Z0·senh γl)/(Z0·cosh γl + ZL·senh γl), γl = αl + j2πl/λ",
    "zin(100, 50, 1/4)",
)
def zin(zl, z0, l_lambda, perda_db=0):
    zl, z0 = _s(zl), _s(z0)
    gl = _s(perda_db) * _LN10_20 + sp.I * 2 * sp.pi * _s(l_lambda)
    return z0 * (zl * sp.cosh(gl) + z0 * sp.sinh(gl)) / (z0 * sp.cosh(gl) + zl * sp.sinh(gl))


@linha(
    "Impedância de entrada de um stub em curto (sem perdas)",
    "Zin = j·Z0·tan(2πl/λ)",
    "zshort(50, 1/8)",
)
def zshort(z0, l_lambda):
    return sp.I * _s(z0) * sp.tan(2 * sp.pi * _s(l_lambda))


@linha(
    "Impedância de entrada de um stub em aberto (sem perdas)",
    "Zin = −j·Z0·cot(2πl/λ)",
    "zopen(50, 1/8)",
)
def zopen(z0, l_lambda):
    return -sp.I * _s(z0) * sp.cot(2 * sp.pi * _s(l_lambda))


@linha(
    "Impedância do transformador de quarto de onda entre Zin e ZL (reais)",
    "Z0 = √(Zin·ZL)",
    "qwt(50, 100)",
)
def qwt(z_entrada, zl):
    return sp.sqrt(_s(z_entrada) * _s(zl))


@linha(
    "Impedância característica de cabo coaxial: D = diâmetro interno da malha, d = do condutor",
    "Z0 = η0/(2π·√εr)·ln(D/d)",
    "z0coax(3.5, 1, 1)",
)
def z0coax(d_ext, d_int, er=1):
    return ETA0 / (2 * sp.pi * sp.sqrt(_s(er))) * sp.log(_s(d_ext) / _s(d_int))


# ---------------------------------------------------------------- microfita


def _ms_eeff(w, h, er):
    return (er + 1) / 2 + (er - 1) / 2 / sp.sqrt(1 + 12 * h / w)


@linha(
    "Permissividade efetiva da microfita (W largura, h espessura do substrato)",
    "εe = (εr+1)/2 + (εr−1)/2 · 1/√(1 + 12h/W)",
    "mseeff(0.391, 0.127, 2.2)",
    referencia="Pozar, Microwave Engineering, eq. de microfita (cap. 3)",
)
def mseeff(w, h, er):
    return _ms_eeff(_s(w), _s(h), _s(er))


@linha(
    "Impedância característica da microfita (análise; W e h na mesma unidade)",
    "W/h ≤ 1: Z0 = 60/√εe·ln(8h/W + W/4h); "
    "W/h ≥ 1: Z0 = 120π/(√εe·[W/h + 1,393 + 0,667·ln(W/h + 1,444)])",
    "msz0(0.391, 0.127, 2.2)",
    referencia="Pozar, Microwave Engineering, eq. de microfita (cap. 3)",
    aproximada=True,
)
def msz0(w, h, er):
    w, h, er = _s(w), _s(h), _s(er)
    u = w / h
    ee = _ms_eeff(w, h, er)
    if not u.is_number:
        raise ValueError("msz0 precisa de valores numéricos")
    if u <= 1:
        return 60 / sp.sqrt(ee) * sp.log(8 / u + u / 4)
    return (
        120
        * sp.pi
        / (
            sp.sqrt(ee)
            * (u + sp.Rational("1.393") + sp.Rational("0.667") * sp.log(u + sp.Rational("1.444")))
        )
    )


@linha(
    "Largura da microfita para a impedância Z0 (síntese; resultado na unidade de h)",
    "W/h = 8e^A/(e^2A − 2) se W/h < 2; "
    "senão 2/π·[B − 1 − ln(2B − 1) + (εr−1)/(2εr)·(ln(B − 1) + 0,39 − 0,61/εr)]",
    "msw(50, 0.127, 2.2)",
    referencia="Pozar, Microwave Engineering, eq. de microfita (cap. 3)",
    aproximada=True,
)
def msw(z0, h, er):
    z0, h, er = _s(z0), _s(h), _s(er)
    a = z0 / 60 * sp.sqrt((er + 1) / 2) + (er - 1) / (er + 1) * (
        sp.Rational("0.23") + sp.Rational("0.11") / er
    )
    b = 377 * sp.pi / (2 * z0 * sp.sqrt(er))
    u = 8 * sp.exp(a) / (sp.exp(2 * a) - 2)
    if sp.N(u) >= 2:
        u = 2 / sp.pi * (
            b - 1 - sp.log(2 * b - 1)
            + (er - 1) / (2 * er) * (sp.log(b - 1) + sp.Rational("0.39") - sp.Rational("0.61") / er)
        )  # fmt: skip
    return u * h


# ---------------------------------------------------------------- stripline


@linha(
    "Impedância característica da stripline (b = distância entre planos de terra, metal fino)",
    "Z0 = 30π/√εr · b/(We + 0,441b), We/b = W/b − (0,35 − W/b)² se W/b < 0,35",
    "slz0(0.266, 0.32, 2.2)",
    referencia="Pozar, Microwave Engineering, eq. de stripline (cap. 3)",
    aproximada=True,
)
def slz0(w, b, er):
    w, b, er = _s(w), _s(b), _s(er)
    u = w / b
    if sp.N(u) < sp.Rational("0.35"):
        u = u - (sp.Rational("0.35") - u) ** 2
    return 30 * sp.pi / sp.sqrt(er) / (u + sp.Rational("0.441"))


@linha(
    "Largura da stripline para a impedância Z0 (síntese; resultado na unidade de b)",
    "W/b = x se √εr·Z0 < 120; senão 0,85 − √(0,6 − x), x = 30π/(√εr·Z0) − 0,441",
    "slw(50, 0.32, 2.2)",
    referencia="Pozar, Microwave Engineering, eq. de stripline (cap. 3)",
    aproximada=True,
)
def slw(z0, b, er):
    z0, b, er = _s(z0), _s(b), _s(er)
    x = 30 * sp.pi / (sp.sqrt(er) * z0) - sp.Rational("0.441")
    u = x if sp.N(sp.sqrt(er) * z0) < 120 else sp.Rational("0.85") - sp.sqrt(sp.Rational("0.6") - x)
    return u * b


# ---------------------------------------------------------------- CPW


def _k(m):
    return sp.elliptic_k(m)  # integral elíptica completa K(m), m = k²


@linha(
    "Impedância característica do guia coplanar (CPW) sobre substrato de espessura h: "
    "S = largura da trilha central, W = largura das fendas",
    "Z0 = 30π/√εe · K(k')/K(k), k = S/(S + 2W)",
    "cpwz0(1, 0.2071, 1000, 1)",
    referencia="Simons, Coplanar Waveguide Circuits, Components, and Systems (CPW convencional)",
)
def cpwz0(s, w, h, er):
    s, w, h, er = _s(s), _s(w), _s(h), _s(er)
    k = s / (s + 2 * w)
    k1 = sp.sinh(sp.pi * s / (4 * h)) / sp.sinh(sp.pi * (s + 2 * w) / (4 * h))
    ee = 1 + (er - 1) / 2 * _k(1 - k**2) * _k(k1**2) / (_k(k**2) * _k(1 - k1**2))
    return 30 * sp.pi / sp.sqrt(ee) * _k(1 - k**2) / _k(k**2)


# ---------------------------------------------------------------- casamento


@funcao(
    "Linhas",
    "Casamento com rede L (componentes concentrados) da carga ZL para Z0. Devolve as duas "
    "soluções {X, B}: X = reatância série (Ω), B = susceptância em paralelo (S). "
    "Se Re(ZL) > Z0, B fica do lado da carga; senão, X fica do lado da carga.",
    "Pozar, seção 5.1 (redes L)",
    exemplo="lmatch(200 - 100i, 100)",
)
def lmatch(zl, z0=50):
    zl, z0 = _s(zl), _s(z0)
    rl, xl = sp.re(zl), sp.im(zl)
    if not (rl.is_number and xl.is_number):
        raise ValueError("lmatch precisa de valores numéricos")
    if rl <= 0:
        raise ValueError("a carga precisa ter parte real positiva")
    solucoes = []
    if rl > z0:
        raiz = sp.sqrt(rl / z0) * sp.sqrt(rl**2 + xl**2 - z0 * rl)
        for sinal in (1, -1):
            b = (xl + sinal * raiz) / (rl**2 + xl**2)
            x = 1 / b + xl * z0 / rl - z0 / (b * rl)
            solucoes.append(Lista(sp.simplify(x), sp.simplify(b)))
    else:
        for sinal in (1, -1):
            x = sinal * sp.sqrt(rl * (z0 - rl)) - xl
            b = sinal * sp.sqrt((z0 - rl) / rl) / z0
            solucoes.append(Lista(sp.simplify(x), sp.simplify(b)))
    return Lista(*solucoes)


@funcao(
    "Linhas",
    "Componente que realiza a reatância X (Ω) na frequência f: "
    "X > 0 → indutor (H); X < 0 → capacitor (F, negativo para indicar)",
    "L = X/(2πf); C = −1/(2πf·X)",
    exemplo="x2lc(122, 500e6)",
    por_elemento=True,
)
def x2lc(x, f):
    x, w = _s(x), 2 * sp.pi * _s(f)
    return x / w if sp.N(x) >= 0 else 1 / (w * x)


@funcao(
    "Linhas",
    "Componente que realiza a susceptância B (S) na frequência f: "
    "B > 0 → capacitor (F); B < 0 → indutor (H, negativo para indicar)",
    "C = B/(2πf); L = −1/(2πf·B)",
    exemplo="b2lc(0.0029, 500e6)",
    por_elemento=True,
)
def b2lc(b, f):
    b, w = _s(b), 2 * sp.pi * _s(f)
    return b / w if sp.N(b) >= 0 else 1 / (w * b)
