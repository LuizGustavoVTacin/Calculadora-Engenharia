"""Registro das funções que o usuário pode chamar nas expressões.

Cada função registrada leva metadados (categoria, descrição, sintaxe, fórmula,
referência, exemplo), que alimentam o catálogo de comandos com ajuda.
"""

from __future__ import annotations

import functools
import inspect
from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class InfoFuncao:
    nome: str
    categoria: str
    descricao: str
    sintaxe: str = ""
    formula: str = ""
    referencia: str = ""
    exemplo: str = ""
    funcao: Callable | None = None
    angulos: tuple[int, ...] = ()  # posições dos argumentos que são ângulos
    # True: o resultado é um ângulo. Tupla: posições dos ângulos numa lista/vetor resultado
    # (numa matriz com várias linhas, as colunas que são ângulos).
    retorna_angulo: bool | tuple[int, ...] = False


REGISTRO: dict[str, InfoFuncao] = {}


def _sintaxe(nome: str, fn: Callable) -> str:
    partes = []
    for p in inspect.signature(fn).parameters.values():
        if p.kind is p.VAR_POSITIONAL:
            partes.append(f"{p.name}…")
        elif p.default is p.empty:
            partes.append(p.name)
        else:
            partes.append(f"[{p.name}={p.default}]")
    return f"{nome}({', '.join(partes)})"


def funcao(
    categoria: str,
    descricao: str,
    formula: str = "",
    referencia: str = "",
    nome: str | None = None,
    exemplo: str = "",
    sintaxe: str = "",
    por_elemento: bool = False,
    angulos: tuple[int, ...] = (),
    retorna_angulo: bool | tuple[int, ...] = False,
    aproximada: bool = False,
):
    """Registra uma função para uso nas expressões da calculadora.

    Com `por_elemento=True`, chamar a função com listas aplica-a a cada elemento:
    w2dbm({1, 2, 10}) → {30, 33.01…, 40}.

    Com `aproximada=True`, um resultado numérico sai em decimal. É para fórmulas empíricas
    de coeficientes decimais (Hata, microfita): a forma exata delas é uma expressão enorme,
    que o SymPy leva minutos para simplificar ou nem consegue escrever.

    A função recebe e devolve ângulos em radianos. `angulos` (posições dos argumentos)
    e `retorna_angulo` dizem ao motor o que converter quando a calculadora está em graus.
    """

    def decorar(fn: Callable) -> Callable:
        chave = nome or fn.__name__
        if chave in REGISTRO:
            raise ValueError(f"função já registrada: {chave}")
        chamada = base = fn
        if aproximada:

            @functools.wraps(fn)
            def base(*args, **kwargs):
                r = fn(*args, **kwargs)
                return r.evalf(30) if getattr(r, "is_number", False) else r

            chamada = base
        if por_elemento:
            from calceng.lista import aplicar

            @functools.wraps(fn)
            def chamada(*args, **kwargs):
                return aplicar(lambda *a: base(*a, **kwargs), *args)

        REGISTRO[chave] = InfoFuncao(
            chave,
            categoria,
            descricao,
            sintaxe or _sintaxe(chave, fn),
            formula,
            referencia,
            exemplo,
            chamada,
            angulos,
            retorna_angulo,
        )
        return fn

    return decorar
