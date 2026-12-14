"""Conversão do LaTeX do modo Textbook (MathLive) para a sintaxe da calculadora."""

import json

import pytest

from calceng import api
from calceng.latex_entrada import latex_para_texto
from calceng.motor import Opcoes, avaliar, nomes_conhecidos
from calceng.sessao import Sessao

NOMES = nomes_conhecidos()


def valor(latex, sessao=None, **op):
    sessao = sessao or Sessao()
    texto = latex_para_texto(latex, NOMES | set(sessao.definicoes))
    r = avaliar(texto, Opcoes(**op), sessao)
    assert r.ok, f"{latex} → {texto}: {r.erro}"
    return r.exato


@pytest.mark.parametrize(
    "latex, esperado",
    [
        (r"\frac{1}{2}+\sqrt{8}", "1/2 + 2*sqrt(2)"),
        (r"2^{10}", "1024"),
        (r"12+34", "46"),
        (r"x^{2}+2x", "x**2 + 2*x"),
        (r"xy", "x*y"),
        (r"\sin\left(\frac{\pi}{6}\right)", "1/2"),
        (r"\sin^{2}\left(x\right)+\cos^{2}\left(x\right)", "sin(x)**2 + cos(x)**2"),
        (r"\sin^{-1}(1)", "pi/2"),
        (r"e^{i\pi}", "-1"),
        (r"\exponentialE^{\imaginaryI\pi}", "-1"),
        (r"\ln(e)", "1"),
        (r"\log(1000)", "3"),
        (r"\log_{2}(8)", "3"),
        (r"\sqrt[3]{27}", "3"),
        (r"\left|-5\right|", "5"),
        (r"|3-7|", "4"),
        (r"5!", "120"),
        (r"2\cdot3", "6"),
        (r"1.5\times10^{3}", "1500"),
        (r"\int_{0}^{1}x^{2}\,dx", "1/3"),
        (r"\int_0^1 x^2\,\mathrm{d}x", "1/3"),
        (r"\int x\sin(x)\,dx", "-x*cos(x) + sin(x)"),
        (r"\frac{d}{dx}x^{3}", "3*x**2"),
        (r"\frac{\mathrm{d}}{\mathrm{d}x}\sin(x)", "cos(x)"),
        (r"\frac{d^{2}}{dx^{2}}x^{3}", "6*x"),
        (r"\sum_{k=1}^{100}k", "5050"),
        (r"\sum_{k=1}^{n}k+1", "n**2/2 + n/2 + 1"),
        (r"\prod_{k=1}^{5}k", "120"),
        (r"\lim_{x\to0}\frac{\sin(x)}{x}", "1"),
        (r"\begin{bmatrix}1&2\\3&4\end{bmatrix}", "[[1, 2], [3, 4]]"),
        (r"\begin{vmatrix}1&2\\3&4\end{vmatrix}", "-2"),
        (r"\left\{1,2,3\right\}\cdot2", "{2, 4, 6}"),
        (r"\operatorname{zscore}(85,70,10)", "3/2"),
        (r"zscore(85,70,10)", "3/2"),
        (r"\cos(60^{\circ})", "1/2"),
        (r"\cos(60\degree)", "1/2"),
        (r"2\angle90\degree", "2*i"),
        (r"\alpha+\alpha", "2*α"),
        (r"R_{L}+R_{L}", "2*R_L"),
        (r"x^2=4", "x**2 = 4"),
    ],
)
def test_conversao(latex, esperado):
    assert valor(latex) == esperado


def test_variaveis_do_usuario_viram_nome():
    s = Sessao()
    avaliar("Rload := 50", sessao=s)
    assert valor(r"Rload\cdot2", s) == "100"
    assert valor(r"ab", s) == "a*b"


def test_definicao_textbook():
    s = Sessao()
    valor(r"f(x)\coloneq x^{2}", s)
    assert valor(r"f(3)", s) == "9"


@pytest.mark.parametrize(
    "latex, trecho",
    [
        (r"\frac{1}{\placeholder{}}", "preencha"),
        (r"\int x", "diferencial"),
        (r"\badcommand{1}", "não suportado"),
        (r"\sum k", "índice"),
    ],
)
def test_erros(latex, trecho):
    with pytest.raises(ValueError, match=trecho):
        latex_para_texto(latex, NOMES)


def test_api_latex():
    api.limpar_sessao()
    r = json.loads(api.avaliar_latex_json(r"\frac{3}{4}+\frac{1}{4}"))
    assert r["ok"] and r["exato"] == "1"
    assert r["entrada"] == "((3)/(4)) + ((1)/(4))"
    r = json.loads(api.avaliar_latex_json(r"\badcommand"))
    assert not r["ok"] and "não suportado" in r["erro"]
