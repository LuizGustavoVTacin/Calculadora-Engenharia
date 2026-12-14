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
from calceng.formulas import lista_formulas, resolver_resultado
from calceng.grafico import grafico, tabela
from calceng.latex_entrada import latex_para_texto
from calceng.microondas import amplificador, analisar, ler_touchstone, smith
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
    return _json(
        {"versao": 1, "definicoes": SESSAO.exportar(), "programas": SESSAO.exportar_programas()}
    )


def importar_sessao_json(dados_json: str) -> str:
    """Substitui a sessão pela salva. Devolve a lista de erros (vazia se tudo deu certo)."""
    from calceng.programas import executar

    dados = json.loads(dados_json)
    SESSAO.limpar()
    SESSAO.programas.clear()
    programas = [
        (str(p.get("nome", "")), str(p.get("codigo", ""))) for p in dados.get("programas", [])
    ]

    def rodar(nome: str, codigo: str) -> str:
        try:
            r = executar(nome, codigo, SESSAO)
            return "" if r["ok"] else f"programa {nome}: {r['erro']}"
        except Exception as exc:
            return f"programa {nome}: {exc}"

    # programas primeiro (as definições podem usar as funções deles); os que falharem,
    # talvez por usar uma variável, rodam de novo depois das definições
    falhas = [(n, c) for n, c in programas if rodar(n, c)]
    erros = restaurar(SESSAO, list(dados.get("definicoes", [])))
    erros += [e for n, c in falhas if (e := rodar(n, c))]
    return _json(erros)


def limpar_sessao() -> None:
    SESSAO.limpar()


def catalogo_json() -> str:
    return _json({"versao": __version__, "funcoes": catalogo()})


def formulas_json() -> str:
    return _json(lista_formulas())


def resolver_formula_json(
    id_formula: str, valores_json: str, alvo: str = "", opcoes_json: str = "{}", chute: str = ""
) -> str:
    """Solve: resolve a fórmula para `alvo` (vazio = a única variável sem valor)."""
    try:
        r = resolver_resultado(
            id_formula, json.loads(valores_json), alvo or None,
            Opcoes.de_dict(json.loads(opcoes_json)), SESSAO, chute or None,
        )  # fmt: skip
        return _json({"ok": True, **r})
    except Exception as exc:
        return _json({"ok": False, "erro": str(exc)})


def grafico_json(pedido_json: str, opcoes_json: str = "{}") -> str:
    """Amostra os traços do gráfico (ver calceng.grafico.grafico)."""
    try:
        r = grafico(json.loads(pedido_json), Opcoes.de_dict(json.loads(opcoes_json)), SESSAO)
        return _json({"ok": True, **r})
    except Exception as exc:
        return _json({"ok": False, "erro": str(exc)})


def tabela_json(pedido_json: str, opcoes_json: str = "{}") -> str:
    """Visão Tabela do gráfico (ver calceng.grafico.tabela)."""
    try:
        r = tabela(json.loads(pedido_json), Opcoes.de_dict(json.loads(opcoes_json)), SESSAO)
        return _json({"ok": True, **r})
    except Exception as exc:
        return _json({"ok": False, "erro": str(exc)})


def _protegido(fn) -> str:
    try:
        return _json({"ok": True, **fn()})
    except Exception as exc:
        return _json({"ok": False, "erro": str(exc)})


def touchstone_json(texto: str, nome: str = "") -> str:
    """Lê um arquivo Touchstone (texto) e devolve os parâmetros S e as métricas por frequência."""
    return _protegido(lambda: analisar(ler_touchstone(texto, nome)))


def smith_json(pedido_json: str) -> str:
    """Pontos da carta de Smith (ver calceng.microondas.smith)."""
    return _protegido(lambda: smith(json.loads(pedido_json), SESSAO))


def amplificador_json(pedido_json: str) -> str:
    """Estabilidade e casamento de um transistor (ver calceng.microondas.amplificador)."""
    return _protegido(lambda: amplificador(json.loads(pedido_json), SESSAO))


def estatistica1_json(pedido_json: str) -> str:
    from calceng.estatistica import uma_variavel

    return _protegido(lambda: uma_variavel(json.loads(pedido_json), SESSAO))


def estatistica2_json(pedido_json: str) -> str:
    from calceng.estatistica import duas_variaveis

    pedido = json.loads(pedido_json)
    return _protegido(lambda: duas_variaveis(pedido, SESSAO, int(pedido.get("digitos", 6))))


def inferencia_json(pedido_json: str) -> str:
    from calceng.estatistica import inferencia

    return _protegido(lambda: inferencia(json.loads(pedido_json), SESSAO))


def probabilidade_json(pedido_json: str) -> str:
    from calceng.estatistica import probabilidade

    return _protegido(lambda: probabilidade(json.loads(pedido_json)))


def tvm_json(pedido_json: str) -> str:
    from calceng.financas import tvm

    return _protegido(lambda: tvm(json.loads(pedido_json), SESSAO))


def amortizacao_json(pedido_json: str) -> str:
    from calceng.financas import amortizacao

    return _protegido(lambda: amortizacao(json.loads(pedido_json), SESSAO))


def fluxo_caixa_json(pedido_json: str) -> str:
    from calceng.financas import fluxo_caixa

    return _protegido(lambda: fluxo_caixa(json.loads(pedido_json), SESSAO))


def taxas_json(pedido_json: str) -> str:
    from calceng.financas import taxas

    return _protegido(lambda: taxas(json.loads(pedido_json), SESSAO))


# ---------------------------------------------------------------- programas e planilha (F8)


def programa_executar_json(nome: str, codigo: str, opcoes_json: str = "{}") -> str:
    from calceng.programas import executar

    return _protegido(
        lambda: executar(nome, codigo, SESSAO, Opcoes.de_dict(json.loads(opcoes_json)))
    )


def programa_apagar_json(nome: str) -> str:
    from calceng.programas import apagar

    return _protegido(lambda: {"apagado": apagar(nome, SESSAO)})


def programas_json() -> str:
    from calceng.programas import EXEMPLOS, listar

    return _protegido(lambda: {"programas": listar(SESSAO), "exemplos": EXEMPLOS})


def planilha_json(pedido_json: str, opcoes_json: str = "{}") -> str:
    from calceng.planilha import calcular

    return _protegido(
        lambda: calcular(json.loads(pedido_json), Opcoes.de_dict(json.loads(opcoes_json)), SESSAO)
    )


def planilha_importar_json(expressao: str, opcoes_json: str = "{}") -> str:
    from calceng.planilha import importar

    return _protegido(lambda: importar(expressao, Opcoes.de_dict(json.loads(opcoes_json)), SESSAO))
