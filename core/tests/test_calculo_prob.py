"""Cálculo (taylor, extremos, aplicações da integral, métodos numéricos) e a segunda parte de
probabilidade e estatística (contagem, Bayes, distribuições novas, descritiva, testes)."""

import pytest
import sympy as sp

from calceng.motor import Opcoes, avaliar
from calceng.sessao import Sessao


def calc(expr, **kw):
    r = avaliar(expr, Opcoes(**kw), Sessao())
    assert r.ok, f"{expr}: {r.erro}"
    return r


def exato(expr, **kw):
    return calc(expr, **kw).exato


def num(expr, **kw):
    s = Sessao()
    r = avaliar(expr, Opcoes(**kw), s)
    assert r.ok, f"{expr}: {r.erro}"
    return float(sp.N(s.ans, 17))


def lista(expr):
    s = Sessao()
    r = avaliar(expr, Opcoes(), s)
    assert r.ok, f"{expr}: {r.erro}"
    return [float(sp.N(v, 17)) for v in s.ans.args]


def campos(expr):
    s = Sessao()
    r = avaliar(expr, Opcoes(), s)
    assert r.ok, f"{expr}: {r.erro}"
    return {str(e.lhs): float(sp.N(e.rhs, 17)) for e in s.ans.args}


def erro(expr):
    r = avaliar(expr, Opcoes(), Sessao())
    assert not r.ok, f"{expr} deveria falhar, deu {r.exato}"
    return r.erro


class TestCalculo:
    @pytest.mark.parametrize(
        "expr, esperado",
        [
            ("taylor(exp(x), x, 0, 3)", "x**3/6 + x**2/2 + x + 1"),
            ("taylor(ln(x), x, 1, 2)", "x - (x - 1)**2/2 - 1"),
            ("tangent(x^2, x, 1)", "2*x - 1"),
            ("normalline(x^2, x, 1)", "3/2 - x/2"),
            ("diffat(x^3, x, 2)", "12"),
            ("diffat(x^3, x, 2, 2)", "12"),
            ("limitl(1/x, x, 0)", "-oo"),
            ("limitr(1/x, x, 0)", "oo"),
            ("implicitdiff(x^2 + y^2 = 25, x, y)", "-x/y"),
            ("critpoints(x^3 - 3x, x)", "[[-1, 2, -1], [1, -2, 1]]"),
            ("critpoints(x^3, x)", "[[0, 0, 0]]"),
            ("inflection(x^3 - 3x^2, x)", "{1}"),
            ("inflection(x^4, x)", "{}"),
            ("fmin(x^2 - 4x, x, 0, 5)", "{2, -4}"),
            ("fmax(x^2 - 4x, x, 0, 5)", "{5, 5}"),
            ("curvature(x^2, x, 0)", "2"),
            ("avgvalue(sin(x), x, 0, pi)", "2/pi"),
            ("areabetween(x, x^2, x, 0, 2)", "1"),
            ("areabetween(sin(x), cos(x), x, 0, pi)", "2*sqrt(2)"),
            ("volrev(sqrt(x), x, 0, 4)", "8*pi"),
            ("volshell(x^2, x, 0, 2)", "8*pi"),
            ("surfrev(x, x, 0, 1)", "sqrt(2)*pi"),
            ("dblint(x*y, x, 0, y, y, 0, 1)", "1/8"),
            ("dblint(1, x, 0, sqrt(1-y^2), y, 0, 1)", "pi/4"),
            ("tplint(x*y*z, x, 0, 1, y, 0, 2, z, 0, 3)", "9/2"),
            ("riemann(x^2, x, 0, 1, 4)", "21/64"),
            ("riemann(x^2, x, 0, 1, 4, -1)", "7/32"),
            ("trapz(x^2, x, 0, 1, 4)", "11/32"),
            ("simpson(x^3, x, 0, 1, 2)", "1/4"),
            ("dirderiv(x^2*y, [x, y], [1, 2], [3, 4])", "16/5"),
            ("hessian(x^2*y + y^3, [x, y])", "[[2*y, 2*x], [2*x, 6*y]]"),
            ("tangentplane(x^2 + y^2, [x, y], [1, 1])", "2*x + 2*y - 2"),
            ("critpoints2(x^3 - 3x + y^2, [x, y])", "[[-1, 0, 2, 0], [1, 0, -2, 1]]"),
            ("fourierseries(x, x, 2)", "2*sin(x) - sin(2*x)"),
        ],
    )
    def test_exatos(self, expr, esperado):
        assert exato(expr) == esperado

    @pytest.mark.parametrize(
        "expr, esperado",
        [
            ("arclen(x^2, x, 0, 1)", 1.4789428575445975),
            ("arclen(sin(x), x, 0, pi)", 3.8201977890277120),
            ("nint(exp(-x^2), x, 0, 2)", 0.8820813907624217),
            ("nint(sin(x)/x, x, 0, 1)", 0.9460830703671830),
        ],
    )
    def test_numericos(self, expr, esperado):
        assert num(expr) == pytest.approx(esperado, rel=1e-10)

    def test_convolucao(self):
        assert exato("simplify(convolve(exp(-t), exp(-2t), t) - (exp(-t) - exp(-2t)))") == "0"

    def test_extremo_sem_forma_fechada(self):
        x, y = lista("fmin(x*sin(x) + cos(3x), x, 0, 6)")
        assert x == pytest.approx(5.11363343518, rel=1e-9)
        assert y == pytest.approx(-5.64087191339, rel=1e-9)

    def test_newton_converge(self):
        assert lista("newton(x^2 - 2, x, 1, 6)")[-1] == pytest.approx(2**0.5, rel=1e-12)

    @pytest.mark.parametrize(
        "expr, trecho",
        [
            ("tangent(x^2, 2, 1)", "nome sem valor"),
            ("simpson(x^2, x, 0, 1, 3)", "par"),
            ("critpoints(sin(x), x)", "fmin/fmax"),
            ("fmin(x^2, x, 3, 1)", "a < b"),
            ("normalline(x^2, x, 0)", "vertical"),
            ("nint(a*x, x, 0, 1)", "variável sem valor"),
            ("dirderiv(x*y, [x, y], [1, 2], [0, 0])", "vetor nulo"),
        ],
    )
    def test_erros(self, expr, trecho):
        assert trecho in erro(expr)


class TestProbabilidade:
    @pytest.mark.parametrize(
        "expr, esperado",
        [
            ("perm(5, 2)", "20"),
            ("perm(3, 5)", "0"),
            ("comb(5, 2)", "10"),
            ("comb(52, 5)", "2598960"),
            ("permrep({3, 2, 1})", "60"),
            ("combrep(3, 2)", "6"),
            ("bayes({1/100, 99/100}, {95/100, 5/100})", "{19/118, 99/118}"),
            ("totalprob({3/10, 7/10}, {9/10, 2/10})", "41/100"),
            ("expect({0, 1, 2}, {1/4, 1/2, 1/4})", "1"),
            ("rvvar({0, 1, 2}, {1/4, 1/2, 1/4})", "1/2"),
            ("rvstd({0, 1, 2}, {1/4, 1/2, 1/4})", "sqrt(2)/2"),
            ("punion(1/2, 2/5)", "7/10"),
            ("punion(1/2, 2/5, 1/10)", "4/5"),
            ("binominv(0.5, 10, 0.3)", "3"),
            ("poissinv(0.5, 3)", "3"),
        ],
    )
    def test_exatos(self, expr, esperado):
        assert exato(expr) == esperado

    @pytest.mark.parametrize(
        "expr, esperado",
        [
            # valores de referência: fórmulas fechadas e tabelas usuais
            ("unifcdf(0.3, 0, 1)", 0.3),
            ("unifinv(0.3, 2, 6)", 3.2),
            ("gammapdf(2, 3, 1)", 0.2706705664732254),  # 2·e⁻²
            ("gammacdf(2, 3, 1)", 0.3233235838169366),  # 1 − 5e⁻²
            ("gammacdf(3, 1, 2)", 0.7768698398515702),  # exponencial: 1 − e^(−1,5)
            ("betapdf(0.5, 2, 3)", 1.5),
            ("betacdf(0.5, 2, 3)", 0.6875),
            ("weibullpdf(1, 2, 1)", 0.7357588823428847),  # 2/e
            ("weibullcdf(1, 2, 1)", 0.6321205588285577),  # 1 − 1/e
            ("weibullinv(0.5, 2, 1)", 0.8325546111576977),  # √ln 2
            ("lognpdf(1, 0, 1)", 0.3989422804014327),
            ("logncdf(1, 0, 1)", 0.5),
            ("logninv(0.5, 0, 1)", 1.0),
            ("rayleighinv(0.5, 1)", 1.1774100225154747),
            ("hypgeopdf(1, 50, 5, 10)", 0.4313371972285801),
            ("hypgeocdf(5, 50, 5, 10)", 1.0),
            ("nbinpdf(3, 2, 0.5)", 0.125),
            ("nbincdf(3, 2, 0.5)", 0.8125),
        ],
    )
    def test_distribuicoes(self, expr, esperado):
        assert num(expr) == pytest.approx(esperado, rel=1e-10)

    @pytest.mark.parametrize(
        "ida",
        [
            "gammacdf(gammainv(0.37, 2.5, 1.5), 2.5, 1.5)",
            "betacdf(betainv(0.37, 2, 5), 2, 5)",
            "weibullcdf(weibullinv(0.37, 1.5, 3), 1.5, 3)",
            "logncdf(logninv(0.37, 1, 0.5), 1, 0.5)",
        ],
    )
    def test_inversa_ida_e_volta(self, ida):
        assert num(ida) == pytest.approx(0.37, rel=1e-9)

    def test_discretas_somam_um(self):
        assert num("sum(hypgeopdf({0, 1, 2, 3}, 20, 6, 3))") == pytest.approx(1)
        assert num("nbincdf(200, 3, 0.4)") == pytest.approx(1)

    def test_aleatorios_repetem_com_semente(self):
        s = Sessao()
        avaliar("randseed(7)", Opcoes(), s)
        a = avaliar("randint(1, 100, 5)", Opcoes(), s).exato
        avaliar("randseed(7)", Opcoes(), s)
        assert avaliar("randint(1, 100, 5)", Opcoes(), s).exato == a
        assert 0 <= num("rand()") < 1
        assert len(lista("rand(4)")) == 4
        assert sorted(exato("shuffle({1, 2, 3})").strip("{}").split(", ")) == ["1", "2", "3"]

    @pytest.mark.parametrize(
        "expr, trecho",
        [
            ("gammacdf(2, -1, 1)", "positivas"),
            ("hypgeopdf(1, 5, 9, 2)", "K ≤ N"),
            ("expect({1, 2}, {0.5, 0.6})", "somar 1"),
            ("bayes({0.5, 0.5}, {0.1})", "mesmo tamanho"),
            ("randsample({1, 2}, 3)", "sem reposição"),
            ("nbinpdf(1, 2, 1.5)", "0 < p"),
        ],
    )
    def test_erros(self, expr, trecho):
        assert trecho in erro(expr)


class TestEstatistica:
    @pytest.mark.parametrize(
        "expr, esperado",
        [
            ("gmean({1, 2, 4})", "2"),
            ("hmean({1, 2, 4})", "12/7"),
            ("rms({3, 4})", "5*sqrt(2)/2"),
            ("range({3, 1, 4, 1, 5})", "4"),
            ("cv({2, 4, 6})", "1/2"),
            ("mad({1, 2, 3, 6})", "3/2"),
            ("sem({2, 4, 6, 8})", "sqrt(15)/3"),
            ("fivenum({1, 2, 3, 4, 5, 6, 7, 8})", "{1, 5/2, 9/2, 13/2, 8}"),
            ("outliers({1, 2, 3, 4, 5, 40})", "{40}"),
            ("trimmean({1, 2, 3, 4, 100}, 0.4)", "3"),
            ("percentile({1, 2, 3, 4, 5}, 50)", "3"),
            ("percentrank({1, 2, 3, 4, 5}, 4)", "80"),
            ("cumsum({1, 2, 3, 4})", "{1, 3, 6, 10}"),
            ("deltalist({1, 4, 9, 16})", "{3, 5, 7}"),
            ("standardize({2, 4, 6})", "{-1, 0, 1}"),
            ("freqtable({1, 2, 2, 3, 3, 3})", "[[1, 1, 1/6], [2, 2, 1/3], [3, 3, 1/2]]"),
            ("histcounts({1, 2, 2, 3, 5, 8, 9, 10}, 3)", "[[1, 4, 4], [4, 7, 1], [7, 10, 3]]"),
            ("movavg({1, 2, 3, 4, 5}, 3)", "{2, 3, 4}"),
            ("ranks({10, 30, 20, 20})", "{1, 4, 5/2, 5/2}"),
            ("spearman({1, 2, 3, 4}, {1, 4, 9, 20})", "1"),
            ("spearman({1, 2, 3, 4}, {4, 3, 2, 1})", "-1"),
            ("nmean(15, 3, 0.95)", "97"),
            ("nprop(0.5, 0.03, 0.95)", "1068"),
        ],
    )
    def test_exatos(self, expr, esperado):
        assert exato(expr) == esperado

    def test_t_pareado(self):
        # d = {2, 1, 1, 3}: média 1,75, s = 0,9574 → t = 1,75/(0,9574/2)
        r = campos("ttestpaired({12, 15, 11, 14}, {10, 14, 10, 11})")
        assert r["t"] == pytest.approx(3.6556307750696546)
        assert r["gl"] == 3
        assert r["p"] == pytest.approx(0.0353528470025, rel=1e-9)

    def test_anova(self):
        # médias 6, 9 e 16/3; SQ entre = 206/9, SQ dentro = 14/3 → F = (103/9)/(7/9)
        r = campos("anova1({5, 6, 7}, {8, 9, 10}, {5, 5, 6})")
        assert r["F"] == pytest.approx(103 / 7)
        assert (r["gl1"], r["gl2"]) == (2, 6)
        assert r["p"] == pytest.approx(0.00485727652647, rel=1e-9)

    def test_anova_de_dois_grupos_e_o_t_ao_quadrado(self):
        f = campos("anova1({5, 7, 9, 6}, {8, 9, 12, 10})")
        t = campos("ttest2({5, 7, 9, 6}, {8, 9, 12, 10}, 0, 1)")
        assert f["F"] == pytest.approx(t["t"] ** 2)
        assert f["p"] == pytest.approx(t["p"])

    def test_variancias(self):
        r = campos("vartest1({4.1, 3.9, 4.3, 4.0, 3.7}, 0.01)")
        assert r["chi2"] == pytest.approx(20)
        r = campos("ftest2({5, 7, 9, 6}, {5, 7, 9, 6})")
        assert r["F"] == pytest.approx(1)
        assert r["p"] == pytest.approx(1)
        inf, sup = lista("varint1({4.1, 3.9, 4.3, 4.0, 3.7}, 0.95)")
        assert inf < 0.05 < sup  # s² = 0,05

    def test_correlacao_e_normalidade(self):
        r = campos("corrtest({1, 2, 3, 4, 5}, {2, 4, 5, 4, 6})")
        assert r["r"] == pytest.approx(0.8528028654224418)
        assert r["t"] == pytest.approx(2.8284271247461903)
        jb = campos("jbtest({2.1, 2.5, 3.0, 3.2, 3.6, 4.1, 4.4, 5.0})")
        assert 0 < jb["p"] <= 1

    @pytest.mark.parametrize(
        "expr, trecho",
        [
            ("gmean({1, -2})", "positivos"),
            ("anova1({1, 2, 3})", "2 grupos"),
            ("ttestpaired({1, 2, 3}, {1, 2})", "valores"),
            ("percentile({1, 2}, 150)", "entre 0 e 100"),
            ("standardize({3, 3, 3})", "iguais"),
        ],
    )
    def test_erros(self, expr, trecho):
        assert trecho in erro(expr)
