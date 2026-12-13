"""F1: sessão, modos Home/CAS, formatos, complexos, listas, matrizes, catálogo."""

import json

import pytest

from calceng import api
from calceng.catalogo import catalogo
from calceng.formatacao import formatar_real
from calceng.motor import Opcoes, avaliar
from calceng.sessao import Sessao


@pytest.fixture
def sessao():
    return Sessao()


def ok(entrada, sessao=None, **op):
    r = avaliar(entrada, Opcoes(**op), sessao)
    assert r.ok, f"{entrada}: {r.erro}"
    return r


def erro(entrada, sessao=None, **op):
    r = avaliar(entrada, Opcoes(**op), sessao)
    assert not r.ok, f"{entrada} deveria falhar, deu {r.exato}"
    return r.erro


# ---------------------------------------------------------------- sessão


class TestSessao:
    def test_variavel(self, sessao):
        r = ok("R := 50", sessao)
        assert r.definiu == "R" and r.exato == "R := 50"
        assert ok("2R", sessao).exato == "100"

    def test_funcao(self, sessao):
        ok("f(x) := x^2 + 1", sessao)
        assert ok("f(3)", sessao).exato == "10"
        assert ok("diff(f(t), t)", sessao).exato == "2*t"

    def test_funcao_com_parametro_que_tambem_e_variavel(self, sessao):
        ok("x := 5", sessao)
        ok("g(x) := 2x", sessao)  # o x da função é o parâmetro, não a variável
        assert ok("g(1)", sessao).exato == "2"
        assert ok("x", sessao).exato == "5"

    def test_funcao_de_varias_variaveis(self, sessao):
        ok("par(a, b) := a*b/(a + b)", sessao)
        assert ok("par(100, 100)", sessao).exato == "50"

    def test_ans(self, sessao):
        ok("6*7", sessao)
        assert ok("Ans + 1", sessao).exato == "43"
        assert ok("Ans", sessao).exato == "43"

    def test_sto(self, sessao):
        ok("2.4e9 ▶ f0", sessao)
        assert ok("f0/1e9", sessao).aproximado == "2.4"

    def test_purge(self, sessao):
        ok("a := 1", sessao)
        assert ok("purge(a)", sessao).exato == "apagado: a"
        assert ok("a", sessao).exato == "a"  # voltou a ser símbolo

    def test_nome_reservado(self, sessao):
        assert "reservado" in erro("pi := 3", sessao)
        assert "reservado" in erro("sin(x) := x", sessao)
        assert "reservado" in erro("dbm2w := 1", sessao)

    def test_nomes_do_sympy_podem_ser_variaveis(self, sessao):
        # Gt, Gr, Lt e afins são nomes de classes do SymPy, mas engenheiros usam muito
        ok("Pt := 20", sessao)
        ok("Gt := 12", sessao)
        ok("Gr := 3", sessao)
        assert ok("Pt + Gt + Gr", sessao).exato == "35"
        assert "reservado" in erro("Eq := 1", sessao)
        assert "reservado" in erro("diff := 1", sessao)

    def test_letras_liberadas(self, sessao):
        ok("N := 10", sessao)
        ok("Q := 2", sessao)
        assert ok("N*Q", sessao).exato == "20"

    def test_exportar_restaurar(self):
        api.limpar_sessao()
        api.avaliar_json("k := 3", "{}")
        api.avaliar_json("h(x) := k*x", "{}")
        api.avaliar_json("a := sin(30)", json.dumps({"angulo": "deg"}))
        salvo = api.exportar_sessao_json()
        api.limpar_sessao()
        assert json.loads(api.importar_sessao_json(salvo)) == []
        r = json.loads(api.avaliar_json("h(2) + a", "{}"))  # restaurado com as opções da época
        assert r["exato"] == "13/2"
        nomes = [v["nome"] for v in json.loads(api.variaveis_json())]
        assert nomes == ["k", "h", "a"]
        api.limpar_sessao()


# ---------------------------------------------------------------- modos


class TestModos:
    def test_home_aproxima(self):
        r = ok("1/3", modo="home")
        assert r.exato == r.aproximado == "0.333333333333"

    def test_home_integral_numerica(self):
        assert ok("integrate(exp(-x^2), x, 0, 1)", modo="home").exato == "0.746824132812"

    def test_home_exige_valores(self):
        assert "variável sem valor: x" in erro("x + 1", modo="home")

    def test_cas_simbolico(self):
        assert ok("x + x").exato == "2*x"


# ---------------------------------------------------------------- formatos


@pytest.mark.parametrize(
    "valor, formato, casas, esperado",
    [
        (1234.5678, "fixo", 2, "1234.57"),
        (0.000123, "fixo", 4, "0.0001"),
        (1234.5678, "cientifico", 3, "1.235e3"),
        (0.000123, "cientifico", 2, "1.23e-4"),
        (1234.5678, "engenharia", 3, "1.235e3"),
        (0.000123, "engenharia", 2, "123.00e-6"),
        (999999, "engenharia", 2, "1.00e6"),
        (47e-12, "engenharia", 1, "47.0e-12"),
        (5, "engenharia", 2, "5.00"),
        (0, "engenharia", 2, "0.00"),
        (-2200, "engenharia", 1, "-2.2e3"),
        (1e20, "padrao", 4, "1e20"),
        (2.5, "padrao", 4, "2.5"),
    ],
)
def test_formatar_real(valor, formato, casas, esperado):
    assert formatar_real(valor, formato, 12, casas) == esperado


def test_formato_no_motor():
    r = ok("1000/3", formato="engenharia", casas=3)
    assert r.aproximado == "333.333"
    assert ok("dbm2w(-30)", formato="engenharia", casas=1).aproximado == "1.0e-6"
    assert ok("dbm2w(-30)", formato="engenharia", casas=1).latex_aproximado == r"1.0\times10^{-6}"


# ---------------------------------------------------------------- complexos


class TestComplexos:
    def test_entrada_polar_graus(self):
        assert ok("2∠90°").exato == "2*i"
        assert ok("2∠90", angulo="deg").exato == "2*i"

    def test_entrada_polar_radianos(self):
        assert ok("2∠(pi/2)").exato == "2*i"

    def test_entrada_polar_com_expressao(self):
        assert ok("1 + 2∠(45°)*sqrt(2)").exato == "3 + 2*i"
        assert ok("-2∠0").exato == "-2"

    def test_saida_polar(self):
        r = ok("1 + i", complexo="polar", angulo="deg")
        assert r.aproximado == "1.41421356237∠45"
        assert r.latex_aproximado == r"1.41421356237\angle 45"
        assert ok("3 + 4i", complexo="polar").aproximado == "5∠0.927295218002"

    def test_polar_numa_lista(self):
        r = ok("{i, 2}", complexo="polar", angulo="deg")
        assert r.aproximado == "{1∠90, 2}"

    def test_funcoes(self):
        assert ok("abs(3 + 4i)").exato == "5"
        assert ok("arg(i)", angulo="deg").exato == "90"
        assert ok("conjugate(1 + 2i)").exato == "1 - 2*i"


# ---------------------------------------------------------------- listas e matrizes


class TestListas:
    def test_aritmetica(self):
        assert ok("{1, 2, 3} * 2").exato == "{2, 4, 6}"
        assert ok("{1, 2} + {10, 20}").exato == "{11, 22}"
        assert ok("1/{1, 2, 4}").exato == "{1, 1/2, 1/4}"
        assert ok("2^{1, 2, 3}").exato == "{2, 4, 8}"
        assert "tamanhos diferentes" in erro("{1, 2} + {1, 2, 3}")

    def test_funcoes_de_lista(self):
        assert ok("sum({1, 2, 3})").exato == "6"
        assert ok("mean({1, 2, 3, 4})").exato == "5/2"
        assert ok("size({4, 5, 6})").exato == "3"
        assert ok("sort({3, 1, 2})").exato == "{1, 2, 3}"
        assert ok("max({3, 9, 2})").exato == "9"
        assert ok("seq(k^2, k, 1, 4)").exato == "{1, 4, 9, 16}"

    def test_rf_elemento_a_elemento(self):
        assert ok("w2dbm({0.001, 1, 10})").aproximado == "{0, 30, 40}"
        assert ok("dbm2w({0, 30})").exato == "{1/1000, 1}"

    def test_latex(self):
        assert ok("{1, 2}").latex == r"\left\{1, 2\right\}"


class TestMatrizes:
    def test_literal_e_operacoes(self):
        assert ok("[[1, 2], [3, 4]]").exato == "[[1, 2], [3, 4]]"
        assert ok("det([[1, 2], [3, 4]])").exato == "-2"
        assert ok("inv([[1, 2], [3, 4]])").exato == "[[-2, 1], [3/2, -1/2]]"
        assert ok("[[1, 2], [3, 4]] * [[1], [1]]").exato == "[[3], [7]]"
        assert ok("identity(2)").exato == "[[1, 0], [0, 1]]"

    def test_latex(self):
        assert (
            r"\begin{bmatrix}" in ok("[[1, 2], [3, 4]]").latex
            or "\\left[" in ok("[[1, 2], [3, 4]]").latex
        )


# ---------------------------------------------------------------- cálculo e álgebra


class TestCalculo:
    def test_integral_definida(self):
        assert ok("integrate(x^2, x, 0, 3)").exato == "9"

    def test_somatorio(self):
        assert ok("sum(k, k, 1, 100)").exato == "5050"
        assert ok("sum(1/k^2, k, 1, oo)").exato == "pi**2/6"

    def test_equacao_e_solve(self):
        assert ok("x^2 = 4").exato == "Eq(x**2, 4)"
        assert ok("solve(x^2 - 5x + 6 = 0, x)").exato == "{2, 3}"
        r = ok("solve({x + y = 3, x - y = 1}, {x, y})")
        assert r.exato == "{Eq(x, 2), Eq(y, 1)}"

    def test_limite_e_serie(self):
        assert ok("limit(sin(x)/x, x, 0)").exato == "1"


# ---------------------------------------------------------------- catálogo


def test_catalogo_sem_nomes_repetidos():
    nomes = [c["nome"] for c in catalogo()]
    assert len(nomes) == len(set(nomes))


@pytest.mark.parametrize("item", catalogo(), ids=lambda c: c["nome"])
def test_todo_exemplo_do_catalogo_funciona(item):
    assert item["exemplo"], f"{item['nome']} sem exemplo"
    s = Sessao()
    if item["nome"] in ("Ans", "purge"):
        ok("R := 2", s)
    ok(item["exemplo"], s)


# ---------------------------------------------------------------- decimais e igualdades


class TestDecimais:
    def test_sem_lixo_de_ponto_flutuante(self):
        r = ok("0.1 + 0.2")
        assert r.exato == r.aproximado == "0.3"
        assert ok("w2dbm(0.001)").exato == "0"
        assert ok("3 * 1.1").exato == "3.3"

    def test_resultado_inteiro_continua_exato(self):
        assert ok("2.5 * 4").exato == "10"


class TestIgualdades:
    def test_comparacoes_nao_viram_equacao(self):
        assert ok("3 <= 4").exato == "true"
        assert ok("x >= 1").exato == "x >= 1"
        assert ok("2 != 3").exato == "true"

    def test_equacao_dentro_de_lista(self):
        assert ok("{x = 1, y = 2}").exato == "{Eq(x, 1), Eq(y, 2)}"

    def test_erros(self):
        assert "mais de um" in erro("x = 1 = 2")
        assert "incompleta" in erro("x =")


def test_grau_com_espaco():
    assert ok("2∠90 °").exato == "2*i"
    assert ok("cos(60 °)").exato == "1/2"
