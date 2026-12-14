"""Equações diferenciais ordinárias e transformadas (Laplace, Fourier, Z, FFT).

EDOs usam a notação das calculadoras: y' e y'' são as derivadas de y em relação à
variável independente. Ex.: desolve(y'' + 4y' + 4y = 0, x, y, {1, 0}).

Fourier na convenção de engenharia: F(ω) = ∫ f(t)·e^(−jωt) dt.
"""

from __future__ import annotations

import mpmath
import numpy as np
import sympy as sp

from calceng.lista import Lista
from calceng.registro import funcao

_s = sp.sympify
_DERIV = sp.Function("deriv_")  # o pré-processamento troca y' por deriv_(y, 1)


def edo(descricao: str, formula: str, exemplo: str, **kw):
    return funcao("EDOs", descricao, formula, exemplo=exemplo, **kw)


def transformada(descricao: str, formula: str, exemplo: str, **kw):
    return funcao("Transformadas", descricao, formula, exemplo=exemplo, **kw)


def _simbolo(v, padrao: str, nome: str) -> sp.Symbol:
    v = sp.Symbol(padrao) if v is None else v
    if not isinstance(v, sp.Symbol):
        raise ValueError(f"{nome} deve ser um nome de variável (sem valor definido)")
    return v


# ---------------------------------------------------------------- EDOs


@edo(
    "Resolve a EDO em y(x), com condições iniciais opcionais ci = {y(x0), y'(x0), …}",
    "Ex.: y'' + 4y' + 4y = 0 → y = (C1 + C2·x)·e^(−2x)",
    "desolve(y'' + y = 0, x, y, {1, 0})",
    sintaxe="desolve(equação, x, y, [ci], [x0=0])",
)
def desolve(eq, x, y, ci=None, x0=0):
    x, y = _simbolo(x, "x", "x"), _simbolo(y, "y", "y")
    Y = sp.Function(y.name)
    expr = eq.lhs - eq.rhs if isinstance(eq, sp.Eq) else _s(eq)
    if not isinstance(expr, sp.Expr):
        raise ValueError("escreva a EDO como equação: y' = x·y")
    ordem = 0

    def derivada(e):
        nonlocal ordem
        if e.args[0] != y:
            raise ValueError(f"derivada de {e.args[0]}: só a de {y} é aceita")
        k = int(e.args[1])
        ordem = max(ordem, k)
        return sp.Derivative(Y(x), (x, k))

    expr = expr.replace(lambda e: getattr(e, "func", None) == _DERIV, derivada).xreplace({y: Y(x)})
    if ordem == 0:
        raise ValueError(f"a equação não tem derivadas de {y}: use y', y''…")
    ics = None
    if ci is not None:
        valores = list(ci.args) if isinstance(ci, Lista) else [ci]
        if len(valores) > ordem:
            raise ValueError(f"a EDO é de ordem {ordem}: no máximo {ordem} condições iniciais")
        ics = {Y(x0) if k == 0 else Y(x).diff(x, k).subs(x, x0): v for k, v in enumerate(valores)}
    try:
        sol = sp.dsolve(expr, Y(x), ics=ics)
    except NotImplementedError as exc:
        raise ValueError("não encontrei solução analítica (tente odesolve, numérico)") from exc
    if isinstance(sol, list):
        return Lista(*[s.rhs for s in sol])
    return sol.rhs


@edo(
    "Solução numérica de y' = f(x, y) com y(x0) = y0, avaliada em x1 (série de Taylor, mpmath)",
    "y' = f(x, y), y(x0) = y0 → y(x1)",
    "odesolve(x*y, x, y, 0, 1, 1)",
)
def odesolve(f, x, y, x0, y0, x1):
    x, y = _simbolo(x, "x", "x"), _simbolo(y, "y", "y")
    f = _s(f)
    if f.free_symbols - {x, y}:
        raise ValueError(f"f só pode depender de {x} e {y}")
    g = sp.lambdify((x, y), f, modules="mpmath")
    valores = [_s(v) for v in (x0, y0, x1)]
    if not all(v.is_number and v.is_real for v in valores):
        raise ValueError("x0, y0 e x1 precisam de valores numéricos reais")
    with mpmath.workdps(20):
        a, ya, b = (mpmath.mpf(sp.N(v, 20)) for v in valores)
        if b >= a:
            return sp.Float(mpmath.odefun(lambda t, v: g(t, v), a, ya)(b), 15)
        # o odefun só anda para a frente: para x1 < x0, troca-se x por −x
        return sp.Float(mpmath.odefun(lambda t, v: -g(-t, v), -a, ya)(-b), 15)


# ---------------------------------------------------------------- transformadas


def _avaliada(r, classe, o_que: str):
    if r.has(classe):
        raise ValueError(f"não encontrei a {o_que} em forma fechada")
    return r


@transformada(
    "Transformada de Laplace de f(t)",
    "F(s) = ∫₀^∞ f(t)·e^(−st) dt",
    "laplace(t*exp(-2t), t, s)",
    sintaxe="laplace(f, [t], [s])",
)
def laplace(f, t=None, s=None):
    t, s = _simbolo(t, "t", "t"), _simbolo(s, "s", "s")
    r = sp.laplace_transform(f, t, s, noconds=True)
    return _avaliada(sp.simplify(r), sp.LaplaceTransform, "transformada de Laplace")


@transformada(
    "Transformada inversa de Laplace (resultado para t > 0)",
    "f(t) = ℒ⁻¹{F(s)}",
    "ilaplace(1/(s^2 + 3s + 2), s, t)",
    sintaxe="ilaplace(F, [s], [t])",
)
def ilaplace(F, s=None, t=None):
    s, t = _simbolo(s, "s", "s"), _simbolo(t, "t", "t")
    r = sp.inverse_laplace_transform(F, s, t)
    r = sp.simplify(r.subs(sp.Heaviside(t), 1))
    expandida = sp.expand(r)
    if sp.count_ops(expandida) <= sp.count_ops(r) + 1:  # e^(−t) − e^(−2t), não (e^t − 1)·e^(−2t)
        r = expandida
    return _avaliada(r, sp.InverseLaplaceTransform, "transformada inversa de Laplace")


@transformada(
    "Transformada de Fourier (convenção de engenharia, ω em rad/s)",
    "F(ω) = ∫ f(t)·e^(−jωt) dt",
    "fourier(exp(-t^2), t, w)",
    sintaxe="fourier(f, [t], [ω])",
)
def fourier(f, t=None, w=None):
    t, w = _simbolo(t, "t", "t"), _simbolo(w, "ω", "ω")
    k = sp.Dummy("k")
    r = sp.fourier_transform(f, t, k).subs(k, w / (2 * sp.pi))
    return _avaliada(sp.simplify(r), sp.FourierTransform, "transformada de Fourier")


@transformada(
    "Transformada inversa de Fourier (convenção de engenharia)",
    "f(t) = (1/2π)·∫ F(ω)·e^(jωt) dω",
    "ifourier(sqrt(pi)*exp(-w^2/4), w, t)",
    sintaxe="ifourier(F, [ω], [t])",
)
def ifourier(F, w=None, t=None):
    w, t = _simbolo(w, "ω", "ω"), _simbolo(t, "t", "t")
    k = sp.Dummy("k")
    r = sp.inverse_fourier_transform(_s(F).subs(w, 2 * sp.pi * k), k, t)
    return _avaliada(sp.simplify(r), sp.InverseFourierTransform, "transformada inversa de Fourier")


@transformada(
    "Transformada Z unilateral da sequência f(n) (região de convergência |z| grande)",
    "F(z) = Σ_{n=0}^∞ f(n)·z^(−n)",
    "ztrans(a^n, n, z)",
    sintaxe="ztrans(f, [n], [z])",
)
def ztrans(f, n=None, z=None):
    n, z = _simbolo(n, "n", "n"), _simbolo(z, "z", "z")
    zz = sp.Symbol(z.name, positive=True)  # convergência para |z| grande
    nn = sp.Symbol(n.name, integer=True, nonnegative=True)
    r = sp.summation(_s(f).xreplace({n: nn}) * zz ** (-nn), (nn, 0, sp.oo))
    if isinstance(r, sp.Piecewise):
        r = r.args[0][0]
    if r.has(sp.Sum):
        raise ValueError("não encontrei a transformada Z em forma fechada")
    return sp.factor(sp.simplify(r.xreplace({zz: z})))


@transformada(
    "Transformada Z inversa de F(z) racional (sequência causal, n ≥ 0), por frações parciais",
    "F(z)/z = Σ A/(z − p)^k → A·C(n, k−1)·p^(n−k+1)",
    "iztrans(z/(z - 1/2), z, n)",
    sintaxe="iztrans(F, [z], [n])",
)
def iztrans(F, z=None, n=None):
    z, n = _simbolo(z, "z", "z"), _simbolo(n, "n", "n")
    F = sp.together(_s(F))
    if not F.is_rational_function(z):
        raise ValueError("iztrans precisa de F(z) racional")
    termos = sp.Add.make_args(sp.apart(sp.cancel(F / z), z, full=True).doit())
    resultado = sp.Integer(0)
    for termo in termos:
        num, den = termo.as_numer_denom()
        if num.has(z):
            raise ValueError(
                "F(z) cresce com z (sequência não causal): grau do numerador alto demais"
            )
        den_poly = sp.Poly(den, z)
        raizes = sp.roots(den_poly)
        if den_poly.degree() == 0:
            raise ValueError("F(z) tem parte polinomial em z: sequência não causal")
        if len(raizes) != 1:
            raise ValueError("não consegui separar as frações parciais")
        ((p, k),) = raizes.items()
        a = num / den_poly.LC()
        if p == 0:
            resultado += a * sp.KroneckerDelta(n, k - 1)
        else:
            resultado += a * sp.binomial(n, k - 1) * p ** (n - k + 1)
    return sp.simplify(resultado)


def _sequencia(x, nome: str) -> np.ndarray:
    if not isinstance(x, Lista) or len(x) == 0:
        raise ValueError(f"{nome} espera uma lista de números: {{1, 0, 0, 0}}")
    try:
        return np.array([complex(sp.N(v)) for v in x.args])
    except TypeError as exc:
        raise ValueError(f"{nome} precisa de valores numéricos") from exc


def _lista_complexa(a: np.ndarray) -> Lista:
    saida = []
    for v in a:
        re_, im_ = float(v.real), float(v.imag)
        escala = max(1.0, abs(re_), abs(im_))
        re_ = 0.0 if abs(re_) < 1e-13 * escala else re_
        im_ = 0.0 if abs(im_) < 1e-13 * escala else im_
        saida.append(sp.Float(re_, 15) + (sp.I * sp.Float(im_, 15) if im_ else 0))
    return Lista(*saida)


@transformada(
    "Transformada rápida de Fourier (DFT) da lista x",
    "X[k] = Σ x[n]·e^(−j2πkn/N)",
    "fft({1, 0, 0, 0})",
)
def fft(x):
    return _lista_complexa(np.fft.fft(_sequencia(x, "fft")))


@transformada(
    "Transformada inversa rápida de Fourier",
    "x[n] = (1/N)·Σ X[k]·e^(j2πkn/N)",
    "ifft({1, 1, 1, 1})",
)
def ifft(X):
    return _lista_complexa(np.fft.ifft(_sequencia(X, "ifft")))
