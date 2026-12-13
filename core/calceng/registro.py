"""Registro das funções que o usuário pode chamar nas expressões.

Cada função registrada leva metadados (categoria, descrição, fórmula, referência),
que mais tarde alimentam o catálogo de comandos com ajuda.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class InfoFuncao:
    nome: str
    categoria: str
    descricao: str
    formula: str = ""
    referencia: str = ""
    funcao: Callable | None = None


REGISTRO: dict[str, InfoFuncao] = {}


def funcao(
    categoria: str,
    descricao: str,
    formula: str = "",
    referencia: str = "",
    nome: str | None = None,
):
    """Registra uma função para uso nas expressões da calculadora."""

    def decorar(fn: Callable) -> Callable:
        chave = nome or fn.__name__
        if chave in REGISTRO:
            raise ValueError(f"função já registrada: {chave}")
        REGISTRO[chave] = InfoFuncao(chave, categoria, descricao, formula, referencia, fn)
        return fn

    return decorar
