"""Ponte entre a interface (JavaScript) e o núcleo: tudo entra e sai como JSON."""

from __future__ import annotations

import json

from calceng import __version__
from calceng.motor import Opcoes, Resultado, avaliar
from calceng.registro import REGISTRO


def avaliar_json(entrada: str, opcoes_json: str = "{}") -> str:
    try:
        opcoes = Opcoes.de_dict(json.loads(opcoes_json))
    except Exception as exc:
        return json.dumps(Resultado(ok=False, entrada=entrada, erro=str(exc)).para_dict())
    return json.dumps(avaliar(entrada, opcoes).para_dict(), ensure_ascii=False)


def catalogo_json() -> str:
    itens = [
        {
            "nome": i.nome,
            "categoria": i.categoria,
            "descricao": i.descricao,
            "formula": i.formula,
            "referencia": i.referencia,
        }
        for i in REGISTRO.values()
    ]
    return json.dumps({"versao": __version__, "funcoes": itens}, ensure_ascii=False)
