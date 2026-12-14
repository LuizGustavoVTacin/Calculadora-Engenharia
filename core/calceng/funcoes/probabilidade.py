"""Probabilidade e estatística, segunda parte: contagem, Bayes, variáveis aleatórias discretas,
números aleatórios, mais distribuições (uniforme, gama, beta, Weibull, lognormal,
hipergeométrica, binomial negativa), mais medidas descritivas e mais testes (pareado, ANOVA,
variâncias, normalidade, correlação) e tamanho de amostra.
"""

from __future__ import annotations

import random

import mpmath as mp
import sympy as sp

from calceng.distribuicoes import CONTINUAS, DISCRETAS, DPS, chi2_sf, f_sf, inversa, t_cdf, validar
from calceng.funcoes.estatistica import (
    _eq,
    _float,
    _mp,
    _numericos,
    _raiz,
    _valor,
    dados,
    media,
    quantil,
    quartis,
    variancia,
)
from calceng.inferencia import _cauda, _conf, z_critico
from calceng.lista import Lista
from calceng.registro import funcao

_s = sp.sympify
range_py = range  # o range do Python, antes de a calculadora definir o seu


def prob(descricao: str, formula: str, exemplo: str, **kw):
    return funcao("Probabilidade", descricao, formula, exemplo=exemplo, **kw)


def dist(descricao: str, formula: str, exemplo: str, **kw):
    return funcao("Distribuições", descricao, formula, exemplo=exemplo, por_elemento=True, **kw)


def estat(descricao: str, formula: str, exemplo: str, **kw):
    return funcao("Estatística", descricao, formula, exemplo=exemplo, **kw)


def infer(descricao: str, formula: str, exemplo: str, **kw):
    return funcao("Inferência", descricao, formula, exemplo=exemplo, **kw)


def _inteiro(v, nome: str, minimo: int = 0) -> int:
    v = _s(v)
    if not (v.is_number and v.is_integer and v >= minimo):
        raise ValueError(f"{nome} deve ser um inteiro ≥ {minimo}")
    return int(v)


def _reais(lista, nome: str, minimo: int = 1) -> list:
    return _numericos(dados(lista, nome, minimo), nome)


def _probabilidades(lista, nome: str = "as probabilidades") -> list:
    p = _reais(lista, nome)
    if any(_valor(v) < 0 for v in p):
        raise ValueError(f"{nome} não podem ser negativas")
    return p


# ---------------------------------------------------------------- contagem e Bayes


@prob("Arranjos (permutações) de n elementos tomados k a k", "n!/(n − k)!", "perm(5, 2)")
def perm(n, k):
    n, k = _s(n), _s(k)
    if n.is_number and k.is_number:
        n, k = _inteiro(n, "n"), _inteiro(k, "k")
        return sp.Integer(0) if k > n else sp.ff(n, k)
    return sp.ff(n, k)


@prob("Combinações de n elementos tomados k a k", "n!/(k!·(n − k)!)", "comb(5, 2)")
def comb(n, k):
    return sp.binomial(_s(n), _s(k))


@prob(
    "Permutações com repetição: n objetos com grupos de iguais {n1, n2, …}",
    "n!/(n1!·n2!·…)",
    "permrep({3, 2, 1})",
)
def permrep(grupos):
    g = [_inteiro(v, "cada grupo") for v in dados(grupos, "permrep")]
    return sp.factorial(sum(g)) / sp.Mul(*[sp.factorial(v) for v in g])


@prob(
    "Combinações com repetição de n tipos, k a k",
    "C(n + k − 1, k)",
    "combrep(3, 2)",
)
def combrep(n, k):
    return sp.binomial(_s(n) + _s(k) - 1, _s(k))


@prob(
    "Teorema de Bayes: probabilidades a posteriori das hipóteses, dadas as a priori P(Hi) e "
    "as verossimilhanças P(E|Hi)",
    "P(Hi|E) = P(Hi)·P(E|Hi) / Σ P(Hj)·P(E|Hj)",
    "bayes({0.01, 0.99}, {0.95, 0.05})",
    sintaxe="bayes({P(Hi)}, {P(E|Hi)})",
)
def bayes(priori, verossimilhanca):
    p, v = _probabilidades(priori, "as a priori"), _probabilidades(verossimilhanca)
    if len(p) != len(v):
        raise ValueError("as duas listas devem ter o mesmo tamanho")
    total = sp.Add(*[a * b for a, b in zip(p, v, strict=True)])
    if total == 0:
        raise ValueError("o evento tem probabilidade zero")
    return Lista(*[sp.simplify(a * b / total) for a, b in zip(p, v, strict=True)])


@prob(
    "Probabilidade total do evento E",
    "P(E) = Σ P(Hi)·P(E|Hi)",
    "totalprob({0.3, 0.7}, {0.9, 0.2})",
)
def totalprob(priori, verossimilhanca):
    p, v = _probabilidades(priori, "as a priori"), _probabilidades(verossimilhanca)
    if len(p) != len(v):
        raise ValueError("as duas listas devem ter o mesmo tamanho")
    return sp.Add(*[a * b for a, b in zip(p, v, strict=True)])


def _va(valores, probs) -> tuple[list, list]:
    x, p = _reais(valores, "os valores"), _probabilidades(probs)
    if len(x) != len(p):
        raise ValueError("valores e probabilidades devem ter o mesmo tamanho")
    total = sp.Add(*[_s(v) for v in p])
    if abs(float(sp.N(total)) - 1) > 1e-9:
        raise ValueError(f"as probabilidades devem somar 1 (somam {sp.N(total, 6)})")
    return x, p


@prob(
    "Valor esperado de uma variável aleatória discreta",
    "E[X] = Σ xi·pi",
    "expect({0, 1, 2}, {1/4, 1/2, 1/4})",
    sintaxe="expect({xi}, {pi})",
)
def expect(valores, probs):
    x, p = _va(valores, probs)
    return sp.Add(*[a * b for a, b in zip(x, p, strict=True)])


@prob(
    "Variância de uma variável aleatória discreta",
    "Var[X] = Σ (xi − μ)²·pi",
    "rvvar({0, 1, 2}, {1/4, 1/2, 1/4})",
    sintaxe="rvvar({xi}, {pi})",
)
def rvvar(valores, probs):
    x, p = _va(valores, probs)
    mu = sp.Add(*[a * b for a, b in zip(x, p, strict=True)])
    return sp.simplify(sp.Add(*[(a - mu) ** 2 * b for a, b in zip(x, p, strict=True)]))


@prob(
    "Desvio padrão de uma variável aleatória discreta",
    "σ = √Var[X]",
    "rvstd({0, 1, 2}, {1/4, 1/2, 1/4})",
    sintaxe="rvstd({xi}, {pi})",
)
def rvstd(valores, probs):
    return sp.sqrt(rvvar(valores, probs))


@prob(
    "Probabilidade da união de dois eventos (independentes se P(A∩B) não for dada)",
    "P(A ∪ B) = P(A) + P(B) − P(A ∩ B)",
    "punion(0.5, 0.4)",
    sintaxe="punion(P(A), P(B), [P(A∩B)])",
)
def punion(pa, pb, pab=None):
    pa, pb = _s(pa), _s(pb)
    return pa + pb - (pa * pb if pab is None else _s(pab))


# ---------------------------------------------------------------- aleatórios

_GERADOR = random.Random()


def _quantos(n) -> int | None:
    if n is None:
        return None
    n = _inteiro(n, "n", 1)
    if n > 100_000:
        raise ValueError("n grande demais (máximo 100000)")
    return n


def _sorteios(n, um):
    n = _quantos(n)
    return um() if n is None else Lista(*[um() for _ in range_py(n)])


@prob(
    "Fixa a semente dos números aleatórios (para repetir os mesmos sorteios)",
    "",
    "randseed(42)",
)
def randseed(semente):
    _GERADOR.seed(_inteiro(semente, "a semente"))
    return _s(semente)


@prob(
    "Número aleatório uniforme em [0, 1), ou uma lista de n deles",
    "",
    "rand()",
    sintaxe="rand([n])",
)
def rand(n=None):
    return _sorteios(n, lambda: sp.Float(_GERADOR.random(), 15))


@prob(
    "Inteiro aleatório de a até b (inclusive), ou uma lista de n deles",
    "",
    "randint(1, 6)",
    sintaxe="randint(a, b, [n])",
)
def randint(a, b, n=None):
    a, b = _inteiro(a, "a", -(10**18)), _inteiro(b, "b", -(10**18))
    if a > b:
        raise ValueError("use a ≤ b")
    return _sorteios(n, lambda: sp.Integer(_GERADOR.randint(a, b)))


@prob(
    "Número aleatório com distribuição normal, ou uma lista de n deles",
    "",
    "randnorm(0, 1)",
    sintaxe="randnorm([μ=0], [σ=1], [n])",
)
def randnorm(mu=0, sigma=1, n=None):
    mu, sigma = float(_mp(mu, "μ")), float(_mp(sigma, "σ"))
    if sigma <= 0:
        raise ValueError("σ deve ser positivo")
    return _sorteios(n, lambda: sp.Float(_GERADOR.gauss(mu, sigma), 15))


@prob(
    "Sorteia k elementos da lista, sem reposição",
    "",
    "randsample({1, 2, 3, 4, 5}, 2)",
)
def randsample(lista, k):
    v = dados(lista, "randsample")
    k = _inteiro(k, "k", 1)
    if k > len(v):
        raise ValueError("k não pode passar do tamanho da lista (sorteio sem reposição)")
    return Lista(*_GERADOR.sample(v, k))


@prob("Embaralha a lista", "", "shuffle({1, 2, 3, 4})")
def shuffle(lista):
    v = dados(lista, "shuffle")
    _GERADOR.shuffle(v)
    return Lista(*v)


# ---------------------------------------------------------------- distribuições


def _continua(nome: str, qual: str, x, *params):
    with mp.workdps(DPS):
        valores = [_mp(a) for a in (x, *params)]
        validar(nome, valores[1:])
        return _float(getattr(CONTINUAS[nome], qual)(*valores))


def _inversa(nome: str, p, *params):
    with mp.workdps(DPS):
        ps = [_mp(a, "parâmetro") for a in params]
        validar(nome, ps)
        return _float(inversa(CONTINUAS[nome], _mp(p, "p"), *ps))


def _discreta(nome: str, qual: str, k, *params):
    with mp.workdps(DPS):
        ps = [_mp(a, "parâmetro") for a in params]
        validar(nome, ps)
        k = _mp(k, "k")
        if qual == "pmf" and k != int(k):
            return sp.Integer(0)
        return _float(getattr(DISCRETAS[nome], qual)(k, *ps))


def _inversa_discreta(nome: str, p, *params):
    """Menor k com P(X ≤ k) ≥ p."""
    with mp.workdps(DPS):
        ps = [_mp(a, "parâmetro") for a in params]
        validar(nome, ps)
        p = _mp(p, "p")
        if not 0 < p < 1:
            raise ValueError("a probabilidade deve estar entre 0 e 1 (exclusive)")
        d = DISCRETAS[nome]
        k = d.faixa(*ps)[0]
        for _ in range_py(1_000_000):
            if d.cdf(k, *ps) >= p:
                return sp.Integer(k)
            k += 1
        raise ValueError("não consegui inverter a distribuição")


@dist("Densidade uniforme em [a, b]", "1/(b − a)", "unifpdf(0.3, 0, 1)")
def unifpdf(x, a, b):
    return _continua("uniforme", "pdf", x, a, b)


@dist("Uniforme acumulada P(X ≤ x)", "(x − a)/(b − a)", "unifcdf(0.3, 0, 1)")
def unifcdf(x, a, b):
    return _continua("uniforme", "cdf", x, a, b)


@dist("Inversa da uniforme", "a + p·(b − a)", "unifinv(0.3, 2, 6)")
def unifinv(p, a, b):
    return _inversa("uniforme", p, a, b)


@dist(
    "Densidade gama (forma k, escala θ)",
    "x^(k−1)·e^(−x/θ) / (Γ(k)·θ^k)",
    "gammapdf(2, 3, 1)",
)
def gammapdf(x, k, theta):
    return _continua("gama", "pdf", x, k, theta)


@dist("Gama acumulada P(X ≤ x)", "γ(k, x/θ)/Γ(k)", "gammacdf(2, 3, 1)")
def gammacdf(x, k, theta):
    return _continua("gama", "cdf", x, k, theta)


@dist("Inversa da gama", "x com P(X ≤ x) = p", "gammainv(0.5, 3, 1)")
def gammainv(p, k, theta):
    return _inversa("gama", p, k, theta)


@dist("Densidade beta (α, β) em [0, 1]", "x^(α−1)·(1 − x)^(β−1)/B(α, β)", "betapdf(0.5, 2, 3)")
def betapdf(x, a, b):
    return _continua("beta", "pdf", x, a, b)


@dist("Beta acumulada P(X ≤ x)", "I(x; α, β)", "betacdf(0.5, 2, 3)")
def betacdf(x, a, b):
    return _continua("beta", "cdf", x, a, b)


@dist("Inversa da beta", "x com P(X ≤ x) = p", "betainv(0.5, 2, 3)")
def betainv(p, a, b):
    return _inversa("beta", p, a, b)


@dist(
    "Densidade de Weibull (forma k, escala λ): tempos de vida e confiabilidade",
    "k/λ·(x/λ)^(k−1)·e^(−(x/λ)^k)",
    "weibullpdf(1, 2, 1)",
)
def weibullpdf(x, k, lam):
    return _continua("weibull", "pdf", x, k, lam)


@dist("Weibull acumulada P(X ≤ x)", "1 − e^(−(x/λ)^k)", "weibullcdf(1, 2, 1)")
def weibullcdf(x, k, lam):
    return _continua("weibull", "cdf", x, k, lam)


@dist("Inversa da Weibull", "λ·(−ln(1 − p))^(1/k)", "weibullinv(0.5, 2, 1)")
def weibullinv(p, k, lam):
    return _inversa("weibull", p, k, lam)


@dist(
    "Densidade lognormal (μ e σ são os do logaritmo)",
    "φ((ln x − μ)/σ)/(x·σ)",
    "lognpdf(1, 0, 1)",
)
def lognpdf(x, mu=0, sigma=1):
    return _continua("lognormal", "pdf", x, mu, sigma)


@dist("Lognormal acumulada P(X ≤ x)", "Φ((ln x − μ)/σ)", "logncdf(2, 0, 1)")
def logncdf(x, mu=0, sigma=1):
    return _continua("lognormal", "cdf", x, mu, sigma)


@dist("Inversa da lognormal", "e^(μ + σ·Φ⁻¹(p))", "logninv(0.5, 0, 1)")
def logninv(p, mu=0, sigma=1):
    return _inversa("lognormal", p, mu, sigma)


@dist("Inversa da Rayleigh", "σ·√(−2·ln(1 − p))", "rayleighinv(0.5, 1)")
def rayleighinv(p, sigma):
    return _inversa("rayleigh", p, sigma)


@dist(
    "Hipergeométrica P(X = k): k sucessos numa amostra de n, sem reposição, de uma população "
    "de N com K sucessos",
    "C(K, k)·C(N − K, n − k)/C(N, n)",
    "hypgeopdf(1, 50, 5, 10)",
    sintaxe="hypgeopdf(k, N, K, n)",
)
def hypgeopdf(k, pop, suc, n):
    return _discreta("hipergeometrica", "pmf", k, pop, suc, n)


@dist(
    "Hipergeométrica acumulada P(X ≤ k)",
    "Σ P(X = i), i ≤ k",
    "hypgeocdf(1, 50, 5, 10)",
    sintaxe="hypgeocdf(k, N, K, n)",
)
def hypgeocdf(k, pop, suc, n):
    return _discreta("hipergeometrica", "cdf", k, pop, suc, n)


@dist(
    "Binomial negativa P(X = k): k fracassos antes do r-ésimo sucesso",
    "C(k + r − 1, k)·p^r·(1 − p)^k",
    "nbinpdf(3, 2, 0.5)",
)
def nbinpdf(k, r, p):
    return _discreta("binomial_negativa", "pmf", k, r, p)


@dist("Binomial negativa acumulada P(X ≤ k)", "I(p; r, k + 1)", "nbincdf(3, 2, 0.5)")
def nbincdf(k, r, p):
    return _discreta("binomial_negativa", "cdf", k, r, p)


@dist(
    "Inversa da binomial: menor k com P(X ≤ k) ≥ prob",
    "",
    "binominv(0.5, 10, 0.3)",
    sintaxe="binominv(prob, n, p)",
)
def binominv(prob_, n, p):
    return _inversa_discreta("binomial", prob_, n, p)


@dist(
    "Inversa da Poisson: menor k com P(X ≤ k) ≥ prob",
    "",
    "poissinv(0.5, 3)",
    sintaxe="poissinv(prob, λ)",
)
def poissinv(prob_, lam):
    return _inversa_discreta("poisson", prob_, lam)


# ---------------------------------------------------------------- descritiva


@estat("Média geométrica (valores positivos)", "(Π xi)^(1/n)", "gmean({1, 2, 4})")
def gmean(lista):
    v = _reais(lista, "gmean")
    if any(_valor(x) <= 0 for x in v):
        raise ValueError("gmean: os valores devem ser positivos")
    return sp.simplify(sp.Mul(*v) ** sp.Rational(1, len(v)))


@estat("Média harmônica (valores positivos)", "n / Σ (1/xi)", "hmean({1, 2, 4})")
def hmean(lista):
    v = _reais(lista, "hmean")
    if any(_valor(x) <= 0 for x in v):
        raise ValueError("hmean: os valores devem ser positivos")
    return len(v) / sp.Add(*[1 / _s(x) for x in v])


@estat("Valor eficaz (média quadrática)", "√(Σ xi²/n)", "rms({3, 4})")
def rms(lista):
    v = _reais(lista, "rms")
    return sp.sqrt(sp.Add(*[_s(x) ** 2 for x in v]) / len(v))


@estat("Amplitude dos dados", "máx − mín", "range({3, 1, 4, 1, 5})")
def range(lista):  # noqa: A001  (nome da calculadora)
    v = _reais(lista, "range")
    return max(v, key=_valor) - min(v, key=_valor)


@estat("Coeficiente de variação (desvio padrão amostral sobre a média)", "s/x̄", "cv({2, 4, 6})")
def cv(lista):
    v = _reais(lista, "cv", 2)
    m = media(v)
    if m == 0:
        raise ValueError("cv: a média é zero")
    return sp.simplify(_raiz(variancia(v)) / m)


@estat("Desvio médio absoluto (em torno da média)", "Σ |xi − x̄|/n", "mad({1, 2, 3, 6})")
def mad(lista):
    v = _reais(lista, "mad")
    m = media(v)
    return sp.Add(*[sp.Abs(x - m) for x in v]) / len(v)


@estat("Erro padrão da média", "s/√n", "sem({2, 4, 6, 8})")
def sem(lista):
    v = _reais(lista, "sem", 2)
    return _raiz(variancia(v)) / sp.sqrt(len(v))


@estat(
    "Resumo de cinco números: {mín, Q1, mediana, Q3, máx}",
    "quartis pela mediana de cada metade",
    "fivenum({1, 2, 3, 4, 5, 6, 7, 8})",
)
def fivenum(lista):
    v = _reais(lista, "fivenum", 2)
    q1, q2, q3 = quartis(v)
    return Lista(min(v, key=_valor), q1, q2, q3, max(v, key=_valor))


@estat(
    "Valores discrepantes pela regra de 1,5·IQR",
    "fora de [Q1 − 1,5·IQR, Q3 + 1,5·IQR]",
    "outliers({1, 2, 3, 4, 5, 40})",
)
def outliers(lista):
    v = _reais(lista, "outliers", 4)
    q1, _, q3 = quartis(v)
    lo, hi = q1 - sp.Rational(3, 2) * (q3 - q1), q3 + sp.Rational(3, 2) * (q3 - q1)
    return Lista(*[x for x in v if _valor(x) < _valor(lo) or _valor(x) > _valor(hi)])


@estat(
    "Média aparada: descarta a fração p dos dados (metade de cada lado)",
    "média do miolo dos dados ordenados",
    "trimmean({1, 2, 3, 4, 100}, 0.4)",
)
def trimmean(lista, p):
    v = sorted(_reais(lista, "trimmean"), key=_valor)
    p = float(_mp(p, "p"))
    if not 0 <= p < 1:
        raise ValueError("p deve estar entre 0 e 1")
    corte = int(len(v) * p / 2)
    return media(v[corte : len(v) - corte])


@estat(
    "Percentil p (0 a 100) dos dados, com interpolação linear",
    "quantil de ordem p/100",
    "percentile({1, 2, 3, 4, 5}, 90)",
)
def percentile(lista, p):
    v = _reais(lista, "percentile")
    p = _s(p)
    if not (p.is_number and 0 <= p <= 100):
        raise ValueError("o percentil deve estar entre 0 e 100")
    return quantil(v, p / 100)


@estat(
    "Posto percentual de x: fração dos dados menores ou iguais a x, em %",
    "100·#{xi ≤ x}/n",
    "percentrank({1, 2, 3, 4, 5}, 4)",
)
def percentrank(lista, x):
    v = _reais(lista, "percentrank")
    x = _valor(_s(x))
    return sp.Rational(100 * sum(1 for a in v if _valor(a) <= x), len(v))


@estat("Somas acumuladas", "{x1, x1 + x2, …}", "cumsum({1, 2, 3, 4})")
def cumsum(lista):
    total, saida = sp.Integer(0), []
    for x in dados(lista, "cumsum"):
        total += x
        saida.append(total)
    return Lista(*saida)


@estat("Diferenças entre elementos vizinhos", "{x2 − x1, x3 − x2, …}", "deltalist({1, 4, 9, 16})")
def deltalist(lista):
    v = dados(lista, "deltalist", 2)
    return Lista(*[b - a for a, b in zip(v, v[1:], strict=False)])


@estat(
    "Padroniza os dados (escores z com a média e o desvio amostral da própria lista)",
    "(xi − x̄)/s",
    "standardize({2, 4, 6})",
)
def standardize(lista):
    v = _reais(lista, "standardize", 2)
    m, s = media(v), _raiz(variancia(v))
    if s == 0:
        raise ValueError("standardize: todos os valores são iguais")
    return Lista(*[sp.simplify((x - m) / s) for x in v])


@estat(
    "Tabela de frequências: uma linha [valor, frequência, frequência relativa] por valor",
    "",
    "freqtable({1, 2, 2, 3, 3, 3})",
)
def freqtable(lista):
    v = _reais(lista, "freqtable")
    contagem: dict = {}
    for x in v:
        contagem[x] = contagem.get(x, 0) + 1
    chaves = sorted(contagem, key=_valor)
    return sp.Matrix([[k, contagem[k], sp.Rational(contagem[k], len(v))] for k in chaves])


@estat(
    "Distribuição em classes: uma linha [limite inferior, limite superior, frequência] por "
    "classe (a última inclui o máximo)",
    "k classes de mesma largura entre o mínimo e o máximo",
    "histcounts({1, 2, 2, 3, 5, 8, 9, 10}, 3)",
)
def histcounts(lista, classes):
    v = sorted(_reais(lista, "histcounts", 2), key=_valor)
    k = _inteiro(classes, "o número de classes", 1)
    if k > 1000:
        raise ValueError("classes demais (máximo 1000)")
    lo, hi = _s(v[0]), _s(v[-1])
    if lo == hi:
        raise ValueError("histcounts: todos os valores são iguais")
    largura = (hi - lo) / k
    freq = [0] * k
    for x in v:
        freq[min(int(sp.floor((x - lo) / largura)), k - 1)] += 1
    return sp.Matrix([[lo + i * largura, lo + (i + 1) * largura, freq[i]] for i in range_py(k)])


@estat(
    "Média móvel simples de k termos",
    "média de cada janela de k valores seguidos",
    "movavg({1, 2, 3, 4, 5}, 3)",
)
def movavg(lista, k):
    v = dados(lista, "movavg")
    k = _inteiro(k, "k", 1)
    if k > len(v):
        raise ValueError("k não pode passar do tamanho da lista")
    return Lista(*[sp.Add(*v[i : i + k]) / k for i in range_py(len(v) - k + 1)])


def _postos(v: list) -> list:
    ordem = sorted(range_py(len(v)), key=lambda i: _valor(v[i]))
    postos = [sp.Integer(0)] * len(v)
    i = 0
    while i < len(v):
        j = i
        while j + 1 < len(v) and _valor(v[ordem[j + 1]]) == _valor(v[ordem[i]]):
            j += 1
        for k in ordem[i : j + 1]:
            postos[k] = sp.Rational(i + j + 2, 2)  # empates recebem o posto médio
        i = j + 1
    return postos


@estat(
    "Postos dos dados (1 = menor); empates recebem o posto médio",
    "",
    "ranks({10, 30, 20, 20})",
)
def ranks(lista):
    return Lista(*_postos(_reais(lista, "ranks")))


def _pearson(x: list, y: list):
    mx, my = media(x), media(y)
    sxy = sp.Add(*[(a - mx) * (b - my) for a, b in zip(x, y, strict=True)])
    sxx = sp.Add(*[(a - mx) ** 2 for a in x])
    syy = sp.Add(*[(b - my) ** 2 for b in y])
    if sxx == 0 or syy == 0:
        raise ValueError("uma das listas é constante: a correlação não existe")
    return sp.simplify(sxy / sp.sqrt(sxx * syy))


def _par(xl, yl, nome: str, minimo: int = 3) -> tuple[list, list]:
    x, y = _reais(xl, nome, minimo), _reais(yl, nome, minimo)
    if len(x) != len(y):
        raise ValueError(f"{nome}: X tem {len(x)} valores e Y tem {len(y)}")
    return x, y


@estat(
    "Correlação de postos de Spearman",
    "Pearson aplicado aos postos de X e de Y",
    "spearman({1, 2, 3, 4}, {1, 4, 9, 20})",
)
def spearman(xl, yl):
    x, y = _par(xl, yl, "spearman")
    return _pearson(_postos(x), _postos(y))


# ---------------------------------------------------------------- inferência


def _p_t(t, gl, cauda):
    if cauda == -1:
        return t_cdf(t, gl)
    if cauda == 1:
        return t_cdf(-t, gl)
    return 2 * t_cdf(-abs(t), gl)


def _mpf(v) -> mp.mpf:
    return mp.mpf(sp.N(_s(v), DPS + 5))


@infer(
    "Teste t pareado (antes × depois): {t, gl, p}. cauda: −1 (<), 0 (≠), 1 (>)",
    "t = d̄/(s_d/√n), com d = L1 − L2",
    "ttestpaired({12, 15, 11, 14}, {10, 14, 10, 11})",
    sintaxe="ttestpaired(L1, L2, [cauda=0])",
)
def ttestpaired(l1, l2, cauda=0):
    x, y = _par(l1, l2, "ttestpaired", 2)
    d = [a - b for a, b in zip(x, y, strict=True)]
    with mp.workdps(DPS):
        c = _cauda(_mp(cauda, "cauda"))
        s = _mpf(_raiz(variancia(d)))
        if s == 0:
            raise ValueError("as diferenças são todas iguais: o teste não se aplica")
        n = len(d)
        t = _mpf(media(d)) / (s / mp.sqrt(n))
        return Lista(_eq("t", t), _eq("gl", sp.Integer(n - 1)), _eq("p", _p_t(t, n - 1, c)))


@infer(
    "ANOVA de um fator: compara as médias de dois ou mais grupos. {F, gl1, gl2, p}",
    "F = (SQ entre/(k − 1)) / (SQ dentro/(N − k))",
    "anova1({5, 6, 7}, {8, 9, 10}, {5, 5, 6})",
    sintaxe="anova1(L1, L2, …)",
)
def anova1(*grupos):
    if len(grupos) < 2:
        raise ValueError("anova1: são necessários pelo menos 2 grupos")
    gs = [_reais(g, "anova1", 2) for g in grupos]
    with mp.workdps(DPS):
        todos = [x for g in gs for x in g]
        geral = _mpf(media(todos))
        entre = mp.fsum(len(g) * (_mpf(media(g)) - geral) ** 2 for g in gs)
        dentro = mp.fsum((len(g) - 1) * _mpf(variancia(g)) for g in gs)
        gl1, gl2 = len(gs) - 1, len(todos) - len(gs)
        if dentro == 0:
            raise ValueError("não há variação dentro dos grupos: F é indefinido")
        f = (entre / gl1) / (dentro / gl2)
        return Lista(
            _eq("F", f), _eq("gl1", sp.Integer(gl1)), _eq("gl2", sp.Integer(gl2)),
            _eq("p", f_sf(f, gl1, gl2)),
        )  # fmt: skip


@infer(
    "Teste qui-quadrado para uma variância: {chi2, gl, p}. cauda: −1 (<), 0 (≠), 1 (>)",
    "χ² = (n − 1)·s²/σ0²",
    "vartest1({4.1, 3.9, 4.3, 4.0, 3.7}, 0.01)",
    sintaxe="vartest1(L, σ0², [cauda=0])",
)
def vartest1(lista, var0, cauda=0):
    v = _reais(lista, "vartest1", 2)
    with mp.workdps(DPS):
        c = _cauda(_mp(cauda, "cauda"))
        v0 = _mp(var0, "σ0²")
        if v0 <= 0:
            raise ValueError("σ0² deve ser positivo")
        gl = len(v) - 1
        q = gl * _mpf(variancia(v)) / v0
        sup = chi2_sf(q, gl)
        p = sup if c == 1 else 1 - sup if c == -1 else 2 * min(sup, 1 - sup)
        return Lista(_eq("chi2", q), _eq("gl", sp.Integer(gl)), _eq("p", p))


@infer(
    "Teste F para duas variâncias: {F, gl1, gl2, p}. cauda: −1 (<), 0 (≠), 1 (>)",
    "F = s1²/s2²",
    "ftest2({5, 7, 9, 6}, {6, 6.5, 7, 6.2})",
    sintaxe="ftest2(L1, L2, [cauda=0])",
)
def ftest2(l1, l2, cauda=0):
    x, y = _reais(l1, "ftest2", 2), _reais(l2, "ftest2", 2)
    with mp.workdps(DPS):
        c = _cauda(_mp(cauda, "cauda"))
        v1, v2 = _mpf(variancia(x)), _mpf(variancia(y))
        if v1 == 0 or v2 == 0:
            raise ValueError("uma das amostras não varia: F é indefinido")
        f, gl1, gl2 = v1 / v2, len(x) - 1, len(y) - 1
        sup = f_sf(f, gl1, gl2)
        p = sup if c == 1 else 1 - sup if c == -1 else 2 * min(sup, 1 - sup)
        return Lista(
            _eq("F", f), _eq("gl1", sp.Integer(gl1)), _eq("gl2", sp.Integer(gl2)), _eq("p", p)
        )


@infer(
    "Intervalo de confiança para a variância (população normal): {inferior, superior}",
    "(n − 1)·s²/χ²(1 − α/2) a (n − 1)·s²/χ²(α/2)",
    "varint1({4.1, 3.9, 4.3, 4.0, 3.7}, 0.95)",
    sintaxe="varint1(L, confiança)",
)
def varint1(lista, conf):
    v = _reais(lista, "varint1", 2)
    with mp.workdps(DPS):
        c = _conf(_mp(conf, "confiança"))
        gl = len(v) - 1
        soma = gl * _mpf(variancia(v))
        chi = CONTINUAS["chi2"]
        return Lista(
            _float(soma / inversa(chi, (1 + c) / 2, gl)),
            _float(soma / inversa(chi, (1 - c) / 2, gl)),
        )


@infer(
    "Teste de correlação (H0: ρ = 0): {r, t, gl, p}",
    "t = r·√((n − 2)/(1 − r²))",
    "corrtest({1, 2, 3, 4, 5}, {2, 4, 5, 4, 6})",
    sintaxe="corrtest(X, Y, [cauda=0])",
)
def corrtest(xl, yl, cauda=0):
    x, y = _par(xl, yl, "corrtest")
    with mp.workdps(DPS):
        c = _cauda(_mp(cauda, "cauda"))
        r = _mpf(_pearson(x, y))
        gl = len(x) - 2
        if abs(r) >= 1:
            raise ValueError("correlação perfeita (|r| = 1): o teste não se aplica")
        t = r * mp.sqrt(gl / (1 - r * r))
        return Lista(_eq("r", r), _eq("t", t), _eq("gl", sp.Integer(gl)), _eq("p", _p_t(t, gl, c)))


@infer(
    "Teste de normalidade de Jarque-Bera (H0: os dados são normais): {JB, p}",
    "JB = n/6·(S² + (K − 3)²/4), comparado à χ² com 2 gl",
    "jbtest({2.1, 2.5, 3.0, 3.2, 3.6, 4.1, 4.4, 5.0})",
)
def jbtest(lista):
    v = _reais(lista, "jbtest", 4)
    with mp.workdps(DPS):
        x = [_mpf(a) for a in v]
        n = len(x)
        m = mp.fsum(x) / n
        m2, m3, m4 = (mp.fsum((a - m) ** k for a in x) / n for k in (2, 3, 4))
        if m2 == 0:
            raise ValueError("jbtest: todos os valores são iguais")
        jb = mp.mpf(n) / 6 * ((m3 / m2 ** mp.mpf("1.5")) ** 2 + (m4 / m2**2 - 3) ** 2 / 4)
        return Lista(_eq("JB", jb), _eq("p", chi2_sf(jb, 2)))


@infer(
    "Tamanho da amostra para estimar uma média com margem de erro E (σ conhecido)",
    "n = (z·σ/E)², arredondado para cima",
    "nmean(15, 3, 0.95)",
    sintaxe="nmean(σ, E, confiança)",
)
def nmean(sigma, erro, conf):
    with mp.workdps(DPS):
        s, e = _mp(sigma, "σ"), _mp(erro, "E")
        if s <= 0 or e <= 0:
            raise ValueError("σ e E devem ser positivos")
        return sp.Integer(int(mp.ceil((z_critico(_conf(_mp(conf, "confiança"))) * s / e) ** 2)))


@infer(
    "Tamanho da amostra para estimar uma proporção com margem de erro E (p = 0,5 é o pior caso)",
    "n = z²·p·(1 − p)/E², arredondado para cima",
    "nprop(0.5, 0.03, 0.95)",
    sintaxe="nprop(p, E, confiança)",
)
def nprop(p, erro, conf):
    with mp.workdps(DPS):
        p, e = _mp(p, "p"), _mp(erro, "E")
        if not 0 < p < 1 or e <= 0:
            raise ValueError("use 0 < p < 1 e E positivo")
        z = z_critico(_conf(_mp(conf, "confiança")))
        return sp.Integer(int(mp.ceil(z * z * p * (1 - p) / (e * e))))
