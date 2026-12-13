"""Conversões básicas de RF.

As funções devolvem expressões SymPy: o resultado fica exato quando possível
(ex.: dbm2w(30) = 1) e a interface mostra também o valor aproximado.
"""

from __future__ import annotations

import sympy as sp

from calceng.registro import funcao

C0 = sp.Integer(299_792_458)  # velocidade da luz no vácuo, m/s (exata, SI 2019)


def _log10(x):
    return sp.log(x, 10)


@funcao(
    "RF",
    "Potência em dBm → watts",
    "P_W = 10^((P_dBm − 30)/10)",
)
def dbm2w(p_dbm):
    return sp.Integer(10) ** ((sp.sympify(p_dbm) - 30) / sp.Integer(10))


@funcao(
    "RF",
    "Potência em watts → dBm",
    "P_dBm = 10·log10(P_W) + 30",
)
def w2dbm(p_w):
    return 10 * _log10(sp.sympify(p_w)) + 30


@funcao("RF", "Razão de potência em dB → linear", "G = 10^(G_dB/10)")
def db2lin(g_db):
    return sp.Integer(10) ** (sp.sympify(g_db) / sp.Integer(10))


@funcao("RF", "Razão de potência linear → dB", "G_dB = 10·log10(G)")
def lin2db(g):
    return 10 * _log10(sp.sympify(g))


@funcao(
    "RF",
    "Comprimento de onda (m) para a frequência f (Hz) num meio de permissividade relativa εr",
    "λ = c0 / (f·√εr)",
)
def wavelength(f, er=1):
    return C0 / (sp.sympify(f) * sp.sqrt(sp.sympify(er)))
