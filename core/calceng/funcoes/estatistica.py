"""Estatística: descritiva (1 e 2 variáveis), distribuições, regressão e inferência.

Listas de dados usam a sintaxe {1, 2, 3}; frequências opcionais vão numa segunda lista
do mesmo tamanho. Com dados exatos os resultados são exatos (mean({1, 2}) = 3/2).

Convenções (as mesmas da HP Prime e das calculadoras TI):
- variância e desvio padrão amostrais (n − 1); pvariance e pstddev são os populacionais;
- quartis pela mediana de cada metade (sem a mediana quando n é ímpar);
- quantile(L, p) interpola linearmente (o "tipo 7" do R, o mesmo do Excel);
- skewness e kurtosis são as amostrais ajustadas do Excel (curtose em excesso).
"""

from __future__ import annotations

import math

import mpmath as mp
import sympy as sp

from calceng import inferencia as inf
from calceng.distribuicoes import CONTINUAS, DPS, inversa, marcum_q
from calceng.lista import Lista
from calceng.registro import funcao

_s = sp.sympify


def estat(descricao: str, formula: str, exemplo: str, **kw):
    return funcao("Estatística", descricao, formula, exemplo=exemplo, **kw)


def dist(descricao: str, formula: str, exemplo: str, **kw):
    return funcao("Distribuições", descricao, formula, exemplo=exemplo, **kw)


def regr(descricao: str, formula: str, exemplo: str, **kw):
    return funcao("Regressão", descricao, formula, exemplo=exemplo, **kw)


def infer(descricao: str, formula: str, exemplo: str, **kw):
    return funcao("Inferência", descricao, formula, exemplo=exemplo, **kw)


# ---------------------------------------------------------------- dados


def _raiz(v):
    return sp.sqrt(v) if isinstance(v, sp.Basic) else math.sqrt(v)


def _valor(v):
    """Chave numérica para ordenar (os dados podem ser exatos, como 1/3 ou sqrt(2))."""
    return v if isinstance(v, int | float) else float(sp.N(v, 30))


def dados(lista, nome: str = "dados", minimo: int = 1) -> list:
    if isinstance(lista, sp.MatrixBase) and 1 in lista.shape:
        lista = Lista(*lista)
    if not isinstance(lista, Lista):
        raise ValueError(f"{nome}: use uma lista, como {{2, 4, 4, 5}}")
    v = list(lista.args)
    if len(v) < minimo:
        raise ValueError(f"{nome}: são necessários pelo menos {minimo} valores")
    return v


def _numericos(v: list, nome: str = "dados") -> list:
    for x in v:
        if not (
            isinstance(x, int | float) or (isinstance(x, sp.Expr) and x.is_number and x.is_real)
        ):
            raise ValueError(f"{nome}: os valores devem ser números reais")
    return v


def frequencias(f, n: int, inteiras: bool = False) -> list | None:
    if f is None:
        return None
    pesos = dados(f, "frequências")
    if len(pesos) != n:
        raise ValueError("a lista de frequências deve ter o mesmo tamanho dos dados")
    for w in pesos:
        if _valor(w) < 0:
            raise ValueError("as frequências não podem ser negativas")
        if inteiras and _valor(w) != int(_valor(w)):
            raise ValueError("para mediana, quartis e moda as frequências devem ser inteiras")
    return pesos


def _expandir(v: list, f: list | None) -> list:
    if f is None:
        return v
    total = sum(int(_valor(w)) for w in f)
    if total > 1_000_000:
        raise ValueError("frequências grandes demais (mais de 1 milhão de valores)")
    saida = []
    for x, w in zip(v, f, strict=True):
        saida += [x] * int(_valor(w))
    return saida


def media(v: list, f: list | None = None):
    if f is None:
        return sum(v[1:], v[0]) / len(v) if not isinstance(v[0], sp.Basic) else sp.Add(*v) / len(v)
    total = sum(f[1:], f[0])
    if _valor(total) == 0:
        raise ValueError("a soma das frequências é zero")
    return sum((x * w for x, w in zip(v, f, strict=True)), 0 * v[0]) / total


def soma_quadrados(v: list, f: list | None = None):
    m = media(v, f)
    pesos = f if f is not None else [1] * len(v)
    return sum(((x - m) ** 2 * w for x, w in zip(v, pesos, strict=True)), 0 * v[0]), m


def tamanho(v: list, f: list | None):
    return len(v) if f is None else sum(f[1:], f[0])


def variancia(v: list, f: list | None = None, amostral: bool = True):
    n = tamanho(v, f)
    if amostral and _valor(n) < 2:
        raise ValueError("a variância amostral precisa de pelo menos 2 valores")
    ss, _ = soma_quadrados(v, f)
    r = ss / (n - 1 if amostral else n)
    return sp.simplify(r) if isinstance(r, sp.Basic) else r


def mediana_ordenada(o: list):
    n = len(o)
    if n == 0:
        raise ValueError("lista vazia")
    meio = n // 2
    return o[meio] if n % 2 else (o[meio - 1] + o[meio]) / 2


def quartis(v: list, f: list | None = None):
    o = sorted(_expandir(v, f), key=_valor)
    if len(o) < 2:
        raise ValueError("os quartis precisam de pelo menos 2 valores")
    n = len(o)
    baixo, alto = o[: n // 2], o[(n + 1) // 2 :]
    return mediana_ordenada(baixo), mediana_ordenada(o), mediana_ordenada(alto)


def quantil(v: list, p):
    o = sorted(v, key=_valor)
    pv = _valor(p)
    if not 0 <= pv <= 1:
        raise ValueError("p deve estar entre 0 e 1")
    h = (len(o) - 1) * p
    k = int(math.floor(_valor(h)))
    if k >= len(o) - 1:
        return o[-1]
    return o[k] + (h - k) * (o[k + 1] - o[k])


def modas(v: list, f: list | None = None) -> list:
    contagem: dict = {}
    for x in _expandir(v, f):
        contagem[x] = contagem.get(x, 0) + 1
    maior = max(contagem.values())
    return sorted((x for x, c in contagem.items() if c == maior), key=_valor)


def assimetria(v: list, f: list | None = None):
    x = _expandir(v, f)
    n = len(x)
    if n < 3:
        raise ValueError("a assimetria precisa de pelo menos 3 valores")
    s = _raiz(variancia(x))
    if _valor(s) == 0:
        raise ValueError("todos os valores são iguais")
    m = media(x)
    r = n * sum(((xi - m) / s) ** 3 for xi in x) / ((n - 1) * (n - 2))
    return sp.simplify(r) if isinstance(r, sp.Basic) else r


def curtose(v: list, f: list | None = None):
    x = _expandir(v, f)
    n = len(x)
    if n < 4:
        raise ValueError("a curtose precisa de pelo menos 4 valores")
    s = _raiz(variancia(x))
    if _valor(s) == 0:
        raise ValueError("todos os valores são iguais")
    m = media(x)
    soma4 = sum(((xi - m) / s) ** 4 for xi in x)
    r = n * (n + 1) * soma4 / ((n - 1) * (n - 2) * (n - 3)) - 3 * (n - 1) ** 2 / ((n - 2) * (n - 3))
    return sp.simplify(r) if isinstance(r, sp.Basic) else r


# ---------------------------------------------------------------- 1 variável


@estat(
    "Média aritmética (com frequências ou pesos opcionais)",
    "x̄ = Σ fi·xi / Σ fi",
    "mean({1, 2, 3, 4})",
    sintaxe="mean(L, [frequências])",
)
def mean(lista, f=None):
    v = dados(lista, "mean")
    return media(v, frequencias(f, len(v)))


@estat(
    "Mediana",
    "valor central dos dados ordenados",
    "median({3, 1, 4, 1, 5})",
    sintaxe="median(L, [frequências])",
)
def median(lista, f=None):
    v = _numericos(dados(lista, "median"))
    return mediana_ordenada(sorted(_expandir(v, frequencias(f, len(v), True)), key=_valor))


@estat(
    "Moda: lista dos valores mais frequentes",
    "valores de maior frequência",
    "mode({1, 2, 2, 3, 3})",
    sintaxe="mode(L, [frequências])",
)
def mode(lista, f=None):
    v = dados(lista, "mode")
    return Lista(*modas(v, frequencias(f, len(v), True)))


@estat(
    "Variância amostral (divide por n − 1)",
    "s² = Σ fi·(xi − x̄)² / (n − 1)",
    "variance({2, 4, 4, 4, 5, 5, 7, 9})",
    sintaxe="variance(L, [frequências])",
)
def variance(lista, f=None):
    v = dados(lista, "variance")
    return variancia(v, frequencias(f, len(v)))


@estat(
    "Variância populacional (divide por n)",
    "σ² = Σ fi·(xi − x̄)² / n",
    "pvariance({2, 4, 4, 4, 5, 5, 7, 9})",
    sintaxe="pvariance(L, [frequências])",
)
def pvariance(lista, f=None):
    v = dados(lista, "pvariance")
    return variancia(v, frequencias(f, len(v)), amostral=False)


@estat(
    "Desvio padrão amostral",
    "s = √(s²)",
    "stddev({2, 4, 4, 4, 5, 5, 7, 9})",
    sintaxe="stddev(L, [frequências])",
)
def stddev(lista, f=None):
    return sp.sqrt(variance(lista, f))


@estat(
    "Desvio padrão populacional",
    "σ = √(σ²)",
    "pstddev({2, 4, 4, 4, 5, 5, 7, 9})",
    sintaxe="pstddev(L, [frequências])",
)
def pstddev(lista, f=None):
    return sp.sqrt(pvariance(lista, f))


@estat(
    "Quartis {Q1, mediana, Q3} (mediana de cada metade, como na HP Prime)",
    "Q1 = mediana da metade inferior",
    "quartiles({1, 2, 3, 4, 5, 6, 7, 8})",
    sintaxe="quartiles(L, [frequências])",
)
def quartiles(lista, f=None):
    v = _numericos(dados(lista, "quartiles"))
    return Lista(*quartis(v, frequencias(f, len(v), True)))


@estat(
    "Amplitude interquartil Q3 − Q1",
    "IQR = Q3 − Q1",
    "iqr({1, 2, 3, 4, 5, 6, 7, 8})",
    sintaxe="iqr(L, [frequências])",
)
def iqr(lista, f=None):
    q1, _, q3 = quartiles(lista, f).args
    return q3 - q1


@estat(
    "Quantil p (0 ≤ p ≤ 1) com interpolação linear (tipo 7 do R, como o Excel)",
    "Q(p) = x(k) + (h − k)·(x(k+1) − x(k)), h = (n − 1)·p",
    "quantile({1, 2, 3, 4, 5}, 0.9)",
)
def quantile(lista, p):
    return quantil(_numericos(dados(lista, "quantile")), _s(p))


@estat(
    "Coeficiente de assimetria amostral (como o SKEW do Excel)",
    "G1 = n/((n−1)(n−2))·Σ((xi − x̄)/s)³",
    "skewness({1, 2, 3, 10})",
    sintaxe="skewness(L, [frequências])",
)
def skewness(lista, f=None):
    v = _numericos(dados(lista, "skewness"))
    return assimetria(v, frequencias(f, len(v), True))


@estat(
    "Curtose em excesso amostral (como o KURT do Excel)",
    "G2 (0 para a normal)",
    "kurtosis({1, 2, 3, 4, 10})",
    sintaxe="kurtosis(L, [frequências])",
)
def kurtosis(lista, f=None):
    v = _numericos(dados(lista, "kurtosis"))
    return curtose(v, frequencias(f, len(v), True))


@estat("Escore z (padronização)", "z = (x − μ)/σ", "zscore(85, 70, 10)", por_elemento=True)
def zscore(x, mu, sigma):
    if _s(sigma) == 0:
        raise ValueError("σ não pode ser zero")
    return (_s(x) - mu) / sigma


# ---------------------------------------------------------------- distribuições


def _mp(x, nome: str = "argumento"):
    x = _s(x)
    if not x.is_number:
        raise ValueError(f"{nome}: precisa de um valor numérico")
    v = complex(sp.N(x, DPS + 5))
    if v.imag:
        raise ValueError(f"{nome}: precisa de um valor real")
    return mp.mpf(sp.N(x, DPS + 5))


def _float(v) -> sp.Float:
    return sp.Float(mp.nstr(v, 20), 15)


def _numerica(nome, fn, *args):
    with mp.workdps(DPS):
        from calceng.distribuicoes import validar

        valores = [_mp(a) for a in args]
        validar(nome, valores[1:])
        return _float(fn(*valores))


def _conferir(nome: str, *params) -> None:
    """Valida os parâmetros de uma distribuição quando todos já têm valor numérico."""
    params = [_s(p) for p in params]
    if all(p.is_number for p in params):
        from calceng.distribuicoes import validar

        with mp.workdps(DPS):
            validar(nome, [_mp(p, "parâmetro") for p in params])


def _probabilidade(p):
    p = _s(p)
    if p.is_number and not (0 < p < 1):
        raise ValueError("a probabilidade deve estar entre 0 e 1 (exclusive)")
    return p


@dist(
    "Densidade da normal",
    "f(x) = e^(−(x−μ)²/(2σ²)) / (σ√(2π))",
    "normpdf(0)",
    sintaxe="normpdf(x, [μ=0], [σ=1])",
    por_elemento=True,
)
def normpdf(x, mu=0, sigma=1):
    _conferir("normal", mu, sigma)
    return sp.exp(-((_s(x) - mu) ** 2) / (2 * sigma**2)) / (sigma * sp.sqrt(2 * sp.pi))


@dist(
    "Distribuição acumulada da normal P(X ≤ x)",
    "Φ((x − μ)/σ) = [1 + erf((x − μ)/(σ√2))]/2",
    "normcdf(1.96)",
    sintaxe="normcdf(x, [μ=0], [σ=1])",
    por_elemento=True,
)
def normcdf(x, mu=0, sigma=1):
    _conferir("normal", mu, sigma)
    return (1 + sp.erf((_s(x) - mu) / (sigma * sp.sqrt(2)))) / 2


@dist(
    "Inversa da normal: x com P(X ≤ x) = p",
    "x = μ + σ·√2·erfinv(2p − 1)",
    "norminv(0.975)",
    sintaxe="norminv(p, [μ=0], [σ=1])",
    por_elemento=True,
)
def norminv(p, mu=0, sigma=1):
    _conferir("normal", mu, sigma)
    return mu + sigma * sp.sqrt(2) * sp.erfinv(2 * _probabilidade(p) - 1)


@dist(
    "Função Q (cauda da normal padrão, usada em BER)",
    "Q(x) = P(Z > x) = erfc(x/√2)/2",
    "qfunc(3)",
    por_elemento=True,
)
def qfunc(x):
    return sp.erfc(_s(x) / sp.sqrt(2)) / 2


@dist("Inversa da função Q", "x = √2·erfcinv(2p)", "qinv(1e-6)", por_elemento=True)
def qinv(p):
    p = _probabilidade(p)
    if not p.is_number:
        return sp.sqrt(2) * sp.erfcinv(2 * p)
    with mp.workdps(DPS + 20):  # erfinv perto de ±1 pede dígitos extras
        return _float(-mp.sqrt(2) * mp.erfinv(2 * _mp(p, "p") - 1))


@dist(
    "Densidade t de Student",
    "f(x) = Γ((ν+1)/2) / (√(νπ)·Γ(ν/2)) · (1 + x²/ν)^(−(ν+1)/2)",
    "tpdf(0, 10)",
    por_elemento=True,
)
def tpdf(x, nu):
    nu = _s(nu)
    _conferir("t", nu)
    return (
        sp.gamma((nu + 1) / 2)
        / (sp.sqrt(nu * sp.pi) * sp.gamma(nu / 2))
        * (1 + _s(x) ** 2 / nu) ** (-(nu + 1) / 2)
    )


@dist(
    "Distribuição acumulada t de Student P(T ≤ t)",
    "via função beta incompleta",
    "tcdf(2.228, 10)",
    por_elemento=True,
)
def tcdf(t, nu):
    return _numerica("t", CONTINUAS["t"].cdf, t, nu)


@dist(
    "Inversa da t de Student: t com P(T ≤ t) = p",
    "bissecção sobre tcdf",
    "tinv(0.975, 10)",
    por_elemento=True,
)
def tinv(p, nu):
    _conferir("t", nu)
    with mp.workdps(DPS):
        return _float(inversa(CONTINUAS["t"], _mp(p), _mp(nu)))


@dist(
    "Densidade qui-quadrado",
    "f(x) = x^(k/2−1)·e^(−x/2) / (2^(k/2)·Γ(k/2))",
    "chi2pdf(2, 3)",
    por_elemento=True,
)
def chi2pdf(x, k):
    x, k = _s(x), _s(k)
    _conferir("chi2", k)
    if x.is_number and x <= 0:
        return sp.Integer(0)
    return x ** (k / 2 - 1) * sp.exp(-x / 2) / (2 ** (k / 2) * sp.gamma(k / 2))


@dist(
    "Distribuição acumulada qui-quadrado P(X ≤ x)",
    "γ(k/2, x/2)/Γ(k/2)",
    "chi2cdf(3.841, 1)",
    por_elemento=True,
)
def chi2cdf(x, k):
    return _numerica("chi2", CONTINUAS["chi2"].cdf, x, k)


@dist("Inversa da qui-quadrado", "bissecção sobre chi2cdf", "chi2inv(0.95, 1)", por_elemento=True)
def chi2inv(p, k):
    _conferir("chi2", k)
    with mp.workdps(DPS):
        return _float(inversa(CONTINUAS["chi2"], _mp(p), _mp(k)))


@dist("Densidade F de Snedecor", "f(x; d1, d2)", "fpdf(1, 5, 10)", por_elemento=True)
def fpdf(x, d1, d2):
    return _numerica("f", CONTINUAS["f"].pdf, x, d1, d2)


@dist(
    "Distribuição acumulada F de Snedecor P(X ≤ x)",
    "I(d1·x/(d1·x + d2); d1/2, d2/2)",
    "fcdf(3.33, 5, 10)",
    por_elemento=True,
)
def fcdf(x, d1, d2):
    return _numerica("f", CONTINUAS["f"].cdf, x, d1, d2)


@dist("Inversa da F de Snedecor", "bissecção sobre fcdf", "finv(0.95, 5, 10)", por_elemento=True)
def finv(p, d1, d2):
    _conferir("f", d1, d2)
    with mp.workdps(DPS):
        return _float(inversa(CONTINUAS["f"], _mp(p), _mp(d1), _mp(d2)))


@dist(
    "Probabilidade binomial P(X = k)",
    "C(n, k)·p^k·(1 − p)^(n−k)",
    "binompdf(3, 10, 0.5)",
    por_elemento=True,
)
def binompdf(k, n, p):
    k, n = _s(k), _s(n)
    _conferir("binomial", n, p)
    if k.is_number and (not k.is_integer or k < 0 or (n.is_number and k > n)):
        return sp.Integer(0)
    return sp.binomial(n, k) * p**k * (1 - p) ** (n - k)


@dist(
    "Binomial acumulada P(X ≤ k)",
    "Σ_{i=0}^{k} C(n, i)·p^i·(1 − p)^(n−i)",
    "binomcdf(3, 10, 0.5)",
    por_elemento=True,
)
def binomcdf(k, n, p):
    k, n, p = _s(k), _s(n), _s(p)
    _conferir("binomial", n, p)
    if all(v.is_number for v in (k, n, p)) and n <= 2000:
        kmax = min(int(sp.floor(k)), int(n))
        return (
            sp.Add(*[binompdf(i, n, p) for i in range(0, kmax + 1)]) if kmax >= 0 else sp.Integer(0)
        )
    from calceng.distribuicoes import binom_cdf

    return _numerica("binomial", lambda kk, nn, pp: binom_cdf(kk, nn, pp), k, n, p)


@dist("Probabilidade de Poisson P(X = k)", "λ^k·e^(−λ)/k!", "poisspdf(2, 3)", por_elemento=True)
def poisspdf(k, lam):
    k = _s(k)
    _conferir("poisson", lam)
    if k.is_number and (not k.is_integer or k < 0):
        return sp.Integer(0)
    return lam**k * sp.exp(-lam) / sp.factorial(k)


@dist(
    "Poisson acumulada P(X ≤ k)", "e^(−λ)·Σ_{i=0}^{k} λ^i/i!", "poisscdf(2, 3)", por_elemento=True
)
def poisscdf(k, lam):
    k = _s(k)
    _conferir("poisson", lam)
    if k.is_number and k <= 2000:
        kmax = int(sp.floor(k))
        if kmax < 0:
            return sp.Integer(0)
        return sp.exp(-lam) * sp.Add(*[_s(lam) ** i / sp.factorial(i) for i in range(kmax + 1)])
    from calceng.distribuicoes import poisson_cdf

    return _numerica("poisson", poisson_cdf, k, lam)


@dist(
    "Geométrica P(X = k): 1º sucesso na k-ésima tentativa",
    "(1 − p)^(k−1)·p",
    "geompdf(3, 0.2)",
    por_elemento=True,
)
def geompdf(k, p):
    k = _s(k)
    _conferir("geometrica", p)
    if k.is_number and (not k.is_integer or k < 1):
        return sp.Integer(0)
    return (1 - p) ** (k - 1) * p


@dist("Geométrica acumulada P(X ≤ k)", "1 − (1 − p)^k", "geomcdf(3, 0.2)", por_elemento=True)
def geomcdf(k, p):
    k = _s(k)
    _conferir("geometrica", p)
    if k.is_number and k < 1:
        return sp.Integer(0)
    return 1 - (1 - p) ** (sp.floor(k) if k.is_number else k)


@dist("Densidade exponencial", "f(x) = λ·e^(−λx), x ≥ 0", "exppdf(1, 2)", por_elemento=True)
def exppdf(x, lam):
    x = _s(x)
    _conferir("exponencial", lam)
    if x.is_number and x < 0:
        return sp.Integer(0)
    return lam * sp.exp(-lam * x)


@dist("Exponencial acumulada P(X ≤ x)", "1 − e^(−λx)", "expcdf(1, 2)", por_elemento=True)
def expcdf(x, lam):
    x = _s(x)
    _conferir("exponencial", lam)
    if x.is_number and x <= 0:
        return sp.Integer(0)
    return 1 - sp.exp(-lam * x)


@dist("Inversa da exponencial", "x = −ln(1 − p)/λ", "expinv(0.5, 2)", por_elemento=True)
def expinv(p, lam):
    _conferir("exponencial", lam)
    return -sp.log(1 - _probabilidade(p)) / lam


@dist(
    "Densidade de Rayleigh (envoltória de ruído gaussiano, desvanecimento sem visada)",
    "f(r) = r/σ²·e^(−r²/(2σ²))",
    "rayleighpdf(1, 1)",
    por_elemento=True,
)
def rayleighpdf(r, sigma):
    r = _s(r)
    _conferir("rayleigh", sigma)
    if r.is_number and r < 0:
        return sp.Integer(0)
    return r / sigma**2 * sp.exp(-(r**2) / (2 * sigma**2))


@dist("Rayleigh acumulada P(R ≤ r)", "1 − e^(−r²/(2σ²))", "rayleighcdf(1, 1)", por_elemento=True)
def rayleighcdf(r, sigma):
    r = _s(r)
    _conferir("rayleigh", sigma)
    if r.is_number and r <= 0:
        return sp.Integer(0)
    return 1 - sp.exp(-(r**2) / (2 * sigma**2))


@dist(
    "Densidade de Rice (desvanecimento com componente de visada ν)",
    "f(r) = r/σ²·e^(−(r²+ν²)/(2σ²))·I0(rν/σ²)",
    "ricepdf(1, 1, 1)",
    por_elemento=True,
)
def ricepdf(r, nu, sigma):
    r = _s(r)
    _conferir("rice", nu, sigma)
    if r.is_number and r < 0:
        return sp.Integer(0)
    return (
        r / sigma**2 * sp.exp(-(r**2 + nu**2) / (2 * sigma**2)) * sp.besseli(0, r * nu / sigma**2)
    )


@dist(
    "Rice acumulada P(R ≤ r) (pela função Q de Marcum)",
    "1 − Q1(ν/σ, r/σ)",
    "ricecdf(1, 1, 1)",
    por_elemento=True,
)
def ricecdf(r, nu, sigma):
    return _numerica("rice", CONTINUAS["rice"].cdf, r, nu, sigma)


@dist(
    "Função Q de Marcum de 1ª ordem (probabilidade de detecção, canal de Rice)",
    "Q1(a, b) = ∫_b^∞ x·e^(−(x²+a²)/2)·I0(ax) dx",
    "marcumq(1, 2)",
    por_elemento=True,
)
def marcumq(a, b):
    with mp.workdps(DPS):
        a, b = _mp(a, "a"), _mp(b, "b")
        if a < 0:
            raise ValueError("a deve ser ≥ 0")
        return _float(marcum_q(a, b))


# ---------------------------------------------------------------- 2 variáveis


def _pares(X, Y, minimo: int = 2) -> tuple[list, list]:
    x = _numericos(dados(X, "X", minimo), "X")
    y = _numericos(dados(Y, "Y", minimo), "Y")
    if len(x) != len(y):
        raise ValueError(f"X tem {len(x)} valores e Y tem {len(y)}")
    return x, y


def covariancia(x: list, y: list):
    mx, my = media(x), media(y)
    return sum(((a - mx) * (b - my) for a, b in zip(x, y, strict=True)), 0 * x[0]) / (len(x) - 1)


def correlacao(x: list, y: list):
    sx, sy = variancia(x), variancia(y)
    if _valor(sx) == 0 or _valor(sy) == 0:
        raise ValueError("a correlação não existe quando X ou Y são constantes")
    r = covariancia(x, y) / _raiz(sx * sy)
    return sp.simplify(r) if isinstance(r, sp.Basic) else r


@regr("Covariância amostral", "sxy = Σ(xi − x̄)(yi − ȳ)/(n − 1)", "cov({1, 2, 3}, {2, 4, 7})")
def cov(X, Y):
    x, y = _pares(X, Y)
    return sp.simplify(covariancia(x, y))


@regr(
    "Coeficiente de correlação de Pearson r", "r = sxy/(sx·sy)", "corr({1, 2, 3, 4}, {2, 4, 5, 8})"
)
def corr(X, Y):
    return correlacao(*_pares(X, Y))


def _var(v):
    return sp.Symbol("x") if v is None else v


def minimos_quadrados(x: list, y: list, grau: int) -> list:
    """Coeficientes [c0, c1, …] de y = c0 + c1·x + … pelas equações normais (exatas)."""
    if len(x) <= grau:
        raise ValueError(f"o ajuste de grau {grau} precisa de pelo menos {grau + 1} pontos")
    exatos = all(isinstance(v, sp.Rational) for v in x + y)  # racionais: conta exata
    if exatos:
        A = sp.Matrix([[xi**k for k in range(grau + 1)] for xi in x])
        b = sp.Matrix(y)
        M = A.T * A
        if M.det() == 0:
            raise ValueError("os valores de X não bastam para esse ajuste (poucos X distintos)")
        return list(M.LUsolve(A.T * b))
    import numpy as np

    c = np.polynomial.polynomial.polyfit(np.array(x, float), np.array(y, float), grau)
    return [float(v) for v in c]


@regr(
    "Reta de mínimos quadrados y = m·x + b (na variável x, ou na indicada)",
    "m = sxy/sx², b = ȳ − m·x̄",
    "linfit({1, 2, 3, 4}, {2, 4, 5, 8})",
    sintaxe="linfit(X, Y, [x])",
)
def linfit(X, Y, v=None):
    x, y = _pares(X, Y)
    c0, c1 = minimos_quadrados(x, y, 1)
    return sp.expand(c1 * _var(v) + c0)


@regr(
    "Polinômio de grau n por mínimos quadrados",
    "min Σ(yi − p(xi))²",
    "polyfit({0, 1, 2, 3}, {1, 2, 5, 10}, 2)",
    sintaxe="polyfit(X, Y, n, [x])",
)
def polyfit(X, Y, grau, v=None):
    x, y = _pares(X, Y)
    grau = _s(grau)
    if not (grau.is_integer and grau >= 1):
        raise ValueError("o grau deve ser inteiro ≥ 1")
    c = minimos_quadrados(x, y, int(grau))
    return sp.expand(sum(ck * _var(v) ** k for k, ck in enumerate(c)))


def _linearizado(x: list, y: list, fx, fy, nome: str):
    try:
        tx = [fx(_valor(v)) for v in x]
        ty = [fy(_valor(v)) for v in y]
    except ValueError as exc:
        raise ValueError(nome) from exc
    c0, c1 = minimos_quadrados(tx, ty, 1)
    return c0, c1


def _log_pos(v: float) -> float:
    if v <= 0:
        raise ValueError
    return math.log(v)


@regr(
    "Ajuste exponencial y = a·e^(b·x) (reta em ln y; Y > 0)",
    "ln y = ln a + b·x",
    "expfit({0, 1, 2, 3}, {1, 2.7, 7.4, 20.1})",
    sintaxe="expfit(X, Y, [x])",
)
def expfit(X, Y, v=None):
    x, y = _pares(X, Y)
    c0, c1 = _linearizado(x, y, float, _log_pos, "o ajuste exponencial precisa de Y > 0")
    return sp.Float(math.exp(c0), 15) * sp.exp(sp.Float(c1, 15) * _var(v))


@regr(
    "Ajuste logarítmico y = a + b·ln x (X > 0)",
    "y = a + b·ln x",
    "logfit({1, 2, 4, 8}, {1, 2, 3, 4})",
    sintaxe="logfit(X, Y, [x])",
)
def logfit(X, Y, v=None):
    x, y = _pares(X, Y)
    c0, c1 = _linearizado(x, y, _log_pos, float, "o ajuste logarítmico precisa de X > 0")
    return sp.Float(c0, 15) + sp.Float(c1, 15) * sp.log(_var(v))


@regr(
    "Ajuste de potência y = a·x^b (reta em ln y × ln x; X, Y > 0)",
    "ln y = ln a + b·ln x",
    "powfit({1, 2, 3, 4}, {3, 12, 27, 48})",
    sintaxe="powfit(X, Y, [x])",
)
def powfit(X, Y, v=None):
    x, y = _pares(X, Y)
    c0, c1 = _linearizado(x, y, _log_pos, _log_pos, "o ajuste de potência precisa de X > 0 e Y > 0")
    return sp.Float(math.exp(c0), 15) * _var(v) ** sp.Float(c1, 15)


def r_quadrado(x: list, y: list, previsto: list):
    my = media([float(_valor(v)) for v in y])
    sst = sum((float(_valor(v)) - my) ** 2 for v in y)
    sse = sum((float(_valor(a)) - float(b)) ** 2 for a, b in zip(y, previsto, strict=True))
    if sst == 0:
        raise ValueError("todos os Y são iguais: R² não se aplica")
    return 1 - sse / sst


@regr(
    "Coeficiente de determinação R² de um modelo f(x) para os dados",
    "R² = 1 − Σ(yi − f(xi))² / Σ(yi − ȳ)²",
    "rsquared({1, 2, 3, 4}, {2, 4, 5, 8}, linfit({1, 2, 3, 4}, {2, 4, 5, 8}))",
    sintaxe="rsquared(X, Y, f, [x])",
)
def rsquared(X, Y, f, v=None):
    x, y = _pares(X, Y)
    v = _var(v)
    f = _s(f)
    livres = f.free_symbols - {v}
    if livres:
        raise ValueError(f"f deve depender só de {v} (sobrou {', '.join(map(str, livres))})")
    previsto = [complex(sp.N(f.subs(v, xi))).real for xi in x]
    return sp.Float(r_quadrado(x, y, previsto), 15)


# ---------------------------------------------------------------- inferência


def _eq(nome: str, valor) -> sp.Eq:
    if isinstance(valor, mp.mpf):
        valor = _float(valor)
    return sp.Eq(sp.Symbol(nome), valor, evaluate=False)


def _resultado_teste(r: dict, extras: tuple[str, ...] = ()) -> Lista:
    nome = {"z": "z", "t": "t", "χ²": "chi2"}[r["estatistica"]]
    itens = [_eq(nome, r["valor"])]
    if "gl" in r:
        gl = r["gl"]
        itens.append(_eq("gl", sp.Integer(int(gl)) if gl == int(gl) else gl))
    itens.append(_eq("p", r["p"]))
    for chave, rotulo in (("inclinacao", "b"), ("erro_padrao", "ep")):
        if chave in extras:
            itens.append(_eq(rotulo, r[chave]))
    return Lista(*itens)


def _intervalo(r: dict) -> Lista:
    return Lista(_float(r["inf"]), _float(r["sup"]))


def _num(v, nome):
    with mp.workdps(DPS):
        return _mp(v, nome)


def _amostra(L) -> tuple[mp.mpf, mp.mpf, int]:
    v = _numericos(dados(L, "amostra", 2))
    return _num(media(v), "média"), _num(_raiz(variancia(v)), "s"), len(v)


@infer(
    "Teste z para uma média (σ conhecido): {z, p}. cauda: −1 (<), 0 (≠), 1 (>)",
    "z = (x̄ − μ0)/(σ/√n)",
    "ztest1(52, 50, 6, 36, 1)",
    sintaxe="ztest1(x̄, μ0, σ, n, [cauda=0])",
)
def ztest1(media_, mu0, sigma, n, cauda=0):
    return _resultado_teste(
        inf.z1(
            _num(media_, "x̄"), _num(mu0, "μ0"), _num(sigma, "σ"), _num(n, "n"), _num(cauda, "cauda")
        )
    )


@infer(
    "Teste t para uma média: {t, gl, p}. "
    "Aceita os dados no lugar de x̄, s, n: ttest1(L, μ0, [cauda])",
    "t = (x̄ − μ0)/(s/√n), gl = n − 1",
    "ttest1(10.3, 10, 0.5, 16)",
    sintaxe="ttest1(x̄, μ0, s, n, [cauda=0]) | ttest1(L, μ0, [cauda=0])",
)
def ttest1(*args):
    if args and isinstance(args[0], Lista):
        if len(args) not in (2, 3):
            raise ValueError("use ttest1(L, μ0, [cauda])")
        m, s, n = _amostra(args[0])
        return _resultado_teste(
            inf.t1(m, _num(args[1], "μ0"), s, n, _num(args[2] if len(args) > 2 else 0, "cauda"))
        )
    if len(args) not in (4, 5):
        raise ValueError("use ttest1(x̄, μ0, s, n, [cauda])")
    nums = [_num(a, "argumento") for a in args]
    return _resultado_teste(inf.t1(*nums))


@infer(
    "Teste z para duas médias (σ1, σ2 conhecidos): {z, p}",
    "z = (x̄1 − x̄2)/√(σ1²/n1 + σ2²/n2)",
    "ztest2(5.2, 4.8, 1, 1.2, 40, 50)",
    sintaxe="ztest2(x̄1, x̄2, σ1, σ2, n1, n2, [cauda=0])",
)
def ztest2(m1, m2, s1, s2, n1, n2, cauda=0):
    return _resultado_teste(
        inf.z2(*[_num(a, "argumento") for a in (m1, m2, s1, s2, n1, n2, cauda)])
    )


@infer(
    "Teste t para duas médias (Welch; agrupado=1 supõe variâncias iguais): {t, gl, p}. "
    "Aceita as duas amostras: ttest2(L1, L2, [cauda], [agrupado])",
    "t = (x̄1 − x̄2)/√(s1²/n1 + s2²/n2)",
    "ttest2({5.1, 4.9, 5.6, 5.8}, {4.2, 4.6, 4.1, 4.8})",
    sintaxe=(
        "ttest2(x̄1, x̄2, s1, s2, n1, n2, [cauda], [agrupado]) | ttest2(L1, L2, [cauda], [agrupado])"
    ),
)
def ttest2(*args):
    if len(args) >= 2 and isinstance(args[0], Lista) and isinstance(args[1], Lista):
        if len(args) > 4:
            raise ValueError("use ttest2(L1, L2, [cauda], [agrupado])")
        m1, s1, n1 = _amostra(args[0])
        m2, s2, n2 = _amostra(args[1])
        cauda = _num(args[2], "cauda") if len(args) > 2 else 0
        agrupado = bool(_num(args[3], "agrupado")) if len(args) > 3 else False
        return _resultado_teste(inf.t2(m1, m2, s1, s2, n1, n2, cauda, agrupado))
    if len(args) not in (6, 7, 8):
        raise ValueError("use ttest2(x̄1, x̄2, s1, s2, n1, n2, [cauda], [agrupado])")
    nums = [_num(a, "argumento") for a in args[:7]]
    agrupado = bool(_num(args[7], "agrupado")) if len(args) > 7 else False
    return _resultado_teste(inf.t2(*nums, agrupado=agrupado))


@infer(
    "Teste z para uma proporção (x sucessos em n): {z, p}",
    "z = (p̂ − p0)/√(p0(1 − p0)/n)",
    "proptest1(58, 100, 0.5, 1)",
    sintaxe="proptest1(x, n, p0, [cauda=0])",
)
def proptest1(x, n, p0, cauda=0):
    return _resultado_teste(inf.prop1(*[_num(a, "argumento") for a in (x, n, p0, cauda)]))


@infer(
    "Teste z para duas proporções (proporção combinada): {z, p}",
    "z = (p̂1 − p̂2)/√(p̂(1 − p̂)(1/n1 + 1/n2))",
    "proptest2(45, 100, 30, 100)",
    sintaxe="proptest2(x1, n1, x2, n2, [cauda=0])",
)
def proptest2(x1, n1, x2, n2, cauda=0):
    return _resultado_teste(inf.prop2(*[_num(a, "argumento") for a in (x1, n1, x2, n2, cauda)]))


@infer(
    "Intervalo de confiança z para uma média: {inferior, superior}. C em fração (0.95) ou % (95)",
    "x̄ ± z(α/2)·σ/√n",
    "zint1(52, 6, 36, 0.95)",
    sintaxe="zint1(x̄, σ, n, C)",
)
def zint1(media_, sigma, n, conf):
    return _intervalo(inf.zint1(*[_num(a, "argumento") for a in (media_, sigma, n, conf)]))


@infer(
    "Intervalo de confiança t para uma média. Aceita os dados: tint1(L, C)",
    "x̄ ± t(α/2, n−1)·s/√n",
    "tint1(10.3, 0.5, 16, 0.95)",
    sintaxe="tint1(x̄, s, n, C) | tint1(L, C)",
)
def tint1(*args):
    if args and isinstance(args[0], Lista):
        if len(args) != 2:
            raise ValueError("use tint1(L, C)")
        m, s, n = _amostra(args[0])
        return _intervalo(inf.tint1(m, s, n, _num(args[1], "C")))
    if len(args) != 4:
        raise ValueError("use tint1(x̄, s, n, C)")
    return _intervalo(inf.tint1(*[_num(a, "argumento") for a in args]))


@infer(
    "Intervalo z para a diferença de duas médias (σ conhecidos)",
    "(x̄1 − x̄2) ± z(α/2)·√(σ1²/n1 + σ2²/n2)",
    "zint2(5.2, 4.8, 1, 1.2, 40, 50, 0.95)",
    sintaxe="zint2(x̄1, x̄2, σ1, σ2, n1, n2, C)",
)
def zint2(m1, m2, s1, s2, n1, n2, conf):
    return _intervalo(inf.zint2(*[_num(a, "argumento") for a in (m1, m2, s1, s2, n1, n2, conf)]))


@infer(
    "Intervalo t para a diferença de duas médias (Welch; agrupado=1 supõe variâncias iguais)",
    "(x̄1 − x̄2) ± t(α/2, gl)·√(s1²/n1 + s2²/n2)",
    "tint2(5.35, 4.425, 0.42, 0.33, 4, 4, 0.95)",
    sintaxe="tint2(x̄1, x̄2, s1, s2, n1, n2, C, [agrupado])",
)
def tint2(m1, m2, s1, s2, n1, n2, conf, agrupado=0):
    nums = [_num(a, "argumento") for a in (m1, m2, s1, s2, n1, n2, conf)]
    return _intervalo(inf.tint2(*nums, agrupado=bool(_num(agrupado, "agrupado"))))


@infer(
    "Intervalo de confiança para uma proporção",
    "p̂ ± z(α/2)·√(p̂(1 − p̂)/n)",
    "propint1(58, 100, 0.95)",
    sintaxe="propint1(x, n, C)",
)
def propint1(x, n, conf):
    return _intervalo(inf.propint1(*[_num(a, "argumento") for a in (x, n, conf)]))


@infer(
    "Intervalo de confiança para a diferença de duas proporções",
    "(p̂1 − p̂2) ± z(α/2)·√(p̂1(1 − p̂1)/n1 + p̂2(1 − p̂2)/n2)",
    "propint2(45, 100, 30, 100, 0.95)",
    sintaxe="propint2(x1, n1, x2, n2, C)",
)
def propint2(x1, n1, x2, n2, conf):
    return _intervalo(inf.propint2(*[_num(a, "argumento") for a in (x1, n1, x2, n2, conf)]))


@infer(
    "Teste qui-quadrado de aderência: {chi2, gl, p}. Esperados em contagens ou probabilidades",
    "χ² = Σ (O − E)²/E, gl = k − 1",
    "chi2gof({18, 22, 20, 40}, {0.25, 0.25, 0.25, 0.25})",
)
def chi2gof(observados, esperados):
    o = [_num(v, "observado") for v in _numericos(dados(observados, "observados", 2))]
    e = [_num(v, "esperado") for v in _numericos(dados(esperados, "esperados", 2))]
    return _resultado_teste(inf.chi2_aderencia(o, e))


@infer(
    "Teste qui-quadrado de independência numa tabela de contingência: {chi2, gl, p}",
    "χ² = Σ (O − E)²/E, E = linha·coluna/total, gl = (l − 1)(c − 1)",
    "chi2ind([[20, 30], [30, 20]])",
)
def chi2ind(tabela):
    if not isinstance(tabela, sp.MatrixBase):
        raise ValueError("use uma matriz, como [[20, 30], [30, 20]]")
    return _resultado_teste(
        inf.chi2_independencia(
            [[_num(v, "contagem") for v in tabela.row(i)] for i in range(tabela.rows)]
        )
    )


@infer(
    "Teste t para a inclinação da reta de regressão (H0: β = 0): {t, gl, p, b, ep}",
    "t = b/ep(b), gl = n − 2",
    "slopetest({1, 2, 3, 4, 5}, {2.1, 3.9, 6.2, 7.8, 10.1})",
    sintaxe="slopetest(X, Y, [cauda=0])",
)
def slopetest(X, Y, cauda=0):
    x, y = _pares(X, Y, 3)
    r = inf.inclinacao_teste(
        [_num(v, "X") for v in x], [_num(v, "Y") for v in y], _num(cauda, "cauda")
    )
    return _resultado_teste(r, ("inclinacao", "erro_padrao"))


@infer(
    "Intervalo de confiança para a inclinação da reta de regressão",
    "b ± t(α/2, n−2)·ep(b)",
    "slopeint({1, 2, 3, 4, 5}, {2.1, 3.9, 6.2, 7.8, 10.1}, 0.95)",
)
def slopeint(X, Y, conf):
    x, y = _pares(X, Y, 3)
    return _intervalo(
        inf.inclinacao_intervalo(
            [_num(v, "X") for v in x], [_num(v, "Y") for v in y], _num(conf, "C")
        )
    )
