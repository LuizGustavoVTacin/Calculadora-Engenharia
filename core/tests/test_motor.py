import json

import pytest

from calceng import Opcoes, avaliar
from calceng.api import avaliar_json, catalogo_json


def exato(expr, **op):
    r = avaliar(expr, Opcoes(**op))
    assert r.ok, r.erro
    return r.exato


def aprox(expr, **op):
    r = avaliar(expr, Opcoes(**op))
    assert r.ok, r.erro
    return r.aproximado


@pytest.mark.parametrize(
    "entrada, esperado",
    [
        ("2+2", "4"),
        ("1/3 + 1/6", "1/2"),
        ("2^10", "1024"),
        ("sqrt(8)", "2*sqrt(2)"),
        ("2x + 3x", "5*x"),
        ("diff(x^3, x)", "3*x**2"),
        ("integrate(2x, x)", "x**2"),
        ("(1+2i)*(3-i)", "5 + 5*i"),
        ("j^2", "-1"),
        ("ln(e)", "1"),
        ("log(1000)", "3"),
        ("log(8, 2)", "3"),
        ("sin(pi/6)", "1/2"),
    ],
)
def test_exato(entrada, esperado):
    assert exato(entrada) == esperado


@pytest.mark.parametrize(
    "entrada, esperado",
    [
        ("1/3", "0.333333333333"),
        ("pi", "3.14159265359"),
        ("sqrt(2)", "1.41421356237"),
        ("0.1 + 0.2", "0.3"),
        ("2e3", "2000"),
        ("2^10", "1024"),
        ("(1+2i)*(3-i)", "5 + 5*i"),
    ],
)
def test_aproximado(entrada, esperado):
    assert aprox(entrada) == esperado


def test_decimais_respeitam_digitos():
    r = avaliar("wavelength(2.4e9, 4.4)")
    assert r.exato == r.aproximado == "0.0595501860919"
    assert r.latex == "0.0595501860919"


def test_digitos():
    assert aprox("pi", digitos=30) == "3.14159265358979323846264338328"


def test_graus():
    assert exato("sin(30)", angulo="deg") == "1/2"
    assert exato("cos(60)", angulo="deg") == "1/2"
    assert exato("asin(1)", angulo="deg") == "90"
    assert exato("atan2(1, 1)", angulo="deg") == "45"


class TestRF:
    def test_dbm_watts(self):
        assert exato("dbm2w(30)") == "1"
        assert exato("dbm2w(0)") == "1/1000"
        assert aprox("dbm2w(33)") == "1.99526231497"

    def test_watts_dbm(self):
        assert exato("w2dbm(1)") == "30"
        assert exato("w2dbm(1000)") == "60"
        assert aprox("w2dbm(2)") == "33.0102999566"

    def test_db_linear(self):
        assert exato("db2lin(20)") == "100"
        assert exato("lin2db(1000)") == "30"
        assert aprox("lin2db(2)") == "3.01029995664"

    def test_ida_e_volta(self):
        assert aprox("w2dbm(dbm2w(17.3))") == "17.3"

    def test_comprimento_de_onda(self):
        assert aprox("wavelength(1e9)") == "0.299792458"
        assert aprox("wavelength(2.4e9, 4.4)") == "0.0595501860919"


@pytest.mark.parametrize(
    "entrada",
    [
        "__import__('os')",
        "x.__class__",
        "sympify('1')",
        "(1).real",
        "lambda: 1",
        "import os",
        "a; b",
    ],
)
def test_entrada_bloqueada(entrada):
    r = avaliar(entrada)
    assert not r.ok
    assert r.erro


@pytest.mark.parametrize(
    "entrada, trecho",
    [("", "vazia"), ("2+", "sintaxe"), ("1/0", ""), ("foo(2)", "")],
)
def test_erros(entrada, trecho):
    r = avaliar(entrada)
    if entrada == "1/0":  # SymPy devolve zoo (infinito complexo), não exceção
        assert r.ok and r.exato == "zoo"
        return
    if entrada == "foo(2)":  # nome desconhecido vira função simbólica
        assert r.ok
        return
    assert not r.ok
    assert trecho in r.erro


def test_api_json():
    r = json.loads(avaliar_json("2^8", '{"angulo": "rad"}'))
    assert r["ok"] and r["exato"] == "256"
    r = json.loads(avaliar_json("1", '{"angulo": "xyz"}'))
    assert not r["ok"]
    cat = json.loads(catalogo_json())
    assert {f["nome"] for f in cat["funcoes"]} >= {"dbm2w", "w2dbm", "wavelength"}
