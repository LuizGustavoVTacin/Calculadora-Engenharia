"""Planilha: células com números, texto ou fórmulas (=…) avaliadas pelo motor da calculadora.

Referências: A1 … Z999 (o $ de referência absoluta é aceito e ignorado no cálculo; ele só
importa ao copiar). Intervalos: A1:A10 vira uma lista {A1, …, A10}; A1:C3 vira a matriz
[[A1, B1, C1], …]. Célula vazia vale 0; célula de texto não pode entrar em conta.

As fórmulas veem as variáveis e funções da sessão (R, f(x), programas…) e usam as opções
da calculadora (CAS exato ou Home numérico, graus ou radianos). Cada recálculo usa uma cópia
da sessão: a planilha não cria variáveis na calculadora, a não ser pelo "exportar".
"""

from __future__ import annotations

import re

import sympy as sp

from calceng.lista import Lista
from calceng.motor import Opcoes, avaliar
from calceng.sessao import Definicao, Sessao

COLUNAS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
MAX_LINHAS = 999
MAX_CELULAS = 3000

_REF = r"\$?([A-Z])\$?([1-9]\d{0,2})"
_RE_REF = re.compile(rf"(?<![A-Za-z0-9_$]){_REF}(?![A-Za-z0-9_(])")
_RE_INTERVALO = re.compile(rf"(?<![A-Za-z0-9_$]){_REF}\s*:\s*{_REF}(?![A-Za-z0-9_(])")
_RE_CELULA = re.compile(r"^([A-Z])([1-9]\d{0,2})$")
_RE_NUMERO = re.compile(r"^[+-]?(\d+([.,]\d*)?|[.,]\d+)([eE][+-]?\d+)?$")


def _ref(col: str, lin: str | int) -> str:
    return f"{col}{int(lin)}"


def _intervalo(c1: str, l1: str, c2: str, l2: str) -> list[list[str]]:
    i1, i2 = sorted((COLUNAS.index(c1), COLUNAS.index(c2)))
    j1, j2 = sorted((int(l1), int(l2)))
    if (i2 - i1 + 1) * (j2 - j1 + 1) > MAX_CELULAS:
        raise ValueError("intervalo grande demais")
    return [[_ref(COLUNAS[i], j) for i in range(i1, i2 + 1)] for j in range(j1, j2 + 1)]


def traduzir(formula: str) -> tuple[str, set[str]]:
    """Fórmula da planilha → expressão da calculadora, e as células de que ela depende."""
    if ":=" in formula or "▶" in formula:
        raise ValueError("fórmulas não podem definir variáveis")
    deps: set[str] = set()

    def intervalo(m: re.Match) -> str:
        grade = _intervalo(*m.groups())
        for linha in grade:
            deps.update(linha)
        if len(grade) == 1 or all(len(linha) == 1 for linha in grade):
            itens = [r for linha in grade for r in linha]
            return "{" + ", ".join(itens) + "}"
        return "[" + ", ".join("[" + ", ".join(linha) + "]" for linha in grade) + "]"

    texto = _RE_INTERVALO.sub(intervalo, formula)

    def ref(m: re.Match) -> str:
        r = _ref(*m.groups())
        deps.add(r)
        return r

    texto = _RE_REF.sub(ref, texto)
    return texto, deps


def _classificar(conteudo: str) -> tuple[str, str]:
    c = conteudo.strip()
    if c.startswith("="):
        return "formula", c[1:].strip()
    if _RE_NUMERO.match(c):
        return "numero", c.replace(",", ".")
    return "texto", conteudo


def calcular(pedido: dict, opcoes: Opcoes, sessao: Sessao) -> dict:
    """{celulas: {"A1": "texto digitado"}} → {celulas: {"A1": {tipo, exato, aproximado, erro}}}.

    Com `exportar: {intervalo: "A1:A5", nome: "L1"}` define a variável na sessão real.
    """
    brutas = {
        k.upper(): str(v) for k, v in dict(pedido.get("celulas") or {}).items() if str(v).strip()
    }
    if len(brutas) > MAX_CELULAS:
        raise ValueError(f"no máximo {MAX_CELULAS} células preenchidas")
    for k in brutas:
        m = _RE_CELULA.match(k)
        if not m:
            raise ValueError(f"célula inválida: {k}")

    tipos: dict[str, tuple[str, str]] = {}
    deps: dict[str, set[str]] = {}
    saida: dict[str, dict] = {}
    for k, v in brutas.items():
        tipo, corpo = _classificar(v)
        tipos[k] = (tipo, corpo)
        deps[k] = set()
        if tipo == "formula":
            try:
                expr, d = traduzir(corpo)
                tipos[k] = (tipo, expr)
                deps[k] = d
            except ValueError as exc:
                saida[k] = {"tipo": tipo, "erro": str(exc)}

    # ordem topológica (DFS); ciclos ficam marcados
    ordem: list[str] = []
    estado: dict[str, int] = {}  # 1 = visitando, 2 = pronto
    em_ciclo: set[str] = set()

    def visitar(k: str, pilha: list[str]) -> None:
        if estado.get(k) == 2:
            return
        if estado.get(k) == 1:
            em_ciclo.update(pilha[pilha.index(k) :])
            return
        estado[k] = 1
        pilha.append(k)
        for d in sorted(deps.get(k, ())):
            if d in brutas:
                visitar(d, pilha)
        pilha.pop()
        estado[k] = 2
        ordem.append(k)

    for k in sorted(brutas):
        visitar(k, [])

    temp = Sessao()
    temp.definicoes = dict(sessao.definicoes)
    temp.programas = sessao.programas
    temp.ans = sessao.ans
    # células vazias referenciadas valem 0
    vazias = {d for ds in deps.values() for d in ds} - set(brutas)
    for r in vazias:
        temp.definir(Definicao(r, sp.Integer(0), "0"))
    for r in brutas:  # uma variável da sessão com nome de célula não vaza para a planilha
        temp.definicoes.pop(r, None)

    for k in ordem:
        tipo, corpo = tipos[k]
        if k in saida:
            continue
        if k in em_ciclo:
            saida[k] = {"tipo": tipo, "erro": "referência circular"}
            continue
        if tipo == "texto":
            saida[k] = {"tipo": "texto", "texto": corpo}
            continue
        ruins = sorted(
            d
            for d in deps[k]
            if d in brutas and (saida.get(d, {}).get("erro") or tipos[d][0] == "texto")
        )
        if ruins:
            d = ruins[0]
            motivo = "contém texto" if tipos[d][0] == "texto" else "tem erro"
            saida[k] = {"tipo": tipo, "erro": f"{d} {motivo}"}
            continue
        r = avaliar(f"{k} := {corpo}", opcoes, temp)
        if not r.ok:
            temp.definicoes.pop(k, None)
            saida[k] = {"tipo": tipo, "erro": r.erro}
            continue
        prefixo = f"{k} := "
        saida[k] = {
            "tipo": tipo,
            "exato": r.exato.removeprefix(prefixo),
            "aproximado": r.aproximado.removeprefix(prefixo),
        }

    resposta: dict = {"celulas": saida}
    exportar = pedido.get("exportar")
    if exportar:
        resposta["exportado"] = _exportar(exportar, saida, temp, opcoes, sessao)
    return resposta


def _exportar(pedido: dict, saida: dict, temp: Sessao, opcoes: Opcoes, sessao: Sessao) -> str:
    from calceng.motor import nomes_reservados

    nome = str(pedido.get("nome", "")).strip()
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", nome):
        raise ValueError("nome da variável: letras, números e _, começando por letra")
    if nome in nomes_reservados():
        raise ValueError(f"'{nome}' não pode ser usado como nome de variável")
    m = _RE_INTERVALO.fullmatch(str(pedido.get("intervalo", "")).strip().upper())
    if not m:
        raise ValueError("intervalo inválido: use algo como A1:A10")
    grade = _intervalo(*m.groups())

    def valor(r: str):
        if r in saida and saida[r].get("erro"):
            raise ValueError(f"{r} tem erro: {saida[r]['erro']}")
        if r in saida and saida[r].get("tipo") == "texto":
            raise ValueError(f"{r} contém texto")
        d = temp.definicoes.get(r)
        return d.valor if d is not None else sp.Integer(0)

    if len(grade) == 1 or all(len(linha) == 1 for linha in grade):
        objeto = Lista(*[valor(r) for linha in grade for r in linha])
    else:
        objeto = sp.Matrix([[valor(r) for r in linha] for linha in grade])
    from calceng.formatacao import imprimir

    texto, _ = imprimir(objeto)
    sessao.definir(Definicao(nome, objeto, f"{nome} := {texto}", opcoes.para_dict()))
    return f"{nome} := {texto}"


def importar(expressao: str, opcoes: Opcoes, sessao: Sessao) -> dict:
    """Valor de uma expressão (lista, vetor ou matriz) → grade de textos para colar."""
    from calceng.formatacao import imprimir

    temp = Sessao()
    temp.definicoes = dict(sessao.definicoes)
    temp.programas = sessao.programas
    r = avaliar(expressao, opcoes, temp)
    if not r.ok:
        raise ValueError(r.erro)
    v = temp.ans

    def texto(x) -> str:
        return imprimir(x)[0]

    if isinstance(v, Lista):
        grade = [[texto(x)] for x in v.args]
    elif isinstance(v, sp.MatrixBase):
        grade = [[texto(v[i, j]) for j in range(v.cols)] for i in range(v.rows)]
    else:
        grade = [[texto(v)]]
    if len(grade) > MAX_LINHAS or (grade and len(grade[0]) > len(COLUNAS)):
        raise ValueError("grande demais para a planilha")
    return {"grade": grade}
