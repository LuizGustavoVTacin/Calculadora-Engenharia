"""Constantes físicas disponíveis nas expressões (valores exatos quando definidos pelo SI 2019)."""

from __future__ import annotations

import sympy as sp

# nome: (valor, descrição, unidade)
CONSTANTES: dict[str, tuple[sp.Expr, str, str]] = {
    "c0": (sp.Integer(299_792_458), "Velocidade da luz no vácuo (exata, SI)", "m/s"),
    "mu0": (
        4 * sp.pi / 10**7,
        "Permeabilidade do vácuo (valor clássico 4π·10⁻⁷; difere do CODATA em ~5·10⁻¹⁰)",
        "H/m",
    ),
    "kB": (sp.Rational("1.380649e-23"), "Constante de Boltzmann (exata, SI)", "J/K"),
    "qe": (sp.Rational("1.602176634e-19"), "Carga elementar (exata, SI)", "C"),
    "T0": (sp.Integer(290), "Temperatura de referência para ruído (IEEE)", "K"),
    "Rearth": (sp.Integer(6_371_000), "Raio médio da Terra", "m"),
}
CONSTANTES["eps0"] = (
    1 / (CONSTANTES["mu0"][0] * CONSTANTES["c0"][0] ** 2),
    "Permissividade do vácuo, 1/(μ0·c0²)",
    "F/m",
)
CONSTANTES["eta0"] = (
    CONSTANTES["mu0"][0] * CONSTANTES["c0"][0],
    "Impedância intrínseca do vácuo, μ0·c0 ≈ 376,73",
    "Ω",
)


def valor(nome: str) -> sp.Expr:
    return CONSTANTES[nome][0]


C0 = valor("c0")
MU0 = valor("mu0")
EPS0 = valor("eps0")
ETA0 = valor("eta0")
KB = valor("kB")
T0 = valor("T0")
R_TERRA = valor("Rearth")
