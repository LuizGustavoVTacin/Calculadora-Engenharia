"""Motor de avaliação de expressões.

Converte o texto digitado em uma expressão SymPy e devolve o resultado exato,
o aproximado e o LaTeX para exibição.

Segurança: o `parse_expr` do SymPy executa o código Python gerado a partir do
texto. Por isso a entrada é validada antes (sem aspas, sem `__`, sem acesso a
atributos), o namespace não tem builtins e as funções do SymPy que interpretam
texto ficam fora dele.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from tokenize import TokenError

import mpmath
import sympy as sp
from sympy.parsing.sympy_parser import (
    convert_xor,
    function_exponentiation,
    implicit_application,
    implicit_multiplication,
    parse_expr,
    standard_transformations,
)
from sympy.printing.str import StrPrinter

import calceng.funcoes  # noqa: F401  (registra as funções)
from calceng.registro import REGISTRO

TRANSFORMACOES = standard_transformations + (
    implicit_multiplication,
    implicit_application,
    function_exponentiation,
    convert_xor,
)

# Nomes do SymPy que avaliam texto ou mexem fora da calculadora.
_PROIBIDOS = {
    "sympify",
    "S",
    "parse_expr",
    "lambdify",
    "var",
    "symbols",
    "Symbol",
    "Dummy",
    "init_printing",
    "init_session",
    "preview",
    "pprint",
    "print_latex",
    "evaluate",
    "exec",
    "eval",
    "open",
    "Function",
    "Wild",
    "srepr",
    "python",
    "test",
    "doctest",
}
# Nomes que o código gerado pelo parse_expr precisa encontrar.
_NECESSARIOS = {"Symbol", "Integer", "Float", "Rational", "Function"}

_RE_INVALIDO = re.compile(r"__|['\"`\\;]|\.\s*[A-Za-z_]|\blambda\b|\bimport\b")


@dataclass
class Opcoes:
    angulo: str = "rad"  # "rad" ou "deg"
    digitos: int = 12  # dígitos significativos do resultado aproximado

    @classmethod
    def de_dict(cls, d: dict | None) -> Opcoes:
        d = d or {}
        angulo = d.get("angulo", "rad")
        if angulo not in ("rad", "deg"):
            raise ValueError(f"modo de ângulo inválido: {angulo}")
        digitos = int(d.get("digitos", 12))
        return cls(angulo=angulo, digitos=max(1, min(digitos, 100)))


@dataclass
class Resultado:
    ok: bool
    entrada: str
    exato: str = ""
    aproximado: str = ""
    latex: str = ""
    erro: str = ""
    avisos: list[str] = field(default_factory=list)

    def para_dict(self) -> dict:
        return asdict(self)


class _Impressora(StrPrinter):
    """Imprime `i` para a unidade imaginária e floats sem zeros sobrando."""

    def __init__(self, digitos: int):
        super().__init__({"full_prec": False})
        self._digitos = digitos

    def _print_ImaginaryUnit(self, expr):
        return "i"

    def _print_Float(self, expr):
        with mpmath.workdps(self._digitos + 5):
            texto = mpmath.nstr(mpmath.mpf(expr), self._digitos, strip_zeros=True)
        return texto[:-2] if texto.endswith(".0") else texto

    def _print_Exp1(self, expr):
        return "e"


def _log(x, base=None):
    """log(x) é base 10 (convenção de engenharia); log(x, b) usa a base b."""
    return sp.log(x, 10 if base is None else base)


def _trig_graus(fn):
    return lambda x: fn(x * sp.pi / 180)


def _trig_inversa_graus(fn):
    return lambda *a: fn(*a) * 180 / sp.pi


def _namespace(opcoes: Opcoes) -> dict:
    ns: dict = {}
    exec("from sympy import *", ns)  # namespace padrão do SymPy, como no parse_expr
    for nome in _PROIBIDOS - _NECESSARIOS:
        ns.pop(nome, None)
    ns["__builtins__"] = {}

    ns.update(
        {
            "ln": sp.log,
            "log": _log,
            "log10": lambda x: sp.log(x, 10),
            "e": sp.E,
            "i": sp.I,
            "j": sp.I,
            "inf": sp.oo,
            "π": sp.pi,
        }
    )
    if opcoes.angulo == "deg":
        for nome in ("sin", "cos", "tan", "cot", "sec", "csc"):
            ns[nome] = _trig_graus(getattr(sp, nome))
        for nome in ("asin", "acos", "atan", "acot", "asec", "acsc", "atan2"):
            ns[nome] = _trig_inversa_graus(getattr(sp, nome))

    for nome, info in REGISTRO.items():
        ns[nome] = info.funcao
    return ns


def _validar(entrada: str) -> str:
    texto = entrada.strip()
    if not texto:
        raise ValueError("expressão vazia")
    if len(texto) > 2000:
        raise ValueError("expressão longa demais (máximo 2000 caracteres)")
    m = _RE_INVALIDO.search(texto)
    if m:
        raise ValueError(f"trecho não permitido: {m.group(0)!r}")
    return texto.replace("×", "*").replace("÷", "/").replace("−", "-").replace("√", "sqrt")


def avaliar(entrada: str, opcoes: Opcoes | None = None) -> Resultado:
    """Avalia uma expressão e devolve o resultado exato, aproximado e em LaTeX."""
    opcoes = opcoes or Opcoes()
    try:
        texto = _validar(entrada)
        expr = parse_expr(texto, global_dict=_namespace(opcoes), transformations=TRANSFORMACOES)
        if not isinstance(expr, sp.Basic):
            expr = sp.sympify(expr)  # números Python vindos de funções
        if not expr.free_symbols:  # só números: mostrar na forma mais simples
            expr = sp.simplify(expr)
        aprox = sp.N(expr, opcoes.digitos)
        if expr.has(sp.Float):  # entrada com decimais: o "exato" já é aproximado
            expr = aprox
        impressora = _Impressora(opcoes.digitos)
        return Resultado(
            ok=True,
            entrada=entrada,
            exato=impressora.doprint(expr),
            aproximado=impressora.doprint(aprox),
            latex=sp.latex(expr, imaginary_unit="i", full_prec=False),
        )
    except Exception as exc:  # o usuário vê a mensagem; o app nunca quebra
        return Resultado(ok=False, entrada=entrada, erro=_mensagem_erro(exc))


def _mensagem_erro(exc: Exception) -> str:
    if isinstance(exc, ZeroDivisionError):
        return "divisão por zero"
    if isinstance(exc, SyntaxError | TokenError):
        return "erro de sintaxe"
    if isinstance(exc, NameError):
        return f"nome desconhecido: {exc}"
    return str(exc) or type(exc).__name__
