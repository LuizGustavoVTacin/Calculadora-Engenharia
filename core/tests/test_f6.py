"""F6 — Estatística: descritiva, distribuições, regressão, inferência e o painel.

Além dos valores de tabela (t, χ², F, z), os testes usam identidades entre distribuições
que conferem as implementações umas pelas outras: t com ν = 1 é Cauchy, F(1, ν) = t²,
χ² com k = 2 é exponencial, Rice com ν = 0 é Rayleigh.
"""

import json
import math

import pytest
import sympy as sp

from calceng import api
from calceng.estatistica import duas_variaveis, inferencia, ler_dados, probabilidade, uma_variavel
from calceng.motor import Opcoes, avaliar
from calceng.sessao import Sessao


def cas(expr: str, sessao: Sessao | None = None):
    s = sessao if sessao is not None else Sessao()
    r = avaliar(expr, Opcoes(), s)
    assert r.ok, f"{expr}: {r.erro}"
    return s.ans


def num(expr: str) -> float:
    return float(sp.N(cas(expr), 20))


def erro(expr: str) -> str:
    r = avaliar(expr, Opcoes())
    assert not r.ok, f"{expr} deveria falhar"
    return r.erro


def campos(lista) -> dict:
    return {str(e.lhs): float(e.rhs) for e in lista.args}


# ---------------------------------------------------------------- descritiva


def test_medidas_exatas():
    assert cas("mean({1, 2, 3, 4})") == sp.Rational(5, 2)
    assert cas("mean({1, 2, 3}, {1, 1, 2})") == sp.Rational(9, 4)
    dados = "{2, 4, 4, 4, 5, 5, 7, 9}"
    assert cas(f"pvariance({dados})") == 4 and cas(f"pstddev({dados})") == 2
    assert cas(f"variance({dados})") == sp.Rational(32, 7)
    assert cas(f"stddev({dados})") == sp.sqrt(sp.Rational(32, 7))
    assert cas("median({3, 1, 4, 1, 5})") == 3
    assert cas("median({1, 2}, {3, 1})") == 1
    assert list(cas("mode({1, 2, 2, 3, 3})").args) == [2, 3]


def test_quartis_e_quantis():
    # mediana de cada metade (HP Prime / TI)
    assert list(cas("quartiles({1, 2, 3, 4, 5, 6, 7, 8})").args) == [
        sp.Rational(5, 2),
        sp.Rational(9, 2),
        sp.Rational(13, 2),
    ]
    assert list(cas("quartiles({1, 2, 3, 4, 5, 6, 7})").args) == [2, 4, 6]
    assert cas("iqr({1, 2, 3, 4, 5, 6, 7, 8})") == 4
    # tipo 7 do R: 1 + 0,9·4 = 4,6
    assert float(cas("quantile({1, 2, 3, 4, 5}, 0.9)")) == pytest.approx(4.6)
    assert cas("quantile({1, 2, 3, 4, 5}, 9/10)") == sp.Rational(23, 5)
    assert cas("quantile({5, 1, 3}, 0)") == 1 and cas("quantile({5, 1, 3}, 1)") == 5


def test_assimetria_e_curtose_como_excel():
    # SKEW({1, 2, 3, 10}) = 1,763632615 e KURT({1, 2, 3, 4, 10}) = 3,152 no Excel
    assert num("skewness({1, 2, 3, 10})") == pytest.approx(1.763632615, abs=1e-9)
    assert num("kurtosis({1, 2, 3, 4, 10})") == pytest.approx(3.152, abs=1e-12)
    assert "pelo menos 3" in erro("skewness({1, 2})")


def test_erros_de_dados():
    assert "use uma lista" in erro("mean(3)")
    assert "mesmo tamanho" in erro("mean({1, 2}, {1})")
    assert "inteiras" in erro("median({1, 2}, {1.5, 1})")
    assert "pelo menos 2" in erro("variance({5})")


# ---------------------------------------------------------------- distribuições


@pytest.mark.parametrize(
    ("expr", "esperado"),
    [
        ("norminv(0.975)", 1.959963984540054),
        ("tinv(0.975, 10)", 2.228138851986274),
        ("tinv(0.995, 30)", 2.749995653567241),
        ("chi2inv(0.95, 1)", 3.841458820694124),
        ("chi2inv(0.95, 10)", 18.30703805327515),
        ("finv(0.95, 5, 10)", 3.325834530413011),
        ("qinv(1e-6)", 4.753424308822899),
        ("marcumq(1, 2)", 0.2690120600359),
    ],
)
def test_valores_de_tabela(expr, esperado):
    assert num(expr) == pytest.approx(esperado, rel=1e-11)


def test_identidades_entre_distribuicoes():
    for t in (-3.0, -0.4, 0.7, 5.0):
        assert num(f"tcdf({t}, 1)") == pytest.approx(0.5 + math.atan(t) / math.pi, abs=1e-14)
        assert num(f"fcdf({t * t}, 1, 7)") == pytest.approx(
            2 * num(f"tcdf({abs(t)}, 7)") - 1, abs=1e-13
        )
    for x in (0.3, 2.0, 9.0):
        assert num(f"chi2cdf({x}, 2)") == pytest.approx(1 - math.exp(-x / 2), abs=1e-14)
        assert num(f"ricecdf({x}, 0, 1.5)") == pytest.approx(
            num(f"rayleighcdf({x}, 1.5)"), abs=1e-13
        )
    assert num("tcdf(tinv(0.123, 4.5), 4.5)") == pytest.approx(0.123, abs=1e-14)
    assert num("qfunc(qinv(1e-9))") == pytest.approx(1e-9, rel=1e-10)
    assert num("normcdf(1) - normcdf(-1)") == pytest.approx(0.6826894921370859, abs=1e-15)


def test_discretas_exatas():
    assert cas("binomcdf(3, 10, 1/2)") == sp.Rational(11, 64)
    assert cas("binompdf(3, 10, 1/2)") == sp.Rational(15, 128)
    assert cas("binompdf(11, 10, 1/2)") == 0
    assert cas("poisscdf(2, 3)") == sp.Rational(17, 2) * sp.exp(-3)
    assert cas("geomcdf(3, 1/5)") == sp.Rational(61, 125)
    # caminho numérico (n grande) concorda com a soma exata
    assert num("binomcdf(1500, 3000, 0.5)") == pytest.approx(0.5072836, abs=1e-6)


def test_distribuicoes_por_elemento_e_validacao():
    assert [float(v) for v in cas("normcdf({-1, 0, 1})").args] == pytest.approx(
        [0.15865525393145707, 0.5, 0.8413447460685429]
    )
    assert "positivo" in erro("tcdf(1, -2)")
    assert "entre 0 e 1" in erro("norminv(1.5)")


# ---------------------------------------------------------------- regressão


def test_ajustes_exatos():
    assert cas("linfit({1, 2, 3, 4}, {2, 4, 5, 8})") == sp.Rational(19, 10) * sp.Symbol("x")
    assert cas("polyfit({0, 1, 2, 3}, {1, 2, 5, 10}, 2)") == sp.Symbol("x") ** 2 + 1
    t = sp.Symbol("t")
    assert cas("linfit({0, 1, 2}, {1, 3, 5}, t)") == 2 * t + 1
    assert cas("cov({1, 2, 3}, {2, 4, 7})") == sp.Rational(5, 2)
    assert cas("corr({1, 2, 3, 4}, {2, 4, 5, 8})") == 19 * sp.sqrt(15) / 75


def test_ajustes_linearizados():
    x = sp.Symbol("x")
    p = cas("powfit({1, 2, 3, 4}, {3, 12, 27, 48})")
    assert float(p.subs(x, 5)) == pytest.approx(75)
    e = cas("expfit({0, 1, 2}, {2, 2*e, 2*e^2})")
    assert float(e.subs(x, 3)) == pytest.approx(2 * math.e**3)
    lg = cas("logfit({1, e, e^2}, {1, 3, 5})")
    assert float(lg.subs(x, math.e**3)) == pytest.approx(7)
    assert num("rsquared({1, 2, 3}, {1, 2, 3}, x)") == 1
    assert "Y > 0" in erro("expfit({1, 2}, {1, -1})")
    assert "pelo menos 3 pontos" in erro("polyfit({1, 2}, {1, 2}, 2)")


# ---------------------------------------------------------------- inferência


def test_testes_z_e_t():
    r = campos(cas("ztest1(52, 50, 6, 36, 1)"))
    assert r["z"] == 2 and r["p"] == pytest.approx(0.022750131948179, rel=1e-12)
    r = campos(cas("ttest1(10.3, 10, 0.5, 16)"))
    assert (r["t"], r["gl"]) == (pytest.approx(2.4), 15)
    assert r["p"] == pytest.approx(0.0298249294648, rel=1e-9)
    # dados: mesmo resultado que com x̄, s, n
    d = campos(cas("ttest1({5.1, 4.9, 5.6, 5.8, 6.0}, 5)"))
    s = math.sqrt(sum((v - 5.48) ** 2 for v in (5.1, 4.9, 5.6, 5.8, 6.0)) / 4)
    m = campos(cas(f"ttest1(5.48, 5, {s}, 5)"))
    assert d["t"] == pytest.approx(m["t"]) and d["p"] == pytest.approx(m["p"])
    # cauda inferior e superior somam 1
    baixo = campos(cas("ttest1(10.3, 10, 0.5, 16, -1)"))["p"]
    alto = campos(cas("ttest1(10.3, 10, 0.5, 16, 1)"))["p"]
    assert baixo + alto == pytest.approx(1)


def test_duas_amostras():
    welch = campos(cas("ttest2({5.1, 4.9, 5.6, 5.8}, {4.2, 4.6, 4.1, 4.8})"))
    agrupado = campos(cas("ttest2({5.1, 4.9, 5.6, 5.8}, {4.2, 4.6, 4.1, 4.8}, 0, 1)"))
    assert welch["t"] == pytest.approx(agrupado["t"])  # n1 = n2: mesma estatística
    assert agrupado["gl"] == 6 and 3 < welch["gl"] < 6
    s1, s2 = 0.42031734043, 0.33040379336
    a, b = s1**2 / 4, s2**2 / 4
    assert welch["gl"] == pytest.approx((a + b) ** 2 / (a**2 / 3 + b**2 / 3), rel=1e-9)
    r = campos(cas("proptest2(45, 100, 30, 100)"))
    assert r["z"] == pytest.approx(2.19089023, rel=1e-8)


def test_intervalos():
    inf, sup = (float(v) for v in cas("zint1(52, 6, 36, 0.95)").args)
    assert (inf + sup) / 2 == pytest.approx(52) and sup - 52 == pytest.approx(1.959963984540054)
    assert [float(v) for v in cas("zint1(52, 6, 36, 95)").args] == pytest.approx([inf, sup])
    a, b = (float(v) for v in cas("tint1(10.3, 0.5, 16, 0.95)").args)
    assert b - 10.3 == pytest.approx(2.131449545559775 * 0.5 / 4)
    p_inf, p_sup = (float(v) for v in cas("propint1(58, 100, 0.95)").args)
    assert (p_inf + p_sup) / 2 == pytest.approx(0.58)
    assert "entre 0 e 1" in erro("zint1(52, 6, 36, 150)")


def test_qui_quadrado_e_inclinacao():
    r = campos(cas("chi2gof({18, 22, 20, 40}, {0.25, 0.25, 0.25, 0.25})"))
    assert (r["chi2"], r["gl"]) == (pytest.approx(12.32), 3)
    # esperados em contagens dão o mesmo resultado
    assert campos(cas("chi2gof({18, 22, 20, 40}, {25, 25, 25, 25})"))["p"] == pytest.approx(r["p"])
    r = campos(cas("chi2ind([[20, 30], [30, 20]])"))
    assert (r["chi2"], r["gl"]) == (4, 1)
    assert r["p"] == pytest.approx(2 * 0.022750131948179, rel=1e-12)  # χ²(1) = z²
    r = campos(cas("slopetest({1, 2, 3, 4, 5}, {2.1, 3.9, 6.2, 7.8, 10.1})"))
    assert r["b"] == pytest.approx(1.99) and r["gl"] == 3
    a, b = (
        float(v) for v in cas("slopeint({1, 2, 3, 4, 5}, {2.1, 3.9, 6.2, 7.8, 10.1}, 0.95)").args
    )
    assert a < 1.99 < b


def test_resultado_nomeado_e_impressao():
    r = avaliar("ztest1(52, 50, 6, 36, 1)", Opcoes())
    assert r.exato.startswith("{z = 2, p = 0.0227501319")
    assert avaliar("solve({x + y = 3, x - y = 1}, {x, y})", Opcoes()).exato == "{x = 2, y = 1}"


# ---------------------------------------------------------------- painel


def test_leitura_de_dados():
    assert ler_dados("1 2 3") == [1, 2, 3]
    assert ler_dados("1, 2.5; 3e2") == [1, 2.5, 300]
    assert ler_dados("1,5\n2,25\n-3,5") == [1.5, 2.25, -3.5]  # planilha em português
    assert ler_dados("1,5") == [1, 5]  # numa linha só, a vírgula separa
    s = Sessao()
    avaliar("L1 := {4, 5, 6}", Opcoes(), s)
    avaliar("7", Opcoes(), s)
    assert ler_dados("L1", s) == [4, 5, 6]
    assert ler_dados("seq(k^2, k, 1, 3)") == [1, 4, 9]
    with pytest.raises(ValueError, match="não resultou numa lista"):
        ler_dados("2 + 3", s)
    assert s.ans == 7  # o painel não muda o Ans


def test_painel_uma_variavel():
    r = uma_variavel({"dados": "2 4 4 4 5 5 7 9 30"})
    resumo = {item["simbolo"]: item["valor"] for item in r["resumo"]}
    assert resumo["n"] == 9 and resumo["Med"] == 5 and resumo["Q1"] == 4 and resumo["Q3"] == 8
    assert r["caixa"]["atipicos"] == [30] and r["caixa"]["bigode_sup"] == 9
    assert sum(r["histograma"]["contagens"]) == 9
    assert resumo["Mo"] == "4"
    f = uma_variavel({"dados": "1 2 3", "frequencias": "2 0 1"})
    assert {i["simbolo"]: i["valor"] for i in f["resumo"]}["x̄"] == pytest.approx(5 / 3)
    h = uma_variavel({"dados": "0 1 2 3 4 5 6 7 8 9", "largura": 5})
    assert h["histograma"]["contagens"] == [5, 5]


def test_painel_duas_variaveis():
    r = duas_variaveis({"x": "1 2 3 4 5", "y": "2.1 3.9 6.2 7.8 10.1", "modelo": "linear"})
    linear = next(a for a in r["ajustes"] if a["modelo"] == "linear")
    assert linear["texto"] == "1.99*x + 0.05"
    assert len(linear["curva"]["x"]) == 241 and len(linear["residuos"]) == 5
    resumo = {i["simbolo"]: i["valor"] for i in r["resumo"]}
    assert resumo["R²"] == pytest.approx(resumo["r"] ** 2)
    neg = duas_variaveis({"x": "-1 0 1", "y": "1 2 3", "modelo": "linear"})
    assert not next(a for a in neg["ajustes"] if a["modelo"] == "logaritmico")["ok"]
    with pytest.raises(ValueError, match="X > 0"):
        duas_variaveis({"x": "-1 0 1", "y": "1 2 3", "modelo": "potencia"})


def test_painel_inferencia():
    r = inferencia(
        {
            "teste": "t1",
            "tipo": "teste",
            "cauda": 0,
            "alfa": 0.05,
            "campos": {"media": 10.3, "s": 0.5, "n": 16, "mu0": 10},
        }
    )
    assert r["rejeita"] and "rejeita H0" in r["decisao"]
    g = r["grafico"]
    assert g["distribuicao"] == "t" and g["criticos"] == pytest.approx(
        [-2.131449545559775, 2.131449545559775]
    )
    assert len(g["regioes"]) == 2 and len(g["x"]) == len(g["y"]) == 301
    r = inferencia(
        {
            "teste": "z1",
            "tipo": "teste",
            "cauda": 1,
            "alfa": 0.01,
            "campos": {"media": 52, "sigma": 6, "n": 36, "mu0": 50},
        }
    )
    assert not r["rejeita"] and r["grafico"]["criticos"] == pytest.approx([2.326347874040841])
    ic = inferencia(
        {
            "teste": "t2",
            "tipo": "intervalo",
            "confianca": 0.9,
            "campos": {"dados1": "5.1 4.9 5.6 5.8", "dados2": "4.2 4.6 4.1 4.8"},
        }
    )
    assert ic["intervalo"][0] < ic["intervalo"][2] < ic["intervalo"][1]
    chi = inferencia({"teste": "chi2ind", "campos": {"tabela": "20 30\n30 20"}})
    assert chi["grafico"]["distribuicao"] == "chi2" and chi["grafico"]["regioes"][0][
        0
    ] == pytest.approx(3.841458820694124)
    with pytest.raises(ValueError, match="preencha μ0"):
        inferencia({"teste": "z1", "campos": {"media": 1, "sigma": 1, "n": 4}})


def test_painel_probabilidades():
    r = probabilidade(
        {"distribuicao": "normal", "params": [0, 1], "modo": "entre", "a": -1.96, "b": 1.96}
    )
    assert r["probabilidade"] == pytest.approx(0.9500042097035591)
    r = probabilidade({"distribuicao": "t", "params": [10], "modo": "inversa", "p": 0.975})
    assert r["x"] == pytest.approx(2.228138851986274)
    r = probabilidade({"distribuicao": "binomial", "params": [10, 0.5], "modo": "menor", "b": 3})
    assert r["probabilidade"] == pytest.approx(11 / 64) and r["barras"]["k"] == list(range(11))
    r = probabilidade({"distribuicao": "poisson", "params": [3], "modo": "maior", "a": 2})
    assert r["probabilidade"] == pytest.approx(1 - 4 * math.exp(-3))  # P(X ≥ 2)
    r = probabilidade(
        {"distribuicao": "binomial", "params": [10, 0.5], "modo": "inversa", "p": 0.5}
    )
    assert r["x"] == 5  # menor k com P(X ≤ k) ≥ 0,5
    with pytest.raises(ValueError, match="σ deve ser positivo"):
        probabilidade({"distribuicao": "normal", "params": [0, -1], "modo": "menor", "b": 1})


def test_api_json():
    r = json.loads(api.estatistica1_json(json.dumps({"dados": "1 2 3"})))
    assert r["ok"] and r["n"] == 3
    r = json.loads(api.inferencia_json(json.dumps({"teste": "nada"})))
    assert not r["ok"] and "desconhecido" in r["erro"]
    r = json.loads(
        api.probabilidade_json(
            json.dumps({"distribuicao": "rice", "params": [1, 1], "modo": "menor", "b": 1})
        )
    )
    assert r["probabilidade"] == pytest.approx(0.2671201962031798)
    r = json.loads(api.estatistica2_json(json.dumps({"x": "1 2", "y": "3", "modelo": "linear"})))
    assert not r["ok"] and "X tem 2" in r["erro"]


@pytest.mark.parametrize(
    "expr, trecho",
    [  # davam probabilidade negativa ou maior que 1, nan, ou erro cru do Python
        ("binompdf(2, 5, 1.5)", "0 ≤ p ≤ 1"),
        ("binomcdf(2, 5, -0.1)", "0 ≤ p ≤ 1"),
        ("geompdf(1, 2)", "0 < p ≤ 1"),
        ("geomcdf(1, 0)", "0 < p ≤ 1"),
        ("expcdf(1, -1)", "λ"),
        ("exppdf(1, 0)", "λ"),
        ("expinv(0.5, 0)", "λ"),
        ("poisspdf(1, -1)", "λ"),
        ("poisscdf(1, -1)", "λ"),
        ("normpdf(0, 0, 0)", "σ"),
        ("normcdf(1, 0, -1)", "σ"),
        ("norminv(0.5, 0, -1)", "σ"),
        ("rayleighpdf(1, 0)", "σ"),
        ("rayleighcdf(1, -1)", "σ"),
        ("ricepdf(1, 1, -1)", "σ"),
        ("tpdf(0, -1)", "graus de liberdade"),
        ("tinv(0.9, -1)", "graus de liberdade"),
        ("chi2pdf(1, 0)", "graus de liberdade"),
        ("chi2inv(0.5, 0)", "graus de liberdade"),
        ("finv(0.95, -1, 10)", "graus de liberdade"),
        ("zscore(85, 70, 0)", "σ"),
    ],
)
def test_revisao_parametros_invalidos(expr, trecho):
    assert trecho in erro(expr)


def test_revisao_parametros_simbolicos_continuam():
    s = sp.Symbol("s")
    assert cas("normcdf(x, m, s)").has(s)
    assert cas("exppdf(1, L)").has(sp.Symbol("L"))
    assert cas("binompdf(2, n, p)").has(sp.Symbol("p"))
