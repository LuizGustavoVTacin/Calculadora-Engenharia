"""Conversões de RF: potência, tensão, ganho, reflexão, frequência e materiais.

As funções devolvem expressões SymPy: o resultado fica exato quando possível
(ex.: dbm2w(30) = 1) e a interface mostra também o valor aproximado.
Unidades: SI (W, V, Ω, Hz, m, S/m), salvo indicação (dBm, dB, dBi…).
"""

from __future__ import annotations

import sympy as sp

from calceng.constantes import C0, ETA0, MU0
from calceng.registro import funcao

_s = sp.sympify


def _log10(x):
    return sp.log(x, 10)


def rf(descricao: str, formula: str, exemplo: str, **kw):
    """Atalho: função da categoria RF, aplicada elemento a elemento em listas."""
    return funcao("RF", descricao, formula, exemplo=exemplo, por_elemento=True, **kw)


# ---------------------------------------------------------------- potência


@rf("Potência em dBm → watts", "P_W = 10^((P_dBm − 30)/10)", "dbm2w(30)")
def dbm2w(p_dbm):
    return sp.Integer(10) ** ((_s(p_dbm) - 30) / sp.Integer(10))


@rf("Potência em watts → dBm", "P_dBm = 10·log10(P_W) + 30", "w2dbm({0.001, 1, 10})")
def w2dbm(p_w):
    return 10 * _log10(_s(p_w)) + 30


@rf("Potência em dBW → watts", "P_W = 10^(P_dBW/10)", "dbw2w(10)")
def dbw2w(p_dbw):
    return sp.Integer(10) ** (_s(p_dbw) / sp.Integer(10))


@rf("Potência em watts → dBW", "P_dBW = 10·log10(P_W)", "w2dbw(100)")
def w2dbw(p_w):
    return 10 * _log10(_s(p_w))


@rf("Razão de potência em dB → linear", "G = 10^(G_dB/10)", "db2lin(3)")
def db2lin(g_db):
    return sp.Integer(10) ** (_s(g_db) / sp.Integer(10))


@rf("Razão de potência linear → dB", "G_dB = 10·log10(G)", "lin2db(2)")
def lin2db(g):
    return 10 * _log10(_s(g))


@rf("Razão de tensão (ou corrente) em dB → linear", "r = 10^(dB/20)", "db2vratio(6)")
def db2vratio(g_db):
    return sp.Integer(10) ** (_s(g_db) / sp.Integer(20))


@rf("Razão de tensão (ou corrente) linear → dB", "dB = 20·log10(r)", "vratio2db(2)")
def vratio2db(r):
    return 20 * _log10(_s(r))


@rf("Nepers → dB", "dB = Np·20/ln(10) ≈ 8,686·Np", "np2db(1)")
def np2db(n):
    return _s(n) * 20 / sp.log(10)


@rf("dB → nepers", "Np = dB·ln(10)/20", "db2np(8.686)")
def db2np(d):
    return _s(d) * sp.log(10) / 20


# ---------------------------------------------------------------- tensão


@rf(
    "Tensão RMS (V) → potência em dBm sobre a impedância Z",
    "P_dBm = 10·log10(V²/Z / 1 mW)",
    "v2dbm(0.2236, 50)",
)
def v2dbm(v_rms, z=50):
    return 10 * _log10(_s(v_rms) ** 2 / _s(z) * 1000)


@rf(
    "Potência em dBm → tensão RMS (V) sobre a impedância Z",
    "V = √(Z·10^((P_dBm − 30)/10))",
    "dbm2v(0, 50)",
)
def dbm2v(p_dbm, z=50):
    return sp.sqrt(_s(z) * dbm2w(p_dbm))


@rf(
    "dBµV → dBm sobre a impedância Z (50 Ω: dBm = dBµV − 107)",
    "P_dBm = dBµV − 90 − 10·log10(Z)",
    "dbuv2dbm(107)",
)
def dbuv2dbm(v_dbuv, z=50):
    return _s(v_dbuv) - 90 - 10 * _log10(_s(z))


@rf(
    "dBm → dBµV sobre a impedância Z (50 Ω: dBµV = dBm + 107)",
    "dBµV = P_dBm + 90 + 10·log10(Z)",
    "dbm2dbuv(-60)",
)
def dbm2dbuv(p_dbm, z=50):
    return _s(p_dbm) + 90 + 10 * _log10(_s(z))


# ---------------------------------------------------------------- ganho


@rf("Ganho dBi → dBd (dipolo de meia onda = 2,15 dBi)", "G_dBd = G_dBi − 2,15", "dbi2dbd(5.15)")
def dbi2dbd(g):
    return _s(g) - sp.Rational(215, 100)


@rf("Ganho dBd → dBi (dipolo de meia onda = 2,15 dBi)", "G_dBi = G_dBd + 2,15", "dbd2dbi(3)")
def dbd2dbi(g):
    return _s(g) + sp.Rational(215, 100)


# ---------------------------------------------------------------- reflexão


@rf("VSWR → |Γ| (módulo do coeficiente de reflexão)", "|Γ| = (S − 1)/(S + 1)", "vswr2gamma(2)")
def vswr2gamma(s):
    s = _s(s)
    if s.is_number and s < 1:
        raise ValueError("VSWR deve ser ≥ 1")
    return (s - 1) / (s + 1)


@rf("|Γ| → VSWR", "S = (1 + |Γ|)/(1 − |Γ|)", "gamma2vswr(1/3)")
def gamma2vswr(g):
    g = sp.Abs(_s(g))
    if g.is_number and g >= 1:
        raise ValueError("|Γ| deve ser < 1")
    return (1 + g) / (1 - g)


@rf("|Γ| → perda de retorno (dB)", "RL = −20·log10|Γ|", "gamma2rl(0.1)")
def gamma2rl(g):
    return -20 * _log10(sp.Abs(_s(g)))


@rf("Perda de retorno (dB) → |Γ|", "|Γ| = 10^(−RL/20)", "rl2gamma(20)")
def rl2gamma(rl):
    return sp.Integer(10) ** (-_s(rl) / 20)


@rf("VSWR → perda de retorno (dB)", "RL = −20·log10((S − 1)/(S + 1))", "vswr2rl(1.5)")
def vswr2rl(s):
    return gamma2rl(vswr2gamma(s))


@rf("Perda de retorno (dB) → VSWR", "S = (1 + 10^(−RL/20))/(1 − 10^(−RL/20))", "rl2vswr(14)")
def rl2vswr(rl):
    return gamma2vswr(rl2gamma(rl))


@rf(
    "Perda por descasamento (dB) a partir de |Γ|",
    "ML = −10·log10(1 − |Γ|²)",
    "mismatch(vswr2gamma(2))",
)
def mismatch(g):
    return -10 * _log10(1 - sp.Abs(_s(g)) ** 2)


@rf(
    "Coeficiente de reflexão (complexo) da carga ZL numa linha Z0",
    "Γ = (ZL − Z0)/(ZL + Z0)",
    "zl2gamma(100 - 50i, 50)",
)
def zl2gamma(zl, z0=50):
    zl, z0 = _s(zl), _s(z0)
    return (zl - z0) / (zl + z0)


@rf("Impedância a partir do coeficiente de reflexão", "Z = Z0·(1 + Γ)/(1 − Γ)", "gamma2zl(1/3, 50)")
def gamma2zl(g, z0=50):
    g = _s(g)
    return _s(z0) * (1 + g) / (1 - g)


# ---------------------------------------------------------------- frequência e meio


@rf(
    "Comprimento de onda (m) para a frequência f (Hz) num meio de permissividade relativa εr",
    "λ = c0 / (f·√εr)",
    "wavelength(2.4e9, 4.4)",
)
def wavelength(f, er=1):
    return C0 / (_s(f) * sp.sqrt(_s(er)))


@rf("Frequência (Hz) para o comprimento de onda λ (m)", "f = c0 / (λ·√εr)", "freq(0.125)")
def freq(lam, er=1):
    return C0 / (_s(lam) * sp.sqrt(_s(er)))


@rf("Número de onda β = 2π/λ (rad/m)", "β = 2π·f·√εr / c0", "wavenumber(1e9)")
def wavenumber(f, er=1):
    return 2 * sp.pi / wavelength(f, er)


@rf(
    "Profundidade pelicular (m) de um condutor: f em Hz, σ em S/m",
    "δ = 1/√(π·f·μ0·μr·σ)",
    "skindepth(1e9, 5.8e7)",
)
def skindepth(f, sigma, mur=1):
    return 1 / sp.sqrt(sp.pi * _s(f) * MU0 * _s(mur) * _s(sigma))


@rf(
    "Resistência superficial (Ω) de um condutor",
    "Rs = √(π·f·μ0·μr/σ)",
    "rsurface(1e9, 5.8e7)",
)
def rsurface(f, sigma, mur=1):
    return sp.sqrt(sp.pi * _s(f) * MU0 * _s(mur) / _s(sigma))


@rf("Impedância intrínseca do meio (Ω)", "η = η0·√(μr/εr)", "eta(4)")
def eta(er=1, mur=1):
    return ETA0 * sp.sqrt(_s(mur) / _s(er))
