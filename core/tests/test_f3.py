"""F3 — Gráficos (função, paramétrica, polar, sequência, implícita, tabela) e
antenas/arranjos.

Os valores de antenas vêm de exemplos de livro (Balanis, Antenna Theory) ou de
resultados clássicos fáceis de conferir à mão.
"""

import json
import math

import numpy as np
import pytest
import sympy as sp

from calceng import api
from calceng.formulas import resolver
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


# ---------------------------------------------------------------- antenas


@pytest.mark.parametrize(
    "expr, esperado, rel",
    [
        ("dipoler(0.5)", 73.08, 1e-3),  # Balanis: Rr ≈ 73 Ω
        ("lin2db(10^(dipoled(0.5)/10))", 2.15, 2e-3),  # 1,64 → 2,15 dBi
        ("10^(dipoled(0.5)/10)", 1.641, 1e-3),  # 4/Cin(2π), Cin(2π) = 2,4376
        ("dipoler(1)", 199.1, 2e-3),  # dipolo de onda inteira: ≈ 199 Ω
        ("10^(dipoled(1)/10)", 2.41, 2e-3),  # onda inteira: Fmax = 2, Q = Cin(4π)/2 → 2,41
        ("monopoler(0.25)", 36.54, 1e-3),  # metade do dipolo de meia onda
        ("monopoled(0.25) - dipoled(0.5)", 3.0103, 1e-4),
        ("dipolerin(0.02)/(20*pi^2*0.02^2)", 1.0, 1e-3),  # dipolo curto: Rin = 20π²(l/λ)²
        ("dipolerin(0.5) - dipoler(0.5)", 0.0, 1e-12),
        ("loopr(0.1)", 20 * math.pi**2 * 1e-4, 1e-12),
        ("loopr(0.1, 5)", 20 * math.pi**2 * 1e-4 * 25, 1e-12),
        ("helixd(10, 1, 0.25)", 10 * math.log10(37.5), 1e-12),
        ("helixzin(1)", 140, 1e-12),
        ("aeff(0, c0)", 1 / (4 * math.pi), 1e-12),  # isotrópica em λ = 1 m
        ("aeff2g(aeff(23, 3e9), 3e9)", 23, 1e-12),
        ("dishgain(1, c0/0.01, 1)", 10 * math.log10((math.pi * 100) ** 2), 1e-12),
        ("dkraus(pi/6, pi/6)", 10 * math.log10(41253 / 900), 1e-12),
        ("farfield(1, c0)", 2, 1e-12),
        ("plf(pi/4)", 10 * math.log10(2), 1e-12),
    ],
)  # fmt: skip
def test_antenas(expr, esperado, rel):
    assert num(expr) == pytest.approx(esperado, rel=rel), expr


def test_patch_balanis_exemplo_14_1():
    # f0 = 10 GHz, εr = 2,2, h = 0,1588 cm → W = 1,186 cm, εreff = 1,972, L = 0,906 cm
    w, comprimento = lista("patch(10e9, 2.2, 0.1588e-2)")
    assert w == pytest.approx(1.186e-2, rel=1e-3)
    assert comprimento == pytest.approx(0.906e-2, rel=1e-3)
    assert num("patcheps(1.186e-2, 0.1588e-2, 2.2)") == pytest.approx(1.972, rel=1e-3)


def test_angulos_seguem_o_modo():
    assert num("scanbeta(0.5, 60)", angulo="deg") == pytest.approx(-90)
    assert num("scanbeta(0.5, pi/3)") == pytest.approx(-math.pi / 2)
    assert num("dishhpbw(1, c0)", angulo="deg") == pytest.approx(70)
    assert num("dkraus(30, 30)", angulo="deg") == pytest.approx(num("dkraus(pi/6, pi/6)"))
    assert num("af(4, 0.5, 0, 90)", angulo="deg") == pytest.approx(1)
    # o símbolo de grau funciona em qualquer modo
    assert num("gratingd(60°)") == pytest.approx(2 / 3)


# ---------------------------------------------------------------- arranjos


def _af(pesos, psi):
    pesos = np.asarray(pesos, float)
    k = np.arange(len(pesos))
    return np.abs(np.exp(1j * np.outer(psi, k)) @ pesos) / pesos.sum()


def test_fator_de_arranjo_uniforme():
    assert num("af(8, 0.5, 0, pi/2)") == 1  # broadside: máximo em θ = 90°
    assert num("af(8, 0.5, 0, acos(1/4))") == pytest.approx(0, abs=1e-12)  # primeiro nulo
    # af e afw com pesos iguais dão o mesmo padrão
    for theta in (0.3, 1.0, 2.0):
        assert num(f"afw({{1,1,1,1,1,1}}, 0.3, 0.4, {theta})") == pytest.approx(
            num(f"af(6, 0.3, 0.4, {theta})"), rel=1e-12
        )
    # primeiro lóbulo secundário do uniforme: −13,26 dB para N grande
    psi = np.linspace(2 * np.pi / 50 * 1.001, np.pi, 20000)
    assert 20 * np.log10(_af(np.ones(50), psi).max()) == pytest.approx(-13.26, abs=0.02)


def test_pesos_binomiais():
    assert lista("binomw(5)") == [1, 4, 6, 4, 1]
    assert lista("binomw(1)") == [1]


@pytest.mark.parametrize("n, r_db", [(5, 20), (8, 30), (10, 26), (11, 40)])
def test_dolph_chebyshev_lobulos_iguais(n, r_db):
    pesos = lista(f"chebw({n}, {r_db})")
    assert pesos[0] == pytest.approx(1) and pesos == pytest.approx(pesos[::-1])
    x0 = math.cosh(math.acosh(10 ** (r_db / 20)) / (n - 1))
    psi_nulo = 2 * math.acos(math.cos(math.pi / (2 * (n - 1))) / x0)
    psi = np.linspace(psi_nulo, np.pi, 20000)
    padrao = _af(pesos, psi) / _af(pesos, np.array([0.0]))[0]
    assert 20 * np.log10(padrao.max()) == pytest.approx(-r_db, abs=1e-6)


def test_diretividade_do_arranjo():
    assert num("arrayd(10, 0.5)") == pytest.approx(10)  # D0 = N para d = λ/2
    # aproximação 2Nd (broadside) para arranjo longo
    assert 10 ** (num("arrayd(40, 0.3)") / 10) == pytest.approx(2 * 40 * 0.3, rel=0.03)
    # endfire ordinário (β = −kd): aproximação 4Nd
    assert 10 ** (num("arrayd(40, 0.2, -2*pi*0.2)") / 10) == pytest.approx(4 * 40 * 0.2, rel=0.05)
    # HPBW: N = 10, d = λ/2 → ≈ 10,2°
    assert num("arrayhpbw(10, 0.5)", angulo="deg") == pytest.approx(10.16, abs=0.01)
    assert num("gratingd(pi/2)") == 1


def test_erros_de_arranjo():
    for expr, msg in [
        ("af(2.5, 0.5, 0, 1)", "inteiro"),
        ("afw(3, 0.5, 0, 1)", "lista"),
        ("chebw(5, -3)", "positivo"),
        ("dipolepat(L, 1)", "numérico"),
    ]:
        r = avaliar(expr, Opcoes())
        assert not r.ok and msg in r.erro, expr


@pytest.mark.parametrize(
    "id_formula, valores, alvo, esperado",
    [
        ("aeff", {"G": "0", "f": "299792458"}, "Ae", 1 / (4 * math.pi)),
        ("parabolica", {"G": "40", "D": "1.2", "f": "12G"}, "η", None),
        ("fraunhofer", {"R": "2", "f": "299792458"}, "D", 1),
        ("kraus", {"D": "10*log(41253/900)", "Θ1": "30"}, "Θ2", 30),
    ],
)
def test_solve_antenas(id_formula, valores, alvo, esperado):
    (s,) = resolver(id_formula, valores, alvo)
    if esperado is not None:
        assert float(s) == pytest.approx(esperado, rel=1e-12)
    else:
        assert 0 < float(s) < 1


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
    t = [Traco("1", "funcao", "k*x + m + 2e3 + 3x2 + af(N, 0.5, 0, x)")]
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
    r = plot([{"id": "1", "tipo": "polar", "expr": "r = af(N, 0.5, 0, θ)", "db": True}],
             {"piso_db": -30}, {"N": 8}, angulo="deg")  # fmt: skip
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
