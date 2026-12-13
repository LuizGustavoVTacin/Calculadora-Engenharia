"""Ruído e desempenho: kTB, figura de ruído, temperatura de ruído, Friis em
cascata, sensibilidade, G/T, Eb/N0 e capacidade de Shannon."""

from __future__ import annotations

import sympy as sp

from calceng.constantes import KB, T0
from calceng.lista import Lista
from calceng.registro import funcao

_s = sp.sympify


def _log10(x):
    return sp.log(x, 10)


def ruido(descricao: str, formula: str, exemplo: str, por_elemento=True, **kw):
    return funcao("Ruído", descricao, formula, exemplo=exemplo, por_elemento=por_elemento, **kw)


@ruido(
    "Potência de ruído térmico (dBm) na banda B (Hz) e temperatura T (K)",
    "N = 10·log10(k·T·B / 1 mW)",
    "ktb(1e6)",
)
def ktb(b, t=T0):
    return 10 * _log10(KB * _s(t) * _s(b) * 1000)


@ruido(
    "Figura de ruído (dB) → temperatura de ruído equivalente (K)",
    "Te = T0·(10^(NF/10) − 1)",
    "nf2t(3)",
)
def nf2t(nf_db, t0=T0):
    return _s(t0) * (sp.Integer(10) ** (_s(nf_db) / 10) - 1)


@ruido("Temperatura de ruído (K) → figura de ruído (dB)", "NF = 10·log10(1 + Te/T0)", "t2nf(290)")
def t2nf(te, t0=T0):
    return 10 * _log10(1 + _s(te) / _s(t0))


def _listas(nfs, gs, nome):
    if not isinstance(nfs, Lista) or not isinstance(gs, Lista):
        raise ValueError(f"{nome} espera duas listas: {{NF1, NF2, …}}, {{G1, G2, …}}")
    if len(gs) < len(nfs) - 1:
        raise ValueError(f"{nome}: faltam ganhos (precisa de pelo menos {len(nfs) - 1})")
    return list(nfs.args), list(gs.args)


@ruido(
    "Figura de ruído total (dB) de uma cascata (fórmula de Friis). Listas em dB, na ordem do sinal",
    "F = F1 + (F2 − 1)/G1 + (F3 − 1)/(G1·G2) + …",
    "friisnf({1, 10}, {20, 0})",
    por_elemento=False,
)
def friisnf(nfs_db, gs_db):
    nfs, gs = _listas(nfs_db, gs_db, "friisnf")
    total, ganho = sp.Integer(0), sp.Integer(1)
    for k, nf in enumerate(nfs):
        f = sp.Integer(10) ** (_s(nf) / 10)
        total += f if k == 0 else (f - 1) / ganho
        ganho *= sp.Integer(10) ** (_s(gs[k]) / 10) if k < len(gs) else 1
    return 10 * _log10(total)


@ruido(
    "Temperatura de ruído total (K) de uma cascata. Temperaturas em K, ganhos em dB",
    "Te = T1 + T2/G1 + T3/(G1·G2) + …",
    "friiste({35, 600}, {20, 0})",
    por_elemento=False,
)
def friiste(ts, gs_db):
    lista_t, gs = _listas(ts, gs_db, "friiste")
    total, ganho = sp.Integer(0), sp.Integer(1)
    for k, t in enumerate(lista_t):
        total += _s(t) / ganho
        ganho *= sp.Integer(10) ** (_s(gs[k]) / 10) if k < len(gs) else 1
    return total


@ruido(
    "Sensibilidade do receptor (dBm): banda B em Hz, NF e SNR mínima em dB",
    "S = 10·log10(k·T0·B/1 mW) + NF + SNRmin",
    "sensitivity(5, 1e6, 10)",
)
def sensitivity(nf_db, b, snr_db, t=T0):
    return ktb(b, t) + _s(nf_db) + _s(snr_db)


@ruido("Figura de mérito G/T (dB/K)", "G/T = G − 10·log10(Tsys)", "gt(40, 150)")
def gt(g_dbi, tsys):
    return _s(g_dbi) - 10 * _log10(_s(tsys))


@ruido(
    "SNR (dB) → Eb/N0 (dB) para banda B e taxa Rb",
    "Eb/N0 = SNR + 10·log10(B/Rb)",
    "ebn0(10, 1e6, 2e6)",
)
def ebn0(snr_db, b, rb):
    return _s(snr_db) + 10 * _log10(_s(b) / _s(rb))


@ruido(
    "Eb/N0 (dB) → SNR (dB) para banda B e taxa Rb",
    "SNR = Eb/N0 − 10·log10(B/Rb)",
    "ebn02snr(7, 1e6, 2e6)",
)
def ebn02snr(ebn0_db, b, rb):
    return _s(ebn0_db) - 10 * _log10(_s(b) / _s(rb))


@ruido(
    "Capacidade de Shannon (bit/s) para banda B (Hz) e SNR em dB",
    "C = B·log2(1 + 10^(SNR/10))",
    "shannon(1e6, 20)",
)
def shannon(b, snr_db):
    return _s(b) * sp.log(1 + sp.Integer(10) ** (_s(snr_db) / 10), 2)
