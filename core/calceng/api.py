"""Ponte entre a interface (JavaScript) e o núcleo: tudo entra e sai como JSON.

O app mantém uma única sessão (variáveis, funções e Ans) compartilhada pelas
telas Home e CAS, como na HP Prime.
"""

from __future__ import annotations

import json

import sympy as sp

from calceng import __version__
from calceng.catalogo import catalogo
from calceng.formatacao import imprimir
from calceng.latex_entrada import latex_para_texto
from calceng.motor import Opcoes, Resultado, avaliar, nomes_conhecidos, restaurar
from calceng.sessao import Sessao

SESSAO = Sessao()


def _json(obj) -> str:
    return json.dumps(obj, ensure_ascii=False)


def avaliar_json(entrada: str, opcoes_json: str = "{}") -> str:
    try:
        opcoes = Opcoes.de_dict(json.loads(opcoes_json))
    except Exception as exc:
        return _json(Resultado(ok=False, entrada=entrada, erro=str(exc)).para_dict())
    return _json(avaliar(entrada, opcoes, SESSAO).para_dict())


def avaliar_latex_json(latex: str, opcoes_json: str = "{}") -> str:
    """Modo Textbook: converte o LaTeX do editor e avalia como no modo algébrico.

    O campo `entrada` do resultado traz o texto convertido, para reutilizar no histórico.
    """
    try:
        nomes = nomes_conhecidos() | set(SESSAO.definicoes)
        texto = latex_para_texto(latex, nomes)
    except Exception as exc:
        return _json(Resultado(ok=False, entrada=latex, erro=str(exc)).para_dict())
    return avaliar_json(texto, opcoes_json)


def variaveis_json() -> str:
    itens = []
    for d in SESSAO.definicoes.values():
        valor = d.valor.expr if isinstance(d.valor, sp.Lambda) else d.valor
        texto, latex = imprimir(valor)
        itens.append(
            {
                "nome": d.nome,
                "parametros": list(d.parametros),
                "valor": texto,
                "latex": latex,
                "fonte": d.fonte,
            }  # fmt: skip
        )
    return _json(itens)


def apagar_variavel(nome: str) -> bool:
    return SESSAO.apagar(nome)


def exportar_sessao_json() -> str:
    return _json({"versao": 1, "definicoes": SESSAO.exportar()})


def importar_sessao_json(dados_json: str) -> str:
    """Substitui a sessão pela salva. Devolve a lista de erros (vazia se tudo deu certo)."""
    dados = json.loads(dados_json)
    SESSAO.limpar()
    return _json(restaurar(SESSAO, list(dados.get("definicoes", []))))


def limpar_sessao() -> None:
    SESSAO.limpar()


def catalogo_json() -> str:
    return _json({"versao": __version__, "funcoes": catalogo()})
