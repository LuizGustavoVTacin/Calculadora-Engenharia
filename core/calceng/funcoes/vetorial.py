"""Cálculo vetorial em coordenadas cartesianas, cilíndricas (ρ, φ, z) e esféricas (r, θ, φ):
gradiente, divergente, rotacional e laplaciano; jacobiano e conversões de coordenadas.

As variáveis são passadas como vetor: grad(x^2*y, [x, y, z]). Campos vetoriais também:
divergence([x, y, z], [x, y, z]). Nas esféricas, θ é o ângulo polar (a partir de z).
Use a unidade de ângulo RAD com as fórmulas em θ e φ (os fatores de escala usam radianos).
"""

from __future__ import annotations

import sympy as sp

from calceng.lista import Lista
from calceng.registro import funcao

_s = sp.sympify


def vetorial(descricao: str, formula: str, exemplo: str, **kw):
    return funcao("Cálculo vetorial", descricao, formula, exemplo=exemplo, **kw)


def _lista(v, nome: str) -> list:
    if isinstance(v, Lista):
        return list(v.args)
    if isinstance(v, sp.MatrixBase) and 1 in v.shape:
        return list(v)
    raise ValueError(f"{nome} deve ser um vetor, ex.: [x, y, z]")


def _variaveis(v, n: int | None = None) -> list[sp.Symbol]:
    vs = _lista(v, "as variáveis")
    if not all(isinstance(x, sp.Symbol) for x in vs):
        raise ValueError("as variáveis devem ser nomes sem valor definido, ex.: [x, y, z]")
    if n is not None and len(vs) != n:
        raise ValueError(f"use {n} variáveis")
    return vs


def _escala(sistema: str, u: list) -> list:
    if sistema == "cart":
        return [sp.Integer(1)] * len(u)
    if sistema == "cil":
        return [sp.Integer(1), u[0], sp.Integer(1)]
    return [sp.Integer(1), u[0], u[0] * sp.sin(u[1])]


def _grad(f, u, sistema):
    h = _escala(sistema, u)
    return sp.Matrix([sp.simplify(sp.diff(f, ui) / hi) for ui, hi in zip(u, h, strict=True)])


def _div(F, u, sistema):
    comp = _lista(F, "o campo")
    if len(comp) != len(u):
        raise ValueError("o campo e as variáveis devem ter o mesmo número de componentes")
    h = _escala(sistema, u)
    jac = sp.prod(h)
    return sp.simplify(
        sum(sp.diff(jac / hi * Fi, ui) for Fi, ui, hi in zip(comp, u, h, strict=True)) / jac
    )


def _rot(F, u, sistema):
    comp = _lista(F, "o campo")
    if len(comp) != 3 or len(u) != 3:
        raise ValueError("o rotacional precisa de campo e variáveis com 3 componentes")
    h = _escala(sistema, u)
    a = [hi * Fi for hi, Fi in zip(h, comp, strict=True)]
    c = [
        (sp.diff(a[2], u[1]) - sp.diff(a[1], u[2])) / (h[1] * h[2]),
        (sp.diff(a[0], u[2]) - sp.diff(a[2], u[0])) / (h[2] * h[0]),
        (sp.diff(a[1], u[0]) - sp.diff(a[0], u[1])) / (h[0] * h[1]),
    ]
    return sp.Matrix([sp.simplify(x) for x in c])


def _lap(f, u, sistema):
    h = _escala(sistema, u)
    jac = sp.prod(h)
    return sp.simplify(
        sum(sp.diff(jac / hi**2 * sp.diff(f, ui), ui) for ui, hi in zip(u, h, strict=True)) / jac
    )


_COORD = {"cart": "cartesianas", "cil": "cilíndricas (ρ, φ, z)", "sph": "esféricas (r, θ, φ)"}
_VARS = {"cart": "[x, y, z]", "cil": "[ρ, φ, z]", "sph": "[r, θ, φ]"}

# operador → (descrição, fórmula, argumento, implementação)
_OPERADORES = {
    "grad": (
        "Gradiente de f",
        "∇f = Σ (1/hi)·∂f/∂ui·êi",
        "f",
        lambda f, u, sis: _grad(_s(f), u, sis),
    ),
    "div": ("Divergente do campo F", "∇·F = (1/h1h2h3)·Σ ∂(Fi·h1h2h3/hi)/∂ui", "F", _div),
    "curl": ("Rotacional do campo F", "∇×F", "F", _rot),
    "lap": (
        "Laplaciano de f",
        "∇²f = (1/h1h2h3)·Σ ∂/∂ui(h1h2h3/hi²·∂f/∂ui)",
        "f",
        lambda f, u, sis: _lap(_s(f), u, sis),
    ),
}

# (sistema, operador) → (nome na calculadora, exemplo)
_VARIANTES = {
    ("cart", "grad"): ("grad", "grad(x^2*y, [x, y, z])"),
    ("cart", "div"): ("divergence", "divergence([x, y, z], [x, y, z])"),
    ("cart", "curl"): ("curl", "curl([-y, x, 0], [x, y, z])"),
    ("cart", "lap"): ("laplacian", "laplacian(x^2 + y^2, [x, y])"),
    ("cil", "grad"): ("gradcyl", "gradcyl(ρ^2*cos(φ), [ρ, φ, z])"),
    ("cil", "div"): ("divcyl", "divcyl([ρ, 0, 0], [ρ, φ, z])"),
    ("cil", "curl"): ("curlcyl", "curlcyl([0, ρ, 0], [ρ, φ, z])"),
    ("cil", "lap"): ("lapcyl", "lapcyl(ln(ρ), [ρ, φ, z])"),
    ("sph", "grad"): ("gradsph", "gradsph(1/r, [r, θ, φ])"),
    ("sph", "div"): ("divsph", "divsph([1/r^2, 0, 0], [r, θ, φ])"),
    ("sph", "curl"): ("curlsph", "curlsph([0, 0, r*sin(θ)], [r, θ, φ])"),
    ("sph", "lap"): ("lapsph", "lapsph(1/r, [r, θ, φ])"),
}


def _registrar_operadores() -> None:
    for (sis, op), (nome, exemplo) in _VARIANTES.items():
        descricao, formula, arg, impl = _OPERADORES[op]
        n = 3 if sis != "cart" or op == "curl" else None

        def operador(campo, variaveis, sis=sis, n=n, impl=impl):
            return impl(campo, _variaveis(variaveis, n), sis)

        funcao(
            "Cálculo vetorial",
            f"{descricao} em coordenadas {_COORD[sis]}",
            formula,
            nome=nome,
            exemplo=exemplo,
            sintaxe=f"{nome}({arg}, {_VARS[sis]})",
        )(operador)


_registrar_operadores()


@vetorial(
    "Matriz jacobiana do campo F em relação às variáveis",
    "Jij = ∂Fi/∂xj",
    "jacobian([x*y, x + y], [x, y])",
)
def jacobian(F, variaveis):
    comp = _lista(F, "o campo")
    return sp.Matrix(comp).jacobian(sp.Matrix(_variaveis(variaveis)))


@vetorial(
    "Cartesianas → cilíndricas: [ρ, φ, z]",
    "ρ = √(x² + y²), φ = atan2(y, x)",
    "cart2cyl(1, 1, 2)",
    retorna_angulo=(1,),
)
def cart2cyl(x, y, z):
    x, y = _s(x), _s(y)
    return sp.Matrix([sp.sqrt(x**2 + y**2), sp.atan2(y, x), _s(z)])


@vetorial(
    "Cilíndricas → cartesianas: [x, y, z]",
    "x = ρ·cos φ, y = ρ·sin φ",
    "cyl2cart(2, pi/3, 1)",
    angulos=(1,),
)
def cyl2cart(rho, phi, z):
    rho, phi = _s(rho), _s(phi)
    return sp.Matrix([rho * sp.cos(phi), rho * sp.sin(phi), _s(z)])


@vetorial(
    "Cartesianas → esféricas: [r, θ, φ] (θ a partir do eixo z)",
    "r = √(x² + y² + z²), θ = acos(z/r), φ = atan2(y, x)",
    "cart2sph(1, 1, 1)",
    retorna_angulo=(1, 2),
)
def cart2sph(x, y, z):
    x, y, z = _s(x), _s(y), _s(z)
    r = sp.sqrt(x**2 + y**2 + z**2)
    if r == 0:
        return sp.Matrix([0, 0, 0])
    return sp.Matrix([r, sp.acos(z / r), sp.atan2(y, x)])


@vetorial(
    "Esféricas → cartesianas: [x, y, z]",
    "x = r·sinθ·cosφ, y = r·sinθ·sinφ, z = r·cosθ",
    "sph2cart(1, pi/2, 0)",
    angulos=(1, 2),
)
def sph2cart(r, theta, phi):
    r, theta, phi = _s(r), _s(theta), _s(phi)
    return sp.Matrix(
        [r * sp.sin(theta) * sp.cos(phi), r * sp.sin(theta) * sp.sin(phi), r * sp.cos(theta)]
    )
