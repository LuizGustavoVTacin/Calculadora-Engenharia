"""F8 — Planilha e programas do usuário (a geometria dinâmica roda só na interface)."""

import json

import pytest

from calceng import api
from calceng.motor import Opcoes, avaliar
from calceng.planilha import calcular, importar, traduzir
from calceng.programas import EXEMPLOS, executar, listar
from calceng.sessao import Sessao


def planilha(celulas: dict, sessao: Sessao | None = None, **opcoes) -> dict:
    return calcular({"celulas": celulas}, Opcoes(**opcoes), sessao or Sessao())["celulas"]


# ---------------------------------------------------------------- planilha


def test_traducao_de_referencias_e_intervalos():
    assert traduzir("A1 + $B$2*C$3") == ("A1 + B2*C3", {"A1", "B2", "C3"})
    expr, deps = traduzir("sum(A1:A3)")
    assert expr == "sum({A1, A2, A3})" and deps == {"A1", "A2", "A3"}
    expr, _ = traduzir("det(A1:B2)")
    assert expr == "det([[A1, B1], [A2, B2]])"
    assert traduzir("sin(x) + S11x")[1] == set()  # nomes que só parecem células
    with pytest.raises(ValueError, match="definir"):
        traduzir("A1 := 2")


def test_calculo_em_ordem_de_dependencia():
    c = planilha({"A3": "=A1+A2", "A1": "1", "A2": "2,5", "A4": "=sum(A1:A3)", "D1": "=A1/3"})
    assert c["A2"]["exato"] == "2.5" and c["A3"]["exato"] == "3.5" and c["A4"]["exato"] == "7"
    assert c["D1"] == {"tipo": "formula", "exato": "1/3", "aproximado": "0.333333333333"}
    assert planilha({"A1": "=Z9 + 1"})["A1"]["exato"] == "1"  # vazia vale 0


def test_erros_texto_e_ciclos():
    c = planilha({"B1": "Total", "B2": "=B1*2", "C1": "=C2", "C2": "=C1", "D1": "=C1+1"})
    assert c["B1"] == {"tipo": "texto", "texto": "Total"}
    assert c["B2"]["erro"] == "B1 contém texto"
    assert c["C1"]["erro"] == c["C2"]["erro"] == "referência circular"
    assert c["D1"]["erro"] == "C1 tem erro"
    assert "sintaxe" in planilha({"A1": "=2+*3"})["A1"]["erro"]


def test_sessao_opcoes_e_simbolico():
    s = Sessao()
    avaliar("R := 50", Opcoes(), s)
    avaliar("f(x) := x^2", Opcoes(), s)
    c = planilha({"A1": "=R*2", "A2": "=f(A1)", "A3": "=sin(30)"}, s, angulo="deg")
    assert [c[k]["exato"] for k in ("A1", "A2", "A3")] == ["100", "10000", "1/2"]
    c = planilha({"A1": "=x^2", "A2": "=diff(A1, x)"}, s)
    assert c["A2"]["exato"] == "2*x"
    assert "sem valor" in planilha({"A1": "=x^2"}, s, modo="home")["A1"]["erro"]
    assert set(s.definicoes) == {"R", "f"}  # a planilha não cria variáveis


def test_exportar_e_importar():
    s = Sessao()
    r = calcular(
        {
            "celulas": {"A1": "1", "A2": "=A1*2", "B1": "3", "B2": "4"},
            "exportar": {"intervalo": "A1:A2", "nome": "L1"},
        },
        Opcoes(),
        s,
    )
    assert r["exportado"] == "L1 := {1, 2}"
    assert avaliar("L1*3", Opcoes(), s).exato == "{3, 6}"
    r = calcular(
        {"celulas": {"A1": "1", "B2": "4"}, "exportar": {"intervalo": "A1:B2", "nome": "M"}},
        Opcoes(),
        s,
    )
    assert r["exportado"] == "M := [[1, 0], [0, 4]]"
    assert importar("L1", Opcoes(), s) == {"grade": [["1"], ["2"]]}
    assert importar("[[1, 2], [3, 4]]", Opcoes(), s)["grade"] == [["1", "2"], ["3", "4"]]
    with pytest.raises(ValueError, match="nome"):
        calcular({"celulas": {}, "exportar": {"intervalo": "A1:A2", "nome": "sin"}}, Opcoes(), s)


def test_funcoes_de_planilha():
    s = Sessao()
    assert avaliar("ifte(3 > 2, 10, 20)", Opcoes(), s).exato == "10"
    assert avaliar("ifte(0, 10, 20)", Opcoes(), s).exato == "20"
    assert avaliar("count({1, 5, 8, 12}, x > 4)", Opcoes(), s).exato == "3"
    assert avaliar("sum([[1, 2], [3, 4]])", Opcoes(), s).exato == "10"
    assert planilha({"A1": "5", "B1": "=ifte(A1 > 3, 1, 0)"})["B1"]["exato"] == "1"


# ---------------------------------------------------------------- programas


def test_exemplos_rodam_e_viram_funcoes():
    s = Sessao()
    for nome, codigo in EXEMPLOS.items():
        r = executar(nome, codigo, s)
        assert r["ok"], r
    assert "[2.0, 1.0]" in executar("bhaskara", EXEMPLOS["bhaskara"], s)["saida"]
    assert avaliar("fib(8)", Opcoes(), s).exato == "{0, 1, 1, 2, 3, 5, 8, 13}"
    assert float(avaliar("bissec(x^3 - 2, 0, 2)", Opcoes(), s).aproximado) == pytest.approx(
        2 ** (1 / 3)
    )
    assert {f["assinatura"] for p in listar(s) for f in p["funcoes"]} >= {"fib(n)"}


def test_programa_usa_calculadora_e_converte_retornos():
    s = Sessao()
    avaliar("R := 3", Opcoes(), s)
    codigo = (
        "import numpy as np\n"
        "def dobro(x):\n    'O dobro.'\n    return 2*x\n"
        "def arr(n):\n    return np.arange(int(n))\n"
        "def mat():\n    return np.eye(2)\n"
        "def _privada():\n    return 1\n"
        "print(calc('R*2'), valor('R'), dobro(sin(pi/2)))\n"
    )
    r = executar("util", codigo, s)
    assert r["ok"] and r["saida"] == "6 3 2\n"
    assert [f["nome"] for f in r["funcoes"]] == ["dobro", "arr", "mat"]
    assert r["funcoes"][0]["doc"] == "O dobro."
    assert avaliar("dobro(R)", Opcoes(), s).exato == "6"
    assert avaliar("arr(3)", Opcoes(), s).exato == "{0, 1, 2}"
    assert avaliar("mat()", Opcoes(), s).aproximado.startswith("[[1")
    assert not avaliar("_privada()", Opcoes(), s).ok


def test_erros_de_programa():
    s = Sessao()
    r = executar("p", "x = [1, 2\n", s)
    assert not r["ok"] and r["erro"].startswith("linha 1: erro de sintaxe")
    r = executar("p", "print('antes')\ny = 1\nz = y / 0\n", s)
    assert r["saida"] == "antes\n" and r["erro"] == "linha 3: ZeroDivisionError: division by zero"
    assert "input()" in executar("p", "input()", s)["erro"]
    r = executar("p", "def sin(x):\n    return 1\ndef h(x):\n    return nada\n", s)
    assert r["ok"] and "nome da calculadora" in r["avisos"][0]
    assert avaliar("sin(0)", Opcoes(), s).exato == "0"  # a função embutida continua valendo
    assert "h: name 'nada'" in avaliar("h(1)", Opcoes(), s).erro
    r = executar("q", "def h(x):\n    return 1\n", s)
    assert "outro programa" in r["avisos"][0]
    with pytest.raises(ValueError, match="nome do programa"):
        executar("1x", "", s)


def test_retorno_invalido():
    s = Sessao()
    executar("p", "def nada():\n    pass\ndef txt():\n    return 'a'\n", s)
    assert "faltou return" in avaliar("nada()", Opcoes(), s).erro
    assert "texto" in avaliar("txt()", Opcoes(), s).erro


def test_sessao_salva_programas():
    api.limpar_sessao()
    api.SESSAO.programas.clear()
    assert json.loads(api.programa_executar_json("fibo", EXEMPLOS["fibonacci"]))["ok"]
    assert (
        json.loads(api.programa_executar_json("usa", "k = valor('R')\ndef kk():\n    return k\n"))[
            "ok"
        ]
        is False
    )
    api.avaliar_json("R := 7")
    api.avaliar_json("F := fib(4)")
    salvo = api.exportar_sessao_json()
    api.limpar_sessao()
    api.SESSAO.programas.clear()
    assert json.loads(api.importar_sessao_json(salvo)) == []  # "usa" roda de novo depois de R
    assert json.loads(api.avaliar_json("F"))["exato"] == "{0, 1, 1, 2}"
    lista = json.loads(api.programas_json())
    assert {p["nome"] for p in lista["programas"]} == {"fibo", "usa"} and "bhaskara" in lista[
        "exemplos"
    ]
    assert json.loads(api.programa_apagar_json("usa"))["apagado"]
    api.limpar_sessao()
    api.SESSAO.programas.clear()


def test_api_planilha():
    r = json.loads(api.planilha_json(json.dumps({"celulas": {"A1": "2", "A2": "=A1^10"}})))
    assert r["ok"] and r["celulas"]["A2"]["exato"] == "1024"
    assert not json.loads(api.planilha_json(json.dumps({"celulas": {"ZZ1": "1"}})))["ok"]
    assert json.loads(api.planilha_importar_json("{1, 2}"))["grade"] == [["1"], ["2"]]


def test_revisao_saidas_de_programa():
    from calceng import programas as pg
    from calceng.motor import Opcoes, avaliar
    from calceng.sessao import Sessao

    o, s = Opcoes(), Sessao()
    cod = (
        "def dic():\n    return {'a': 1}\n\n"
        "def ger():\n    return (k for k in range(3))\n\n"
        "def ver(x):\n    return x > 2\n"
    )
    assert pg.executar("rev", cod, s, o)["ok"]
    for e in ("dic()", "ger()"):
        r = avaliar(e, o, s)
        assert not r.ok and "não usa" in r.erro, r.erro
    assert avaliar("ver(3)", o, s).exato == "true"
    assert pg.executar("rev2", "def sim():\n    return 1 < 2\n", s, o)["ok"]
    assert avaliar("sim()", o, s).exato == "true"
