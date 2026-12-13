"""Enlace e propagação: perda no espaço livre, Friis, EIRP, Fresnel, horizonte,
dois raios, Okumura-Hata e COST-231 Hata, densidade de potência e campo.

Distâncias em metros e frequências em Hz, salvo nos modelos empíricos (Hata),
que seguem as unidades originais: f em MHz, alturas em m, d em km.
"""

from __future__ import annotations

import sympy as sp

from calceng.constantes import C0, ETA0, R_TERRA
from calceng.registro import funcao

_s = sp.sympify
_K_TERRA = sp.Rational(4, 3)  # fator de Terra efetiva padrão


def _log10(x):
    return sp.log(x, 10)


def enlace(descricao: str, formula: str, exemplo: str, **kw):
    return funcao("Enlace", descricao, formula, exemplo=exemplo, por_elemento=True, **kw)


@enlace(
    "Perda no espaço livre (dB): d em m, f em Hz", "FSPL = 20·log10(4π·d·f/c0)", "fspl(1000, 2.4e9)"
)
def fspl(d, f):
    return 20 * _log10(4 * sp.pi * _s(d) * _s(f) / C0)


@enlace(
    "Potência recebida (dBm) pela equação de Friis",
    "Pr = Pt + Gt + Gr − 20·log10(4π·d·f/c0)",
    "friis(20, 12, 3, 1000, 2.4e9)",
)
def friis(pt_dbm, gt_dbi, gr_dbi, d, f):
    return _s(pt_dbm) + _s(gt_dbi) + _s(gr_dbi) - fspl(d, f)


@enlace(
    "EIRP (dBm ou dBW, como Pt) com perdas de cabo/conectores",
    "EIRP = Pt + Gt − L",
    "eirp(30, 15, 2)",
)
def eirp(pt, gt, perdas=0):
    return _s(pt) + _s(gt) - _s(perdas)


@enlace(
    "Raio da n-ésima zona de Fresnel (m) num ponto a d1 e d2 metros das antenas",
    "rn = √(n·λ·d1·d2/(d1 + d2)), λ = c0/f",
    "fresnel(1, 5000, 5000, 2.4e9)",
)
def fresnel(n, d1, d2, f):
    d1, d2 = _s(d1), _s(d2)
    return sp.sqrt(_s(n) * C0 / _s(f) * d1 * d2 / (d1 + d2))


@enlace(
    "Distância ao horizonte de rádio (m) para antena a h metros; k = fator de Terra efetiva",
    "d = √(2·k·R·h), R = 6371 km",
    "horizon(30)",
    sintaxe="horizon(h, [k=4/3])",
)
def horizon(h, k=None):
    k = _K_TERRA if k is None else _s(k)
    return sp.sqrt(2 * k * R_TERRA * _s(h))


@enlace(
    "Alcance em visada entre duas antenas de alturas h1 e h2 (m)",
    "d = √(2kR·h1) + √(2kR·h2)",
    "horizon2(30, 10)",
    sintaxe="horizon2(h1, h2, [k=4/3])",
)
def horizon2(h1, h2, k=None):
    return horizon(h1, k) + horizon(h2, k)


@enlace(
    "Potência recebida (dBm) no modelo de dois raios (Terra plana, d ≫ alturas)",
    "Pr = Pt + Gt + Gr + 20·log10(ht·hr) − 40·log10(d)",
    "tworay(30, 0, 0, 30, 1.5, 5000)",
)
def tworay(pt_dbm, gt_dbi, gr_dbi, ht, hr, d):
    return _s(pt_dbm) + _s(gt_dbi) + _s(gr_dbi) + 20 * _log10(_s(ht) * _s(hr)) - 40 * _log10(_s(d))


def _a_hm(f, hm, cidade_grande):
    lf = _log10(f)
    if not cidade_grande:
        return (sp.Rational("1.1") * lf - sp.Rational("0.7")) * hm - (
            sp.Rational("1.56") * lf - sp.Rational("0.8")
        )
    if sp.N(f) < 300:
        return sp.Rational("8.29") * _log10(sp.Rational("1.54") * hm) ** 2 - sp.Rational("1.1")
    return sp.Rational("3.2") * _log10(sp.Rational("11.75") * hm) ** 2 - sp.Rational("4.97")


@enlace(
    "Perda de propagação Okumura-Hata (dB). f: 150–1500 MHz, hb: 30–200 m, hm: 1–10 m, "
    "d: 1–20 km. ambiente: 0 = urbano (cidade média), 1 = urbano (cidade grande), "
    "2 = suburbano, 3 = aberto/rural",
    "L = 69,55 + 26,16·log f − 13,82·log hb − a(hm) + (44,9 − 6,55·log hb)·log d",
    "hata(900, 30, 1.5, 1)",
    referencia="Hata (1980), IEEE Trans. Veh. Technol. 29(3)",
)
def hata(f_mhz, hb, hm, d_km, ambiente=0):
    f, hb, hm, d = _s(f_mhz), _s(hb), _s(hm), _s(d_km)
    amb = int(_s(ambiente))
    if amb not in (0, 1, 2, 3):
        raise ValueError("ambiente: 0 urbano, 1 cidade grande, 2 suburbano, 3 aberto")
    lf = _log10(f)
    urbano = (
        sp.Rational("69.55") + sp.Rational("26.16") * lf - sp.Rational("13.82") * _log10(hb)
        - _a_hm(f, hm, amb == 1)
        + (sp.Rational("44.9") - sp.Rational("6.55") * _log10(hb)) * _log10(d)
    )  # fmt: skip
    if amb == 2:
        return urbano - 2 * _log10(f / 28) ** 2 - sp.Rational("5.4")
    if amb == 3:
        return (
            urbano - sp.Rational("4.78") * lf**2 + sp.Rational("18.33") * lf - sp.Rational("40.94")
        )
    return urbano


@enlace(
    "Perda de propagação COST-231 Hata (dB). f: 1500–2000 MHz, hb: 30–200 m, hm: 1–10 m, "
    "d: 1–20 km. metropole = 1 soma 3 dB (centros metropolitanos)",
    "L = 46,3 + 33,9·log f − 13,82·log hb − a(hm) + (44,9 − 6,55·log hb)·log d + Cm",
    "cost231(1800, 30, 1.5, 1)",
    referencia="COST Action 231, Final Report (1999), cap. 4",
)
def cost231(f_mhz, hb, hm, d_km, metropole=0):
    f, hb, hm, d = _s(f_mhz), _s(hb), _s(hm), _s(d_km)
    cm = 3 if int(_s(metropole)) else 0
    return (
        sp.Rational("46.3") + sp.Rational("33.9") * _log10(f) - sp.Rational("13.82") * _log10(hb)
        - _a_hm(f, hm, False)
        + (sp.Rational("44.9") - sp.Rational("6.55") * _log10(hb)) * _log10(d) + cm
    )  # fmt: skip


@enlace(
    "Densidade de potência (W/m²) a d metros de uma fonte com EIRP em watts",
    "S = EIRP/(4π·d²)",
    "pdensity(100, 10)",
)
def pdensity(eirp_w, d):
    return _s(eirp_w) / (4 * sp.pi * _s(d) ** 2)


@enlace(
    "Campo elétrico RMS (V/m) a partir da densidade de potência (campo distante)",
    "E = √(η0·S)",
    "efield(1)",
)
def efield(s):
    return sp.sqrt(ETA0 * _s(s))
