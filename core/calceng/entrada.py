"""Validação e pré-processamento do texto digitado, antes do parser do SymPy.

Converte a sintaxe da calculadora para Python/SymPy:
- {1, 2, 3}        → Lista(1, 2, 3)
- [[1, 2], [3, 4]] → Matrix([[1, 2], [3, 4]])
- 5∠30             → polar_(5, 30)
- 30°              → 30*grau_
- ×, ÷, −, √, π, ≤, ≥, ≠ → equivalentes em texto
- y', y''          → deriv_(y, 1), deriv_(y, 2)   (derivadas, para desolve)
"""

from __future__ import annotations

import re

# Apóstrofo só como derivada logo depois de um nome (y', y''); fora disso abriria strings.
_RE_INVALIDO = re.compile(r"__|[\"`\\;]|(?<![A-Za-z_Ͱ-Ͽ\d'])'|\.\s*[A-Za-z_]|\blambda\b|\bimport\b")
_RE_DERIVADA = re.compile(r"([A-Za-z_Ͱ-Ͽ][\wͰ-Ͽ]*)('+)")

_SUBSTITUICOES = {
    "×": "*",
    "·": "*",
    "÷": "/",
    "−": "-",
    "√": "sqrt",
    "≤": "<=",
    "≥": ">=",
    "≠": "!=",
    "²": "^2",
    "³": "^3",
    "∞": "oo",
}

MAX_CARACTERES = 2000


def validar(texto: str) -> str:
    texto = texto.strip()
    if not texto:
        raise ValueError("expressão vazia")
    if len(texto) > MAX_CARACTERES:
        raise ValueError(f"expressão longa demais (máximo {MAX_CARACTERES} caracteres)")
    m = _RE_INVALIDO.search(texto)
    if m:
        raise ValueError(f"trecho não permitido: {m.group(0)!r}")
    return texto


def _fecha(texto: str, inicio: int, abre: str, fecha: str) -> int:
    """Índice do delimitador que fecha o aberto em `inicio`."""
    nivel = 0
    for k in range(inicio, len(texto)):
        if texto[k] == abre:
            nivel += 1
        elif texto[k] == fecha:
            nivel -= 1
            if nivel == 0:
                return k
    raise ValueError(f"'{abre}' sem '{fecha}' correspondente")


def _abre(texto: str, fim: int, abre: str, fecha: str) -> int:
    """Índice do delimitador que abre o fechado em `fim`."""
    nivel = 0
    for k in range(fim, -1, -1):
        if texto[k] == fecha:
            nivel += 1
        elif texto[k] == abre:
            nivel -= 1
            if nivel == 0:
                return k
    raise ValueError(f"'{fecha}' sem '{abre}' correspondente")


def _matrizes(texto: str) -> str:
    """Troca cada [...] mais externo por Matrix([...])."""
    saida, k = [], 0
    while k < len(texto):
        if texto[k] == "[":
            fim = _fecha(texto, k, "[", "]")
            saida.append(f"Matrix({texto[k : fim + 1]})")
            k = fim + 1
        elif texto[k] == "]":
            raise ValueError("']' sem '[' correspondente")
        else:
            saida.append(texto[k])
            k += 1
    return "".join(saida)


# Nome (letras latinas ou gregas) ou número, como operando de ∠.
_NOME = r"[A-Za-z_Ͱ-Ͽ][\wͰ-Ͽ]*"
_NUMERO = r"\d*\.?\d+(?:[eE][-+]?\d+)?"
_RE_OPERANDO_ESQ = re.compile(rf"({_NOME}|{_NUMERO})\s*$")
_RE_OPERANDO_DIR = re.compile(rf"^\s*([-+]?\s*(?:{_NOME}|{_NUMERO})°?)")


def _angulo_polar(texto: str) -> str:
    """Converte r∠θ em polar_(r, θ). Operandos: número, nome ou (expressão)."""
    while "∠" in texto:
        k = texto.index("∠")
        esq, dir_ = texto[:k], texto[k + 1 :]
        if esq.rstrip().endswith(")"):
            fim = len(esq.rstrip()) - 1
            ini = _abre(esq, fim, "(", ")")
            # (expr) pode ser argumento de função: f(x)∠θ usa o valor de f(x)
            m = re.search(r"[A-Za-z_][\w]*$", esq[:ini])
            ini = m.start() if m else ini
        else:
            m = _RE_OPERANDO_ESQ.search(esq)
            if not m:
                raise ValueError("falta o módulo antes de ∠")
            ini, fim = m.start(), m.end() - 1
        r = esq[ini : fim + 1]
        d = dir_.lstrip()
        if d.startswith("("):
            fim_d = _fecha(d, 0, "(", ")")
            fim_d += 1 if d[fim_d + 1 : fim_d + 2] == "°" else 0
            theta, resto = d[: fim_d + 1], d[fim_d + 1 :]
        else:
            m = _RE_OPERANDO_DIR.match(d)
            if not m:
                raise ValueError("falta o ângulo depois de ∠")
            theta, resto = m.group(1), d[m.end() :]
        texto = f"{esq[:ini]}polar_({r}, {theta}){resto}"
    return texto


_ABRE = {"(": ")", "[": "]"}
_RE_IGUAL_SOLTO = re.compile(r"(?<![<>!=:])=(?!=)")
_RE_DECIMAL = re.compile(r"(?<![\w.])(?:\d+\.\d*|\.\d+|\d+(?=[eE][-+]?\d))")


def tem_decimal(texto: str) -> bool:
    """Se o usuário digitou algum número decimal (ex.: 2.5, 1e-3)."""
    return bool(_RE_DECIMAL.search(texto))


def _igualdades(texto: str) -> str:
    """Converte `a = b` em `Eq(a, b)` em cada argumento, respeitando parênteses e vírgulas."""
    pedacos: list[tuple[bool, str]] = []  # (é_grupo, texto)
    k, plano = 0, []
    while k < len(texto):
        c = texto[k]
        if c in _ABRE:
            fim = _fecha(texto, k, c, _ABRE[c])
            if plano:
                pedacos.append((False, "".join(plano)))
                plano = []
            pedacos.append((True, c + _igualdades(texto[k + 1 : fim]) + _ABRE[c]))
            k = fim + 1
        else:
            plano.append(c)
            k += 1
    if plano:
        pedacos.append((False, "".join(plano)))

    # separa os argumentos pelas vírgulas deste nível
    argumentos: list[list[tuple[bool, str]]] = [[]]
    for grupo, t in pedacos:
        if grupo:
            argumentos[-1].append((True, t))
            continue
        partes = t.split(",")
        for n, parte in enumerate(partes):
            if n:
                argumentos.append([])
            argumentos[-1].append((False, parte))

    saida = []
    for arg in argumentos:
        texto_arg = "".join(t for _, t in arg)
        posicoes, deslocamento = [], 0
        for grupo, t in arg:
            if not grupo:
                posicoes += [deslocamento + m.start() for m in _RE_IGUAL_SOLTO.finditer(t)]
            deslocamento += len(t)
        if len(posicoes) > 1:
            raise ValueError("mais de um '=' na mesma equação")
        if posicoes:
            p = posicoes[0]
            esq, dir_ = texto_arg[:p], texto_arg[p + 1 :]
            if not esq.strip() or not dir_.strip():
                raise ValueError("equação incompleta")
            espaco = esq[: len(esq) - len(esq.lstrip())]
            texto_arg = f"{espaco}Eq({esq.strip()}, {dir_.strip()})"
        saida.append(texto_arg)
    return ",".join(saida)


def preprocessar(texto: str) -> str:
    """Valida e converte a sintaxe da calculadora para a do parser."""
    texto = validar(texto)
    for de, para in _SUBSTITUICOES.items():
        texto = texto.replace(de, para)
    texto = texto.replace("π", "pi")
    texto = re.sub(r"\s+°", "°", texto)  # "90 °" → "90°"
    texto = _angulo_polar(texto)  # antes do °, para 5∠30° virar polar_(5, 30°)
    texto = texto.replace("°", "*grau_")
    texto = _matrizes(texto)
    texto = texto.replace("{", "Lista(").replace("}", ")")
    texto = _igualdades(texto)
    texto = _RE_DERIVADA.sub(lambda m: f"deriv_({m.group(1)}, {len(m.group(2))})", texto)
    if "'" in texto:
        raise ValueError("apóstrofo só pode indicar derivada logo depois de um nome: y', y''")
    return texto
