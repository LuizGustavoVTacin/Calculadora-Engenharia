"""F3 — Gráficos: função, paramétrica, polar, sequência, implícita e tabela."""

import json
import math

import numpy as np
import pytest
import sympy as sp

from calceng import api
from calceng.grafico import Traco, grafico, parametros, tabela
from calceng.motor import Opcoes, avaliar
from calceng.sessao import Sessao


def num(expr, **op) -> float:
    r = avaliar(expr, Opcoes(digitos=15, modo="home", **op))
    assert r.ok, f"{expr}: {r.erro}"
    return float(sp.N(sp.sympify(r.aproximado)))


def lista(expr) -> list[float]:
    r = avaliar(expr, Opcoes(digitos=15, modo="home"))
    assert r.ok, f"{expr}: {r.erro}"
    return [float(v) for v in r.aproximado.strip("{}").split(",")]


# ---------------------------------------------------------------- gráficos


def plot(tracos, janela=None, par=None, **op):
    return grafico(
        {"tracos": tracos, "janela": janela or {}, "parametros": par or {}},
        Opcoes(**op),
        Sessao(),
    )


def curva(r, k=0, c=0):
    t = r["tracos"][k]
    assert t["ok"], t.get("erro")
    return t["curvas"][c]


def test_funcao_e_parametros():
    r = plot(
        [{"id": "1", "tipo": "funcao", "expr": "y = a*sin(b*x) + c0*0"}], par={"a": 2, "b": 0.5}
    )
    assert r["parametros"] == ["a", "b"]  # c0 é constante, não parâmetro
    c = curva(r)
    assert len(c["x"]) == 801 and c["x"][0] == -10 and c["x"][-1] == 10
    k = c["x"].index(3.0)
    assert c["y"][k] == pytest.approx(2 * math.sin(1.5), rel=1e-9)
    lo, hi = r["y"]
    assert lo < -1.9 and hi > 1.9 and hi < 2.5  # faixa automática com margem


def test_parametros_ignoram_variaveis_da_sessao_e_funcoes():
    s = Sessao()
    avaliar("k := 3", Opcoes(), s)
    t = [Traco("1", "funcao", "k*x + m + 2e3 + 3x2 + normpdf(x, N, 1)")]
    assert parametros(t, s) == ["m", "x2", "N"]


def test_singularidade_removivel_e_assintota():
    r = plot([
        {"id": "1", "tipo": "funcao", "expr": "sin(x)/x"},
        {"id": "2", "tipo": "funcao", "expr": "tan(x)"},
    ], {"ymin": -5, "ymax": 5})  # fmt: skip
    c = curva(r)
    assert c["y"][c["x"].index(0.0)] == pytest.approx(1)
    tan = curva(r, 1)
    # tan tem 6 assíntotas em [−10, 10]: cada uma vira um buraco (None)
    assert tan["y"].count(None) == 6


def test_dominio_vira_buraco():
    c = curva(plot([{"id": "1", "tipo": "funcao", "expr": "sqrt(x)"}]))
    assert c["y"][0] is None and c["y"][-1] == pytest.approx(math.sqrt(10))


def test_lista_vira_varias_curvas_e_erros_por_traco():
    r = plot([
        {"id": "1", "tipo": "funcao", "expr": "{x, -x}"},
        {"id": "2", "tipo": "funcao", "expr": "sin(x"},
        {"id": "3", "tipo": "funcao", "expr": ""},
    ])  # fmt: skip
    assert len(r["tracos"][0]["curvas"]) == 2
    assert not r["tracos"][1]["ok"] and r["tracos"][1]["erro"]
    assert r["tracos"][2] == {"id": "3", "tipo": "funcao", "ok": True, "curvas": []}


def test_parametrica():
    c = curva(plot([{"id": "1", "tipo": "parametrica", "expr": "cos(t)", "expr2": "sin(t)"}]))
    raio = np.hypot(np.array(c["x"], float), np.array(c["y"], float))
    assert raio == pytest.approx(1)
    assert c["t"][-1] == pytest.approx(2 * math.pi)


def test_polar_em_graus_e_em_db():
    r = plot([{"id": "1", "tipo": "polar", "expr": "r = abs(sin(θ))", "db": True}],
             {"piso_db": -30}, angulo="deg")  # fmt: skip
    c = curva(r)
    assert c["theta"][0] == 0 and c["theta"][-1] == 360
    k = c["theta"].index(90.0)
    assert c["r"][k] == pytest.approx(0)  # máximo normalizado em 0 dB
    assert min(v for v in c["r"] if v is not None) == pytest.approx(-30)  # piso
    # x, y usam o raio deslocado pelo piso
    assert c["y"][k] == pytest.approx(30)


def test_polar_linear_theta():
    c = curva(plot([{"id": "1", "tipo": "polar", "expr": "1 + cos(theta)"}]))
    assert c["r"][0] == pytest.approx(2) and c["x"][0] == pytest.approx(2)


def test_sequencias():
    fib = {"id": "1", "tipo": "sequencia", "expr": "u(n-1) + u(n-2)", "iniciais": "0, 1"}
    c = curva(plot([fib], {"nmin": 0, "nmax": 10}))
    assert c["x"] == list(range(11)) and c["y"][-1] == 55
    c = curva(
        plot([{"id": "1", "tipo": "sequencia", "expr": "u(n) = 1/2^n"}], {"nmin": 1, "nmax": 3})
    )
    assert c["y"] == [0.5, 0.25, 0.125]
    r = plot([{"id": "1", "tipo": "sequencia", "expr": "u(n-2)", "iniciais": "1"}])
    assert "2 termo" in r["tracos"][0]["erro"]
    r = plot([{"id": "1", "tipo": "sequencia", "expr": "u(n+1)", "iniciais": "1"}])
    assert "u(n−1)" in r["tracos"][0]["erro"]


def test_implicita():
    r = plot([
        {"id": "1", "tipo": "implicita", "expr": "x^2 + y^2 < 4"},
        {"id": "2", "tipo": "implicita", "expr": "x^2 + y^2 = 9"},
        {"id": "3", "tipo": "implicita", "expr": "x + y"},
    ], {"xmin": -5, "xmax": 5, "ymin": -5, "ymax": 5})  # fmt: skip
    g = r["tracos"][0]["grade"]
    assert g["modo"] == "regiao" and g["relacao"] == "<"
    assert len(g["x"]) == len(g["z"][0]) == 201
    dentro = sum(1 for linha in g["z"] for v in linha if v is not None and v < 0)
    area = dentro * (10 / 200) ** 2
    assert area == pytest.approx(4 * math.pi, rel=0.03)
    g2 = r["tracos"][1]["grade"]
    assert g2["modo"] == "curva" and g2["relacao"] == "="
    assert g2["z"][100][100] == pytest.approx(-9)
    assert not r["tracos"][2]["ok"]


def test_janela_invalida():
    with pytest.raises(ValueError, match="xmin"):
        plot([{"id": "1", "tipo": "funcao", "expr": "x"}], {"xmin": 2, "xmax": 1})


def test_funcao_do_usuario_no_grafico():
    s = Sessao()
    avaliar("g(x) := x^3", Opcoes(), s)
    avaliar("x := 5", Opcoes(), s)  # a variável x da sessão não atrapalha o gráfico
    r = grafico({"tracos": [{"id": "1", "tipo": "funcao", "expr": "g(x)"}]}, Opcoes(), s)
    c = curva(r)
    assert c["y"][c["x"].index(2.0)] == pytest.approx(8)


def test_tabela():
    r = tabela(
        {
            "tracos": [
                {"id": "1", "tipo": "funcao", "expr": "x^2 + a"},
                {"id": "2", "tipo": "sequencia", "expr": "2u(n-1)", "iniciais": "1"},
                {"id": "3", "tipo": "parametrica", "expr": "t", "expr2": "2t"},
                {"id": "4", "tipo": "implicita", "expr": "x < y"},
            ],
            "parametros": {"a": 10},
            "inicio": 0, "passo": 0.5, "linhas": 5, "nmin": 0,
        },
        Opcoes(),
        Sessao(),
    )  # fmt: skip
    assert r["variavel"] == [0, 0.5, 1, 1.5, 2]
    nomes = [c["nome"] for c in r["colunas"]]
    assert nomes == ["F1", "U2", "X3", "Y3"]
    assert r["colunas"][0]["valores"] == [10, 10.25, 11, 12.25, 14]
    assert r["colunas"][1]["valores"] == [1, None, 2, None, 4]


def test_api_json():
    pedido = {"tracos": [{"id": "1", "tipo": "funcao", "expr": "1/x"}]}
    r = json.loads(api.grafico_json(json.dumps(pedido), "{}"))
    assert r["ok"] and r["tracos"][0]["ok"]
    r = json.loads(api.grafico_json(json.dumps({"tracos": [{"id": "1", "tipo": "xyz"}]})))
    assert not r["ok"] and "desconhecido" in r["erro"]
    r = json.loads(api.tabela_json(json.dumps({**pedido, "passo": 0})))
    assert not r["ok"]
    # 1/x em 0 não tem valor: None no JSON (não NaN, que não é JSON válido)
    r = json.loads(api.tabela_json(json.dumps({**pedido, "inicio": -1, "linhas": 3})))
    assert r["colunas"][0]["valores"] == [-1, None, 1]
