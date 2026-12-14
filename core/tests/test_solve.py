"""Solve (biblioteca de fórmulas), prefixos SI, constantes e arredondamento."""

import json

import pytest
import sympy as sp

from calceng import api
from calceng.formulas import FORMULAS, resolver, valor_numerico
from calceng.motor import Opcoes, avaliar
from calceng.sessao import Sessao


def num(expr, **op) -> float:
    r = avaliar(expr, Opcoes(digitos=15, **op))
    assert r.ok, f"{expr}: {r.erro}"
    return float(sp.N(sp.sympify(r.aproximado)))


def test_constantes():
    assert num("c0") == 299792458
    assert num("1/sqrt(mu0*eps0)") == pytest.approx(299792458)
    assert num("kB") == pytest.approx(1.380649e-23, rel=1e-12)
    assert "reservado" in avaliar("c0 := 3").erro


@pytest.mark.parametrize(
    "texto, esperado",
    [("2.4G", 2.4e9), ("47p", 47e-12), ("10k", 1e4), ("3.3m", 3.3e-3), ("1M", 1e6),
     ("4/3", 4 / 3), ("2*pi", 6.283185307179586), ("1e3", 1000)],
)  # fmt: skip
def test_valor_com_prefixo_si(texto, esperado):
    assert float(valor_numerico(texto)) == pytest.approx(esperado)


def test_valor_usa_variaveis_da_sessao():
    s = Sessao()
    avaliar("dist := 2500", sessao=s)
    assert valor_numerico("2*dist", s) == 5000


def test_solve_divisor_de_tensao():
    assert float(resolver("divisor", {"Vi": "12", "R1": "10k", "R2": "10k"})[0]) == pytest.approx(6)
    sol = resolver("divisor", {"Vo": "3", "Vi": "12", "R2": "1k"})
    assert float(sol[0]) == pytest.approx(3000, rel=1e-12)


def test_solve_ressonancia_e_rc():
    sol = resolver("ressonancia", {"f": "1k", "L": "10m"})
    assert float(sol[0]) == pytest.approx(2.5330295910584444e-6, rel=1e-12)
    # tempo para o capacitor chegar a 63,2 % da fonte: uma constante de tempo
    sol = resolver("rc", {"Vc": "5*(1 - exp(-1))", "Vf": "5", "R": "10k", "C": "100n"})
    assert float(sol[0]) == pytest.approx(1e-3, rel=1e-9)


def test_solve_duas_solucoes():
    # queda de 20 m partindo do repouso: só o tempo positivo interessa
    sol = resolver("mruv", {"s": "20", "s0": "0", "v0": "0", "a": "10"})
    assert [float(v) for v in sol] == [pytest.approx(2)]


def test_solve_erros():
    with pytest.raises(ValueError, match="exatamente uma"):
        resolver("divisor", {"Vi": "12"})
    with pytest.raises(ValueError, match="preencha também"):
        resolver("divisor", {"Vi": "12"}, alvo="R1")
    with pytest.raises(ValueError, match="positiva"):
        resolver("divisor", {"Vo": "10", "Vi": "5", "R2": "100"})
    with pytest.raises(ValueError, match="desconhecida"):
        resolver("xyz", {})


@pytest.mark.parametrize("formula", list(FORMULAS.values()), ids=lambda f: f.id)
def test_solve_ida_e_volta(formula):
    """Calcula a 1ª variável a partir do exemplo e depois resolve para cada uma das
    outras: tem de voltar ao valor original."""
    primeira = formula.variaveis[0].nome
    assert set(formula.exemplo) == {v.nome for v in formula.variaveis[1:]}, "exemplo incompleto"
    v0 = resolver(formula.id, formula.exemplo, precisao=30)[0]
    completo = {**formula.exemplo, primeira: sp.sstr(v0, full_prec=True)}
    for var in formula.variaveis[1:]:
        valores = {n: t for n, t in completo.items() if n != var.nome}
        sol = resolver(formula.id, valores, precisao=30)
        original = float(valor_numerico(formula.exemplo[var.nome]))
        assert any(float(s) == pytest.approx(original, rel=1e-9, abs=1e-12) for s in sol), (
            var.nome,
            sol,
        )


def test_api_formulas():
    lista = json.loads(api.formulas_json())
    assert {f["id"] for f in lista} == set(FORMULAS)
    r = json.loads(
        api.resolver_formula_json("circulo", json.dumps({"r": "2"}), "", json.dumps({"digitos": 6}))
    )
    assert r["ok"] and r["alvo"] == "A" and r["solucoes"][0]["aproximado"] == "12.5664"
    r = json.loads(api.resolver_formula_json("circulo", json.dumps({"r": "abc"}), "A"))
    assert not r["ok"]


@pytest.mark.parametrize(
    "expr, esperado",
    [("round(pi, 3)", "1571/500"), ("round(2.5)", "3"), ("round(-2.5)", "-3"),
     ("round(1234, -2)", "1200"), ("round({1.26, 2.71}, 1)", "{1.3, 2.7}")],
)  # fmt: skip
def test_round(expr, esperado):
    assert avaliar(expr).exato == esperado


def test_round_erros():
    assert "números" in avaliar("round(x)").erro
    assert "inteiro" in avaliar("round(2, 1/2)").erro
