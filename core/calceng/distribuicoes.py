"""Distribuições de probabilidade numéricas (mpmath, 30 dígitos).

Usadas pelas funções do catálogo (normcdf, tinv…), pelos testes de inferência e pelo
painel de estatística. As contínuas têm pdf, cdf, sf (cauda superior, sem cancelamento)
e inversa; as discretas têm pmf e cdf.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import mpmath as mp

DPS = 30


def _ncdf(x, mu=0, sigma=1):
    return mp.ncdf(x, mu, sigma)


def t_cdf(t, nu):
    t, nu = mp.mpf(t), mp.mpf(nu)
    if t == 0:
        return mp.mpf(1) / 2
    cauda = mp.betainc(nu / 2, mp.mpf(1) / 2, 0, nu / (nu + t * t), regularized=True) / 2
    return 1 - cauda if t > 0 else cauda


def chi2_cdf(x, k):
    x = mp.mpf(x)
    return mp.mpf(0) if x <= 0 else mp.gammainc(mp.mpf(k) / 2, 0, x / 2, regularized=True)


def chi2_sf(x, k):
    x = mp.mpf(x)
    return mp.mpf(1) if x <= 0 else mp.gammainc(mp.mpf(k) / 2, x / 2, mp.inf, regularized=True)


def f_cdf(x, d1, d2):
    x, d1, d2 = mp.mpf(x), mp.mpf(d1), mp.mpf(d2)
    if x <= 0:
        return mp.mpf(0)
    return mp.betainc(d1 / 2, d2 / 2, 0, d1 * x / (d1 * x + d2), regularized=True)


def f_sf(x, d1, d2):
    x, d1, d2 = mp.mpf(x), mp.mpf(d1), mp.mpf(d2)
    if x <= 0:
        return mp.mpf(1)
    return mp.betainc(d2 / 2, d1 / 2, 0, d2 / (d1 * x + d2), regularized=True)


def marcum_q(a, b):
    """Função Q de Marcum de primeira ordem: Q1(a, b) = ∫_b^∞ x·e^(−(x²+a²)/2)·I0(a·x) dx."""
    a, b = mp.mpf(a), mp.mpf(b)
    if b <= 0:
        return mp.mpf(1)
    if a == 0:
        return mp.exp(-b * b / 2)

    # e^(−(x−a)²/2)·[e^(−ax)·I0(ax)] evita o estouro de I0 para argumentos grandes
    def f(x):
        return x * mp.exp(-((x - a) ** 2) / 2) * mp.besseli(0, a * x) * mp.exp(-a * x)

    pontos = [b] + ([a] if a > b else []) + [max(a, b) + 10, mp.inf]
    return mp.quad(f, pontos)


@dataclass(frozen=True)
class Continua:
    nome: str
    pdf: Callable
    cdf: Callable
    sf: Callable
    suporte: tuple  # (mín, máx) possíveis, para a inversa
    descricao: str


def _sf_por_cdf(cdf):
    return lambda x, *p: 1 - cdf(x, *p)


CONTINUAS: dict[str, Continua] = {
    "normal": Continua(
        "normal",
        lambda x, mu, s: mp.npdf(x, mu, s),
        _ncdf,
        lambda x, mu, s: _ncdf(-x, -mu, s),
        (-mp.inf, mp.inf),
        "Normal (μ, σ)",
    ),
    "t": Continua(
        "t",
        lambda x, nu: mp.gamma((nu + 1) / 2)
        / (mp.sqrt(nu * mp.pi) * mp.gamma(nu / 2))
        * (1 + x * x / nu) ** (-(nu + 1) / 2),
        t_cdf,
        lambda x, nu: t_cdf(-x, nu),
        (-mp.inf, mp.inf),
        "t de Student (ν graus de liberdade)",
    ),
    "chi2": Continua(
        "chi2",
        lambda x, k: mp.mpf(0)
        if x <= 0
        else x ** (k / 2 - 1) * mp.exp(-x / 2) / (2 ** (k / 2) * mp.gamma(k / 2)),
        chi2_cdf,
        chi2_sf,
        (0, mp.inf),
        "Qui-quadrado (k graus de liberdade)",
    ),
    "f": Continua(
        "f",
        lambda x, d1, d2: mp.mpf(0)
        if x <= 0
        else mp.sqrt((d1 * x) ** d1 * d2**d2 / (d1 * x + d2) ** (d1 + d2))
        / (x * mp.beta(d1 / 2, d2 / 2)),
        f_cdf,
        f_sf,
        (0, mp.inf),
        "F de Snedecor (d1, d2)",
    ),
    "exponencial": Continua(
        "exponencial",
        lambda x, lam: mp.mpf(0) if x < 0 else lam * mp.exp(-lam * x),
        lambda x, lam: mp.mpf(0) if x <= 0 else -mp.expm1(-lam * x),
        lambda x, lam: mp.mpf(1) if x <= 0 else mp.exp(-lam * x),
        (0, mp.inf),
        "Exponencial (taxa λ)",
    ),
    "rayleigh": Continua(
        "rayleigh",
        lambda x, s: mp.mpf(0) if x < 0 else x / s**2 * mp.exp(-x * x / (2 * s * s)),
        lambda x, s: mp.mpf(0) if x <= 0 else -mp.expm1(-x * x / (2 * s * s)),
        lambda x, s: mp.mpf(1) if x <= 0 else mp.exp(-x * x / (2 * s * s)),
        (0, mp.inf),
        "Rayleigh (σ)",
    ),
    "rice": Continua(
        "rice",
        lambda x, nu, s: mp.mpf(0)
        if x < 0
        else x / s**2 * mp.exp(-((x - nu) ** 2) / (2 * s * s)) * mp.besseli(0, x * nu / s**2)
        * mp.exp(-x * nu / s**2),
        lambda x, nu, s: 1 - marcum_q(nu / s, x / s),
        lambda x, nu, s: marcum_q(nu / s, x / s),
        (0, mp.inf),
        "Rice (ν, σ)",
    ),
    "gama": Continua(
        "gama",
        lambda x, k, th: mp.mpf(0)
        if x <= 0
        else mp.exp((k - 1) * mp.log(x) - x / th - mp.loggamma(k) - k * mp.log(th)),
        lambda x, k, th: mp.mpf(0) if x <= 0 else mp.gammainc(k, 0, x / th, regularized=True),
        lambda x, k, th: mp.mpf(1) if x <= 0 else mp.gammainc(k, x / th, mp.inf, regularized=True),
        (0, mp.inf),
        "Gama (forma k, escala θ)",
    ),
    "beta": Continua(
        "beta",
        lambda x, a, b: mp.mpf(0)
        if not 0 < x < 1
        else x ** (a - 1) * (1 - x) ** (b - 1) / mp.beta(a, b),
        lambda x, a, b: mp.mpf(0)
        if x <= 0
        else (mp.mpf(1) if x >= 1 else mp.betainc(a, b, 0, x, regularized=True)),
        lambda x, a, b: mp.mpf(1)
        if x <= 0
        else (mp.mpf(0) if x >= 1 else mp.betainc(a, b, x, 1, regularized=True)),
        (0, 1),
        "Beta (α, β)",
    ),
    "weibull": Continua(
        "weibull",
        lambda x, k, lam: mp.mpf(0)
        if x <= 0
        else k / lam * (x / lam) ** (k - 1) * mp.exp(-((x / lam) ** k)),
        lambda x, k, lam: mp.mpf(0) if x <= 0 else -mp.expm1(-((x / lam) ** k)),
        lambda x, k, lam: mp.mpf(1) if x <= 0 else mp.exp(-((x / lam) ** k)),
        (0, mp.inf),
        "Weibull (forma k, escala λ)",
    ),
    "lognormal": Continua(
        "lognormal",
        lambda x, mu, s: mp.mpf(0) if x <= 0 else mp.npdf(mp.log(x), mu, s) / x,
        lambda x, mu, s: mp.mpf(0) if x <= 0 else _ncdf(mp.log(x), mu, s),
        lambda x, mu, s: mp.mpf(1) if x <= 0 else _ncdf(-mp.log(x), -mu, s),
        (0, mp.inf),
        "Lognormal (μ e σ do logaritmo)",
    ),
    "uniforme": Continua(
        "uniforme",
        lambda x, a, b: 1 / (b - a) if a <= x <= b else mp.mpf(0),
        lambda x, a, b: mp.mpf(0) if x <= a else (mp.mpf(1) if x >= b else (x - a) / (b - a)),
        lambda x, a, b: mp.mpf(1) if x <= a else (mp.mpf(0) if x >= b else (b - x) / (b - a)),
        (None, None),
        "Uniforme (a, b)",
    ),
}  # fmt: skip


def _bisseccao(dist: Continua, p, params, digitos: int):
    lo, hi = dist.suporte
    if lo is None or lo == -mp.inf:
        lo = mp.mpf(-1)
        while dist.cdf(lo, *params) > p:
            lo *= 2
            if lo < -1e300:
                raise ValueError("não consegui inverter a distribuição")
    if hi == mp.inf:
        hi = mp.mpf(1)
        while dist.cdf(hi, *params) < p:
            hi *= 2
            if hi > 1e300:
                raise ValueError("não consegui inverter a distribuição")
    lo, hi = mp.mpf(lo), mp.mpf(hi)
    # cauda superior: comparar pela sf evita perder precisão com p perto de 1
    for _ in range(200):
        meio = (lo + hi) / 2
        abaixo = dist.cdf(meio, *params) < p if p <= 0.5 else dist.sf(meio, *params) > 1 - p
        lo, hi = (meio, hi) if abaixo else (lo, meio)
        if hi - lo <= mp.mpf(10) ** (-digitos) * max(1, abs(meio)):
            break
    return lo, hi


def inversa(dist: Continua, p, *params, digitos: int = DPS):
    """x tal que P(X ≤ x) = p.

    Bissecção com poucos dígitos para isolar a raiz e depois Newton (a densidade é barata)
    com a precisão pedida: poucas avaliações da cdf, o que importa quando ela é uma integral
    numérica (Rice). `digitos` menor (ex.: 8) basta para a faixa de um gráfico.
    """
    with mp.workdps(digitos):
        p = mp.mpf(p)
        if not 0 < p < 1:
            raise ValueError("a probabilidade deve estar entre 0 e 1 (exclusive)")
        params = [mp.mpf(v) for v in params]
        if dist.nome == "normal":
            return params[0] + params[1] * mp.sqrt(2) * mp.erfinv(2 * p - 1)
        if dist.nome == "uniforme":
            return params[0] + p * (params[1] - params[0])
    with mp.workdps(10):  # 3 dígitos bastam para o Newton convergir
        lo, hi = _bisseccao(dist, mp.mpf(p), [mp.mpf(v) for v in params], 3)
    with mp.workdps(digitos):
        p = mp.mpf(p)
        params = [mp.mpf(v) for v in params]
        lo, hi = mp.mpf(lo), mp.mpf(hi)
        x = (lo + hi) / 2
        for _ in range(12):
            f = dist.pdf(x, *params)
            if f <= 0:
                break
            erro = dist.cdf(x, *params) - p if p <= 0.5 else (1 - p) - dist.sf(x, *params)
            passo = erro / f
            novo = x - passo
            if not lo <= novo <= hi:  # saiu do intervalo: volta à bissecção
                a, b = _bisseccao(dist, p, params, digitos)
                return (a + b) / 2
            x = novo
            if abs(passo) <= mp.mpf(10) ** (-digitos + 1) * max(1, abs(x)):
                break
        return x


# ---------------------------------------------------------------- discretas


def binom_pmf(k, n, p):
    k, n = int(k), int(n)
    if not 0 <= k <= n:
        return mp.mpf(0)
    return mp.binomial(n, k) * mp.mpf(p) ** k * (1 - mp.mpf(p)) ** (n - k)


def binom_cdf(k, n, p):
    k, n, p = int(mp.floor(k)), int(n), mp.mpf(p)
    if k < 0:
        return mp.mpf(0)
    if k >= n:
        return mp.mpf(1)
    return mp.betainc(n - k, k + 1, 0, 1 - p, regularized=True)


def poisson_pmf(k, lam):
    k = int(k)
    if k < 0:
        return mp.mpf(0)
    lam = mp.mpf(lam)
    return mp.exp(k * mp.log(lam) - lam - mp.loggamma(k + 1)) if lam > 0 else mp.mpf(k == 0)


def poisson_cdf(k, lam):
    k = int(mp.floor(k))
    if k < 0:
        return mp.mpf(0)
    return mp.gammainc(k + 1, mp.mpf(lam), mp.inf, regularized=True)


def geom_pmf(k, p):
    k = int(k)
    return mp.mpf(0) if k < 1 else (1 - mp.mpf(p)) ** (k - 1) * mp.mpf(p)


def geom_cdf(k, p):
    k = int(mp.floor(k))
    return mp.mpf(0) if k < 1 else 1 - (1 - mp.mpf(p)) ** k


def hipergeo_pmf(k, pop, suc, n):
    k, pop, suc, n = int(k), int(pop), int(suc), int(n)
    if not max(0, n - (pop - suc)) <= k <= min(n, suc):
        return mp.mpf(0)
    return mp.binomial(suc, k) * mp.binomial(pop - suc, n - k) / mp.binomial(pop, n)


def hipergeo_cdf(k, pop, suc, n):
    k = int(mp.floor(k))
    kmin = max(0, int(n) - (int(pop) - int(suc)))
    if k < kmin:
        return mp.mpf(0)
    if k >= min(int(n), int(suc)):
        return mp.mpf(1)
    return mp.fsum(hipergeo_pmf(i, pop, suc, n) for i in range(kmin, k + 1))


def binneg_pmf(k, r, p):
    """Fracassos antes do r-ésimo sucesso."""
    k = int(k)
    if k < 0:
        return mp.mpf(0)
    r, p = mp.mpf(r), mp.mpf(p)
    return mp.binomial(k + r - 1, k) * p**r * (1 - p) ** k


def binneg_cdf(k, r, p):
    k = int(mp.floor(k))
    if k < 0:
        return mp.mpf(0)
    return mp.betainc(mp.mpf(r), k + 1, 0, mp.mpf(p), regularized=True)


@dataclass(frozen=True)
class Discreta:
    nome: str
    pmf: Callable
    cdf: Callable
    faixa: Callable  # parâmetros → (k mínimo, k máximo razoável para mostrar)
    descricao: str


DISCRETAS: dict[str, Discreta] = {
    "binomial": Discreta(
        "binomial",
        binom_pmf,
        binom_cdf,
        lambda n, p: (0, int(n)),
        "Binomial (n, p)",
    ),
    "poisson": Discreta(
        "poisson",
        poisson_pmf,
        poisson_cdf,
        lambda lam: (0, int(mp.ceil(lam + 6 * mp.sqrt(lam) + 6))),
        "Poisson (λ)",
    ),
    "geometrica": Discreta(
        "geometrica",
        geom_pmf,
        geom_cdf,
        lambda p: (1, int(mp.ceil(mp.log(1e-4) / mp.log(1 - p)))) if p < 1 else (1, 1),
        "Geométrica (p): tentativas até o 1º sucesso",
    ),
    "hipergeometrica": Discreta(
        "hipergeometrica",
        hipergeo_pmf,
        hipergeo_cdf,
        lambda pop, suc, n: (max(0, int(n) - (int(pop) - int(suc))), min(int(n), int(suc))),
        "Hipergeométrica (população N, sucessos K, amostra n)",
    ),
    "binomial_negativa": Discreta(
        "binomial_negativa",
        binneg_pmf,
        binneg_cdf,
        lambda r, p: (0, int(mp.ceil(r * (1 - p) / p + 6 * mp.sqrt(r * (1 - p)) / p + 6))),
        "Binomial negativa (r, p): fracassos antes do r-ésimo sucesso",
    ),
}


def validar(nome: str, params: list) -> None:
    """Confere os parâmetros de uma distribuição (mensagens em português)."""
    v = [mp.mpf(x) for x in params]
    regras = {
        "normal": lambda: v[1] > 0 or "σ deve ser positivo",
        "t": lambda: v[0] > 0 or "os graus de liberdade devem ser positivos",
        "chi2": lambda: v[0] > 0 or "os graus de liberdade devem ser positivos",
        "f": lambda: (v[0] > 0 and v[1] > 0) or "os graus de liberdade devem ser positivos",
        "exponencial": lambda: v[0] > 0 or "a taxa λ deve ser positiva",
        "rayleigh": lambda: v[0] > 0 or "σ deve ser positivo",
        "rice": lambda: (v[0] >= 0 and v[1] > 0) or "use ν ≥ 0 e σ > 0",
        "uniforme": lambda: v[0] < v[1] or "use a < b",
        "gama": lambda: (v[0] > 0 and v[1] > 0) or "a forma k e a escala θ devem ser positivas",
        "beta": lambda: (v[0] > 0 and v[1] > 0) or "α e β devem ser positivos",
        "weibull": lambda: (v[0] > 0 and v[1] > 0) or "a forma k e a escala λ devem ser positivas",
        "lognormal": lambda: v[1] > 0 or "σ deve ser positivo",
        "hipergeometrica": lambda: (
            (all(x == int(x) and x >= 0 for x in v) and v[1] <= v[0] and 1 <= v[2] <= v[0])
            or "use inteiros com K ≤ N e 1 ≤ n ≤ N"
        ),
        "binomial_negativa": lambda: (v[0] > 0 and 0 < v[1] <= 1) or "use r > 0 e 0 < p ≤ 1",
        "binomial": lambda: (
            (v[0] >= 0 and v[0] == int(v[0]) and 0 <= v[1] <= 1) or "use n inteiro ≥ 0 e 0 ≤ p ≤ 1"
        ),
        "poisson": lambda: v[0] > 0 or "λ deve ser positivo",
        "geometrica": lambda: 0 < v[0] <= 1 or "use 0 < p ≤ 1",
    }
    r = regras[nome]()
    if r is not True:
        raise ValueError(r)
