"""Enlace e propagação: perda no espaço livre, Friis, EIRP, Fresnel, horizonte,
dois raios, Okumura-Hata e COST-231 Hata, chuva (ITU-R P.838), densidade de potência e campo.

Distâncias em metros e frequências em Hz, salvo nos modelos empíricos (Hata, chuva),
que seguem as unidades originais: f em MHz (GHz na chuva), alturas em m, d em km.
"""

from __future__ import annotations

import math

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


def _positivos(**valores) -> None:
    for nome, v in valores.items():
        if v.is_number and not (v.is_real and v > 0):
            raise ValueError(f"{nome} deve ser um número positivo")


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
    aproximada=True,
)
def hata(f_mhz, hb, hm, d_km, ambiente=0):
    f, hb, hm, d = _s(f_mhz), _s(hb), _s(hm), _s(d_km)
    _positivos(f=f, hb=hb, hm=hm, d=d)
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
    aproximada=True,
)
def cost231(f_mhz, hb, hm, d_km, metropole=0):
    f, hb, hm, d = _s(f_mhz), _s(hb), _s(hm), _s(d_km)
    _positivos(f=f, hb=hb, hm=hm, d=d)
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


# ---------------------------------------------------------------- chuva (ITU-R P.838-3)

# Coeficientes das Tabelas 1 a 4 da Recomendação ITU-R P.838-3 (03/2005): (aj, bj, cj) de cada
# parcela gaussiana em log10(f), depois a inclinação m e a constante c.
_P838 = {
    "kh": (
        ((-5.33980, -0.10008, 1.13098), (-0.35351, 1.26970, 0.45400),
         (-0.23789, 0.86036, 0.15354), (-0.94158, 0.64552, 0.16817)),
        -0.18961, 0.71147,
    ),
    "kv": (
        ((-3.80595, 0.56934, 0.81061), (-3.44965, -0.22911, 0.51059),
         (-0.39902, 0.73042, 0.11899), (0.50167, 1.07319, 0.27195)),
        -0.16398, 0.63297,
    ),
    "ah": (
        ((-0.14318, 1.82442, -0.55187), (0.29591, 0.77564, 0.19822), (0.32177, 0.63773, 0.13164),
         (-5.37610, -0.96230, 1.47828), (16.1721, -3.29980, 3.43990)),
        0.67849, -1.95537,
    ),
    "av": (
        ((-0.07771, 2.33840, -0.76284), (0.56727, 0.95545, 0.54039), (-0.20238, 1.14520, 0.26809),
         (-48.2991, 0.791669, 0.116226), (48.5833, 0.791459, 0.116479)),
        -0.053739, 0.83433,
    ),
}  # fmt: skip


def _p838_curva(qual: str, f_ghz: float) -> float:
    parcelas, m, c = _P838[qual]
    lf = math.log10(f_ghz)
    return sum(a * math.exp(-(((lf - b) / cj) ** 2)) for a, b, cj in parcelas) + m * lf + c


def _real(x, nome: str) -> float:
    x = _s(x)
    if not x.is_number or not x.is_real:
        raise ValueError(f"{nome}: precisa de um valor numérico real")
    return float(x)


def _p838(f_ghz, tau, el) -> tuple[float, float]:
    """(k, α) para a frequência (GHz), a inclinação da polarização τ e a elevação θ (rad)."""
    f = _real(f_ghz, "f")
    if not 1 <= f <= 1000:
        raise ValueError("a P.838 vale de 1 a 1000 GHz (f em GHz)")
    kh, kv = 10 ** _p838_curva("kh", f), 10 ** _p838_curva("kv", f)
    ah, av = _p838_curva("ah", f), _p838_curva("av", f)
    g = math.cos(_real(el, "elevação")) ** 2 * math.cos(2 * _real(tau, "τ"))
    k = (kh + kv + (kh - kv) * g) / 2
    return k, (kh * ah + kv * av + (kh * ah - kv * av) * g) / (2 * k)


_REF_P838 = "Recomendação ITU-R P.838-3 (2005)"
_TXT_P838 = (
    "f em GHz (1–1000). τ = inclinação da polarização (0 = horizontal, 90° = vertical, "
    "45° = circular); θ = elevação do percurso"
)


@enlace(
    f"Coeficiente k da atenuação específica por chuva. {_TXT_P838}",
    "k = [kH + kV + (kH − kV)·cos²θ·cos 2τ]/2",
    "raink(10)",
    referencia=_REF_P838,
    sintaxe="raink(f_ghz, [τ=0], [θ=0])",
    angulos=(1, 2),
)
def raink(f_ghz, tau=0, el=0):
    return sp.Float(_p838(f_ghz, tau, el)[0])


@enlace(
    f"Expoente α da atenuação específica por chuva. {_TXT_P838}",
    "α = [kH·αH + kV·αV + (kH·αH − kV·αV)·cos²θ·cos 2τ]/(2k)",
    "rainalpha(10)",
    referencia=_REF_P838,
    sintaxe="rainalpha(f_ghz, [τ=0], [θ=0])",
    angulos=(1, 2),
)
def rainalpha(f_ghz, tau=0, el=0):
    return sp.Float(_p838(f_ghz, tau, el)[1])


@enlace(
    f"Atenuação específica por chuva (dB/km) para a taxa de chuva R em mm/h. {_TXT_P838}",
    "γR = k·R^α",
    "rainatt(50, 12)",
    referencia=_REF_P838,
    sintaxe="rainatt(R, f_ghz, [τ=0], [θ=0])",
    angulos=(2, 3),
)
def rainatt(r_mmh, f_ghz, tau=0, el=0):
    k, alfa = _p838(f_ghz, tau, el)
    r = _s(r_mmh)
    if r.is_number:
        if _real(r, "R") < 0:
            raise ValueError("a taxa de chuva R não pode ser negativa")
        return sp.Float(k * float(r) ** alfa) if r != 0 else sp.Integer(0)
    return sp.Float(k) * r ** sp.Float(alfa)
