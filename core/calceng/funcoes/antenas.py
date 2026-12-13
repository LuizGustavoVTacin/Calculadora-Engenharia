"""Antenas e arranjos: dipolo, monopolo, espira, patch, hélice, refletor, aberturas,
fator de arranjo, pesos binomiais e de Dolph-Chebyshev, varredura e lóbulos de grade.

Comprimentos de antena e espaçamentos em comprimentos de onda (λ), salvo indicação.
Ângulos seguem a unidade da calculadora (RAD/DEG). Ganhos e diretividades em dBi.
θ é medido a partir do eixo do dipolo ou do arranjo (como em Balanis).
"""

from __future__ import annotations

import numpy as np
import sympy as sp

from calceng.constantes import C0, ETA0
from calceng.lista import Lista
from calceng.registro import funcao

_s = sp.sympify
_BALANIS = "Balanis, Antenna Theory"


def _log10(x):
    return sp.log(x, 10)


def _db(linear):
    return 10 * _log10(linear)


def _numero(x) -> float | None:
    """Valor numérico real de x, ou None se x ainda for simbólico."""
    x = _s(x)
    if not x.is_number:
        return None
    v = complex(sp.N(x))
    return v.real if abs(v.imag) <= 1e-12 * max(1.0, abs(v.real)) else None


def _inteiro(x, nome: str, minimo: int = 1) -> int:
    v = _numero(x)
    if v is None or abs(v - round(v)) > 1e-9 or round(v) < minimo:
        raise ValueError(f"{nome} deve ser um inteiro ≥ {minimo}")
    return int(round(v))


def _positivo(x, nome: str) -> sp.Expr:
    x = _s(x)
    if x.is_number and not (x.is_real and x > 0):
        raise ValueError(f"{nome} deve ser positivo")
    return x


def antena(descricao: str, formula: str, exemplo: str, referencia: str = _BALANIS, **kw):
    return funcao("Antenas", descricao, formula, referencia, exemplo=exemplo, **kw)


def arranjo(descricao: str, formula: str, exemplo: str, referencia: str = _BALANIS, **kw):
    return funcao("Arranjos", descricao, formula, referencia, exemplo=exemplo, **kw)


# ---------------------------------------------------------------- dipolo


def _q_dipolo(kl):
    """Integral da potência irradiada do dipolo fino (Balanis, seç. 4.5): P = η|I0|²/(4π)·Q."""
    g = sp.EulerGamma
    return (
        g + sp.log(kl) - sp.Ci(kl)
        + sp.sin(kl) / 2 * (sp.Si(2 * kl) - 2 * sp.Si(kl))
        + sp.cos(kl) / 2 * (g + sp.log(kl / 2) + sp.Ci(2 * kl) - 2 * sp.Ci(kl))
    )  # fmt: skip


def _campo_dipolo(L: float, theta: np.ndarray) -> np.ndarray:
    a = np.pi * L
    with np.errstate(all="ignore"):
        return np.abs((np.cos(a * np.cos(theta)) - np.cos(a)) / np.sin(theta))


def _max_dipolo(L: float) -> float:
    """Máximo do campo do dipolo, |F(θ)|, por amostragem fina e refinamento local."""
    theta = np.linspace(1e-6, np.pi - 1e-6, 20001)
    f = _campo_dipolo(L, theta)
    k = int(np.nanargmax(f))
    fino = np.linspace(theta[max(k - 1, 0)], theta[min(k + 1, len(theta) - 1)], 2001)
    return float(np.nanmax(_campo_dipolo(L, fino)))


@antena(
    "Resistência de radiação (Ω) do dipolo fino de comprimento L (em λ), "
    "referida ao máximo de corrente",
    "Rr = η/(2π)·{C + ln(kl) − Ci(kl) + ½·sin(kl)[Si(2kl) − 2Si(kl)] "
    "+ ½·cos(kl)[C + ln(kl/2) + Ci(2kl) − 2Ci(kl)]}, kl = 2πL",
    "dipoler(0.5)",
    por_elemento=True,
)
def dipoler(L):
    L = _positivo(L, "L")
    return ETA0 / (2 * sp.pi) * _q_dipolo(2 * sp.pi * L)


@antena(
    "Resistência de entrada (Ω) do dipolo fino de comprimento L (em λ), sem perdas, no centro",
    "Rin = Rr/sin²(πL)  (Rr referida ao máximo de corrente)",
    "dipolerin(0.1)",
    por_elemento=True,
)
def dipolerin(L):
    L = _positivo(L, "L")
    s = sp.sin(sp.pi * L)
    if s.is_number and abs(complex(sp.N(s))) < 1e-12:
        raise ValueError("no comprimento L = n·λ a corrente no centro é nula (Rin infinita)")
    return dipoler(L) / s**2


@antena(
    "Diretividade (dBi) do dipolo fino de comprimento L (em λ)",
    "D0 = 2·max|F(θ)|²/Q, F(θ) = [cos(πL·cosθ) − cos(πL)]/sinθ",
    "dipoled(0.5)",
    por_elemento=True,
)
def dipoled(L):
    v = _numero(L)
    if v is None or v <= 0:
        raise ValueError("L deve ser um número positivo")
    q = sp.N(_q_dipolo(2 * sp.pi * _s(L)), 30)
    return _db(2 * sp.Float(_max_dipolo(v), 15) ** 2 / q)


@antena(
    "Padrão de campo normalizado do dipolo de comprimento L (em λ) na direção θ",
    "|F(θ)|/max, F(θ) = [cos(πL·cosθ) − cos(πL)]/sinθ",
    "dipolepat(0.5, pi/3)",
    angulos=(1,),
)
def dipolepat(L, theta):
    v = _numero(L)
    if v is None or v <= 0:
        raise ValueError("L deve ter valor numérico positivo")
    a = sp.pi * _s(L)
    theta = _s(theta)
    if theta.is_number and sp.sin(theta).equals(0):
        return sp.Integer(0)
    campo = (sp.cos(a * sp.cos(theta)) - sp.cos(a)) / sp.sin(theta)
    return sp.Abs(campo) / sp.Float(_max_dipolo(v), 15)


@antena(
    "Resistência de radiação (Ω) do monopolo de altura h (em λ) sobre plano de terra perfeito",
    "Rr,mono = Rr,dipolo(2h)/2",
    "monopoler(0.25)",
    por_elemento=True,
)
def monopoler(h):
    return dipoler(2 * _s(h)) / 2


@antena(
    "Diretividade (dBi) do monopolo de altura h (em λ) sobre plano de terra perfeito",
    "D0,mono = 2·D0,dipolo(2h) → +3,01 dB",
    "monopoled(0.25)",
    por_elemento=True,
)
def monopoled(h):
    return dipoled(2 * _s(h)) + _db(2)


# ---------------------------------------------------------------- espira


@antena(
    "Resistência de radiação (Ω) da espira pequena de circunferência C (em λ) com N voltas",
    "Rr = 20π²·C⁴·N²  (C ≪ 1)",
    "loopr(0.1)",
    sintaxe="loopr(C, [N=1])",
    por_elemento=True,
)
def loopr(C, N=1):
    return 20 * sp.pi**2 * _positivo(C, "C") ** 4 * _s(N) ** 2


# ---------------------------------------------------------------- patch


def _patch_w(f, er):
    return C0 / (2 * f) * sp.sqrt(2 / (er + 1))


def _patch_ereff(w, h, er):
    return (er + 1) / 2 + (er - 1) / 2 / sp.sqrt(1 + 12 * h / w)


def _patch_dl(w, h, ereff):
    return (
        sp.Rational(412, 1000)
        * h
        * ((ereff + sp.Rational(3, 10)) * (w / h + sp.Rational(264, 1000)))
        / ((ereff - sp.Rational(258, 1000)) * (w / h + sp.Rational(8, 10)))
    )


@antena(
    "Projeto do patch retangular: {W, L} (m) para frequência f (Hz), "
    "εr e altura h (m) do substrato",
    "W = c/(2f)·√(2/(εr+1)); εreff = (εr+1)/2 + (εr−1)/2·(1+12h/W)^−½; "
    "ΔL = 0,412h(εreff+0,3)(W/h+0,264)/((εreff−0,258)(W/h+0,8)); L = c/(2f√εreff) − 2ΔL",
    "patch(10e9, 2.2, 1.588e-3)",
    f"{_BALANIS}, seç. 14.2 (modelo de linha de transmissão), exemplo 14.1",
)
def patch(f, er, h):
    f, er, h = _positivo(f, "f"), _positivo(er, "εr"), _positivo(h, "h")
    w = _patch_w(f, er)
    ereff = _patch_ereff(w, h, er)
    comprimento = C0 / (2 * f * sp.sqrt(ereff)) - 2 * _patch_dl(w, h, ereff)
    return Lista(w, comprimento)


@antena(
    "Permissividade efetiva da microfita/patch de largura W sobre substrato de altura h e εr",
    "εreff = (εr+1)/2 + (εr−1)/2·(1 + 12h/W)^−½  (W/h > 1)",
    "patcheps(1.186e-2, 1.588e-3, 2.2)",
    f"{_BALANIS}, seç. 14.2",
    por_elemento=True,
)
def patcheps(W, h, er):
    return _patch_ereff(_positivo(W, "W"), _positivo(h, "h"), _s(er))


# ---------------------------------------------------------------- hélice


@antena(
    "Diretividade (dBi) da hélice em modo axial: N espiras, circunferência C e passo S (em λ)",
    "D0 ≈ 15·N·C²·S  (Kraus; ¾ < C < 4/3, S ≈ ¼, N > 3)",
    "helixd(10, 1, 0.25)",
    f"{_BALANIS}, seç. 10.3",
    por_elemento=True,
)
def helixd(N, C, S):
    return _db(15 * _s(N) * _s(C) ** 2 * _s(S))


@antena(
    "Largura de feixe de meia potência da hélice em modo axial (N espiras, C e S em λ)",
    "HPBW ≈ 52°/(C·√(N·S))",
    "helixhpbw(10, 1, 0.25)",
    f"{_BALANIS}, seç. 10.3",
    retorna_angulo=True,
    por_elemento=True,
)
def helixhpbw(N, C, S):
    graus = 52 / (_s(C) * sp.sqrt(_s(N) * _s(S)))
    return graus * sp.pi / 180


@antena(
    "Impedância de entrada (Ω) da hélice em modo axial, circunferência C (em λ)",
    "Zin ≈ 140·C",
    "helixzin(1)",
    f"{_BALANIS}, seç. 10.3",
    por_elemento=True,
)
def helixzin(C):
    return 140 * _s(C)


# ---------------------------------------------------------------- aberturas


@antena(
    "Área efetiva (m²) de uma antena de ganho G (dBi) na frequência f (Hz)",
    "Ae = λ²·G/(4π)",
    "aeff(20, 10e9)",
    por_elemento=True,
)
def aeff(g_dbi, f):
    lam = C0 / _positivo(f, "f")
    return lam**2 / (4 * sp.pi) * sp.Integer(10) ** (_s(g_dbi) / 10)


@antena(
    "Ganho (dBi) de uma abertura de área efetiva Ae (m²) na frequência f (Hz)",
    "G = 4π·Ae/λ²",
    "aeff2g(0.01, 10e9)",
    por_elemento=True,
)
def aeff2g(ae, f):
    lam = C0 / _positivo(f, "f")
    return _db(4 * sp.pi * _positivo(ae, "Ae") / lam**2)


@antena(
    "Ganho (dBi) do refletor parabólico de diâmetro D (m) em f (Hz), eficiência η (0,55 padrão)",
    "G = η·(π·D/λ)²",
    "dishgain(1.2, 12e9)",
    "Stutzman & Thiele, Antenna Theory and Design, cap. 9",
    sintaxe="dishgain(D, f, [η=0.55])",
    por_elemento=True,
)
def dishgain(D, f, eficiencia=None):
    eficiencia = sp.Rational(55, 100) if eficiencia is None else _s(eficiencia)
    lam = C0 / _positivo(f, "f")
    return _db(eficiencia * (sp.pi * _positivo(D, "D") / lam) ** 2)


@antena(
    "Largura de feixe de meia potência aproximada do refletor parabólico (D em m, f em Hz)",
    "HPBW ≈ 70°·λ/D",
    "dishhpbw(1.2, 12e9)",
    "Stutzman & Thiele, Antenna Theory and Design, cap. 9",
    retorna_angulo=True,
    por_elemento=True,
)
def dishhpbw(D, f):
    lam = C0 / _positivo(f, "f")
    return 70 * lam / _positivo(D, "D") * sp.pi / 180


@antena(
    "Diretividade (dBi) aproximada a partir das larguras de feixe de meia potência nos dois planos",
    "D0 ≈ 41253/(Θ1°·Θ2°)  (Kraus)",
    "dkraus(30°, 30°)",
    f"{_BALANIS}, seç. 2.7",
    angulos=(0, 1),
    por_elemento=True,
)
def dkraus(theta1, theta2):
    t1, t2 = _s(theta1) * 180 / sp.pi, _s(theta2) * 180 / sp.pi
    return _db(sp.Integer(41253) / (t1 * t2))


@antena(
    "Distância de campo distante (Fraunhofer), em m, para antena de maior dimensão D (m) em f (Hz)",
    "R = 2D²/λ",
    "farfield(1.2, 12e9)",
    f"{_BALANIS}, seç. 2.2",
    por_elemento=True,
)
def farfield(D, f):
    return 2 * _positivo(D, "D") ** 2 * _positivo(f, "f") / C0


@antena(
    "Perda por descasamento de polarização (dB) entre polarizações lineares a ψ uma da outra",
    "PLF = cos²ψ → perda = −10·log10(cos²ψ)",
    "plf(45°)",
    f"{_BALANIS}, seç. 2.12",
    angulos=(0,),
    por_elemento=True,
)
def plf(psi):
    return -_db(sp.cos(_s(psi)) ** 2)


# ---------------------------------------------------------------- arranjos


def _psi(d, beta, theta):
    return 2 * sp.pi * _s(d) * sp.cos(_s(theta)) + _s(beta)


@arranjo(
    "Fator de arranjo normalizado do arranjo linear uniforme: N elementos, espaçamento d (em λ), "
    "defasagem β entre elementos, direção θ (a partir do eixo do arranjo)",
    "|AF| = |sin(Nψ/2)/(N·sin(ψ/2))|, ψ = 2π·d·cosθ + β",
    "af(8, 0.5, 0, pi/2)",
    f"{_BALANIS}, seç. 6.3",
    angulos=(2, 3),
)
def af(N, d, beta, theta):
    n = _inteiro(N, "N")
    psi = _psi(d, beta, theta)
    if psi.is_number:
        if abs(complex(sp.N(sp.sin(psi / 2)))) < 1e-14:
            return sp.Integer(1)
    return sp.Abs(sp.sin(n * psi / 2) / (n * sp.sin(psi / 2)))


@arranjo(
    "Fator de arranjo do arranjo linear com pesos w = {w1, w2, …} (podem ser complexos), "
    "espaçamento d (em λ), defasagem β, direção θ; normalizado por Σ|wn|",
    "|AF| = |Σ wn·e^{j(n−1)ψ}|/Σ|wn|, ψ = 2π·d·cosθ + β",
    "afw(binomw(5), 0.5, 0, pi/2)",
    f"{_BALANIS}, seç. 6.8",
    angulos=(2, 3),
)
def afw(w, d, beta, theta):
    if not isinstance(w, Lista) or len(w) == 0:
        raise ValueError("w deve ser uma lista de pesos, ex.: {1, 2, 1}")
    norma = sum(sp.Abs(x) for x in w.args)
    if norma == 0:
        raise ValueError("os pesos não podem ser todos nulos")
    psi = _psi(d, beta, theta)
    soma = sum(x * sp.exp(sp.I * k * psi) for k, x in enumerate(w.args))
    if soma.is_number:  # numérico: módulo sem resíduo imaginário de arredondamento
        re_, im_ = sp.N(soma, 30).as_real_imag()
        return sp.sqrt(re_**2 + im_**2) / norma
    return sp.Abs(soma) / norma


@arranjo(
    "Pesos binomiais para N elementos (sem lóbulos secundários para d ≤ λ/2)",
    "wn = C(N−1, n), n = 0…N−1",
    "binomw(5)",
    f"{_BALANIS}, seç. 6.8.2",
)
def binomw(N):
    n = _inteiro(N, "N")
    return Lista(*[sp.binomial(n - 1, k) for k in range(n)])


def _pesos_chebyshev(n: int, r_db: float) -> np.ndarray:
    """Pesos de Dolph-Chebyshev (borda = 1) amostrando o padrão T_{N−1}(x0·cos(ψ/2))."""
    if n == 1:
        return np.ones(1)
    r = 10 ** (r_db / 20)
    x0 = np.cosh(np.arccosh(r) / (n - 1))
    m = 2 * n  # amostras de φ = ψ/2; as frequências 2m vão de −(N−1) a N−1
    phi = 2 * np.pi * np.arange(m) / m
    coef = np.zeros(n)
    coef[-1] = 1
    padrao = np.polynomial.chebyshev.chebval(x0 * np.cos(phi), np.r_[np.zeros(n - 1), 1.0])
    pos = np.arange(n) - (n - 1) / 2
    pesos = (padrao[None, :] * np.exp(-2j * pos[:, None] * phi[None, :])).sum(axis=1).real / m
    return pesos / pesos[0]


@arranjo(
    "Pesos de Dolph-Chebyshev para N elementos com lóbulos secundários R dB abaixo do principal "
    "(normalizados com os elementos da borda = 1)",
    "AF(ψ) = T_{N−1}(x0·cos(ψ/2)), x0 = cosh(arccosh(R)/(N−1)), R = 10^(R_dB/20)",
    "chebw(10, 26)",
    f"{_BALANIS}, seç. 6.8.3",
)
def chebw(N, r_db):
    n = _inteiro(N, "N")
    r = _numero(r_db)
    if r is None or r <= 0:
        raise ValueError("R deve ser um número positivo (dB)")
    return Lista(*[sp.Float(float(p), 15) for p in _pesos_chebyshev(n, r)])


@arranjo(
    "Defasagem progressiva β que aponta o feixe do arranjo (espaçamento d em λ) para θ0",
    "β = −2π·d·cosθ0",
    "scanbeta(0.5, 60°)",
    f"{_BALANIS}, seç. 6.3.3",
    angulos=(1,),
    retorna_angulo=True,
    por_elemento=True,
)
def scanbeta(d, theta0):
    return -2 * sp.pi * _s(d) * sp.cos(_s(theta0))


@arranjo(
    "Maior espaçamento (em λ) sem lóbulos de grade com o feixe apontado para θ0",
    "d_max = 1/(1 + |cosθ0|)",
    "gratingd(60°)",
    f"{_BALANIS}, seç. 6.3",
    angulos=(0,),
    por_elemento=True,
)
def gratingd(theta0):
    return 1 / (1 + sp.Abs(sp.cos(_s(theta0))))


@arranjo(
    "Diretividade (dBi) exata do arranjo linear uniforme de N elementos isotrópicos, "
    "espaçamento d (em λ) e defasagem β (feixe dentro da região visível)",
    "D0 = N²/[N + 2·Σ_{m=1}^{N−1} (N−m)·sin(m·kd)/(m·kd)·cos(m·β)]",
    "arrayd(10, 0.5)",
    f"{_BALANIS}, seç. 6.4",
    sintaxe="arrayd(N, d, [β=0])",
    angulos=(2,),
)
def arrayd(N, d, beta=0):
    n = _inteiro(N, "N")
    kd = 2 * sp.pi * _positivo(d, "d")
    beta = _s(beta)
    soma = sum((n - m) * sp.sin(m * kd) / (m * kd) * sp.cos(m * beta) for m in range(1, n))
    return _db(sp.Integer(n) ** 2 / (n + 2 * soma))


@arranjo(
    "Largura de feixe de meia potência do arranjo uniforme broadside (N elementos, d em λ)",
    "Θh ≈ 2·[π/2 − arccos(1,391/(π·N·d))]",
    "arrayhpbw(10, 0.5)",
    f"{_BALANIS}, seç. 6.4 (tabela 6.1)",
    retorna_angulo=True,
)
def arrayhpbw(N, d):
    n = _inteiro(N, "N")
    x = sp.Float("1.391", 15) / (sp.pi * n * _positivo(d, "d"))
    if x.is_number and x > 1:
        raise ValueError("arranjo pequeno demais para a aproximação (N·d muito pequeno)")
    return 2 * (sp.pi / 2 - sp.acos(x))
