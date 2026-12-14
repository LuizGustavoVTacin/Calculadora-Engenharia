"""Motor de avaliação de expressões.

Fluxo: texto → pré-processamento (entrada.py) → parser do SymPy com um namespace
controlado → normalização → resultado exato e aproximado, em texto e LaTeX.

Modos:
- "cas":  simbólico; nomes desconhecidos viram símbolos; resultado exato.
- "home": numérico; todo nome precisa ter valor; resultado aproximado.

Segurança: o `parse_expr` do SymPy executa o código Python gerado a partir do
texto. Por isso a entrada é validada antes (sem aspas, sem `__`, sem acesso a
atributos), o namespace não tem builtins e as funções do SymPy que interpretam
texto ficam fora dele.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from tokenize import TokenError

import sympy as sp
from sympy.parsing.sympy_parser import (
    convert_xor,
    function_exponentiation,
    implicit_application,
    implicit_multiplication,
    parse_expr,
    rationalize,
    standard_transformations,
)

import calceng.funcoes  # noqa: F401  (registra as funções)
from calceng.constantes import CONSTANTES
from calceng.entrada import preprocessar, tem_decimal, validar
from calceng.formatacao import FORMATOS, imprimir
from calceng.funcoes.basicas import normalizar
from calceng.lista import Lista
from calceng.registro import REGISTRO
from calceng.sessao import Definicao, Sessao

# rationalize: 0.1 vira 1/10. As contas ficam exatas e o resultado é aproximado só
# na hora de mostrar (sem lixo de ponto flutuante como 0.30000000000000004).
TRANSFORMACOES = standard_transformations + (
    rationalize,
    implicit_multiplication,
    implicit_application,
    function_exponentiation,
    convert_xor,
)

# Nomes do SymPy que avaliam texto ou mexem fora da calculadora.
_PROIBIDOS = {
    "sympify", "S", "parse_expr", "lambdify", "var", "symbols", "Dummy", "Wild",
    "init_printing", "init_session", "preview", "pprint", "print_latex", "evaluate",
    "srepr", "python", "test", "doctest", "interactive_traversal", "pager_print",
}  # fmt: skip
# Letras que o SymPy exporta mas que engenheiros usam como variáveis (N espiras, Q fator…).
_LIBERADOS = {"N", "O", "Q", "C", "beta", "gamma", "zeta", "lerchphi"}

_ALIASES = {
    "ln": sp.log,
    "abs": sp.Abs,
    "log10": lambda x: sp.log(x, 10),
    "e": sp.E,
    "i": sp.I,
    "j": sp.I,
    "inf": sp.oo,
    "Lista": Lista,
}

# "Ͱ-Ͽ" = U+0370–U+03FF (letras gregas)
_RE_NOME = r"[A-Za-zͰ-Ͽ][\wͰ-Ͽ]*"
_RE_DEF_VAR = re.compile(rf"^\s*({_RE_NOME})\s*:=\s*(.+)$", re.S)
_RE_DEF_FUN = re.compile(
    rf"^\s*({_RE_NOME})\s*\(\s*({_RE_NOME}(?:\s*,\s*{_RE_NOME})*)\s*\)\s*:=\s*(.+)$", re.S
)
_RE_STO = re.compile(rf"^(.+)▶\s*({_RE_NOME})\s*$", re.S)
_RE_PURGE = re.compile(rf"^\s*purge\s*\(\s*({_RE_NOME}(?:\s*,\s*{_RE_NOME})*)\s*\)\s*$")


@dataclass
class Opcoes:
    modo: str = "cas"  # "cas" ou "home"
    angulo: str = "rad"  # "rad" ou "deg"
    formato: str = "padrao"  # "padrao", "fixo", "cientifico", "engenharia"
    digitos: int = 12  # dígitos significativos no formato padrão
    casas: int = 4  # casas decimais nos formatos fixo, científico e engenharia
    complexo: str = "ret"  # "ret" (a + b·i) ou "polar" (r∠θ)

    @classmethod
    def de_dict(cls, d: dict | None) -> Opcoes:
        d = dict(d or {})
        op = cls(
            modo=d.get("modo", "cas"),
            angulo=d.get("angulo", "rad"),
            formato=d.get("formato", "padrao"),
            digitos=max(1, min(int(d.get("digitos", 12)), 100)),
            casas=max(0, min(int(d.get("casas", 4)), 50)),
            complexo=d.get("complexo", "ret"),
        )
        for campo, validos in [
            ("modo", ("cas", "home")),
            ("angulo", ("rad", "deg")),
            ("formato", FORMATOS),
            ("complexo", ("ret", "polar")),
        ]:
            if getattr(op, campo) not in validos:
                raise ValueError(f"opção inválida: {campo}={getattr(op, campo)!r}")
        return op

    def para_dict(self) -> dict:
        return asdict(self)


@dataclass
class Resultado:
    ok: bool
    entrada: str
    exato: str = ""
    aproximado: str = ""
    latex: str = ""
    latex_aproximado: str = ""
    erro: str = ""
    avisos: list[str] = field(default_factory=list)
    definiu: str = ""  # nome da variável/função definida, se houve definição

    def para_dict(self) -> dict:
        return asdict(self)


# ---------------------------------------------------------------- namespace

_BASE: dict | None = None


def _namespace_base() -> dict:
    global _BASE
    if _BASE is None:
        ns: dict = {}
        exec("from sympy import *", ns)  # namespace padrão do SymPy, como no parse_expr
        for nome in _PROIBIDOS | _LIBERADOS:
            ns.pop(nome, None)
        ns.pop("__builtins__", None)
        _BASE = ns
    return _BASE


# O que o código gerado pelo parser e pelo pré-processamento usa: não pode ser redefinido.
_ESSENCIAIS = {
    "Integer", "Float", "Rational", "Symbol", "Function", "Eq", "Matrix", "Lista",
    "I", "E", "pi", "oo", "zoo", "nan", "Ans", "polar", "polar_", "grau_", "log", "purge",
    "deriv_",
}  # fmt: skip

# y' vira deriv_(y, 1): uma função indefinida que só desolve sabe interpretar.
DERIV = sp.Function("deriv_")


def nomes_reservados() -> set[str]:
    """Nomes que o usuário não pode redefinir: comandos documentados e essenciais.

    Os demais nomes do SymPy (ex.: Gt, Lt, Sum) podem virar variáveis do usuário,
    porque engenheiros usam muitos deles (Gt = ganho da antena transmissora).
    """
    from calceng.catalogo import nomes_embutidos

    return _ESSENCIAIS | set(_ALIASES) | set(REGISTRO) | set(CONSTANTES) | nomes_embutidos()


def nomes_conhecidos() -> set[str]:
    """Todos os nomes com significado (para o modo Textbook separar nomes de produtos)."""
    return set(_namespace_base()) | nomes_reservados()


def _log(x, base=None):
    """log(x) é base 10 (convenção de engenharia); log(x, b) usa a base b."""
    return sp.log(x, 10 if base is None else base)


def _em_graus(info):
    """Versão da função registrada que recebe e devolve ângulos em graus."""

    para_graus = 180 / sp.pi

    def converter(r):
        quais = info.retorna_angulo
        if quais is True:
            return r * para_graus
        if not quais:
            return r
        if isinstance(r, Lista):
            return Lista(*[v * para_graus if k in quais else v for k, v in enumerate(r.args)])
        if isinstance(r, sp.MatrixBase):
            r = sp.Matrix(r)
            vetor = 1 in r.shape
            for i in range(r.rows):
                for j in range(r.cols):
                    if (i * r.cols + j if vetor else j) in quais:
                        r[i, j] = r[i, j] * para_graus
            return r
        return r

    def chamada(*args):
        args = [a * sp.pi / 180 if k in info.angulos else a for k, a in enumerate(args)]
        return converter(info.funcao(*args))

    return chamada


def _namespace(opcoes: Opcoes, sessao: Sessao, ocultar: tuple[str, ...] = ()) -> dict:
    ns = dict(_namespace_base())
    ns["__builtins__"] = {}
    ns.update(_ALIASES)
    ns["log"] = _log

    graus = opcoes.angulo == "deg"
    para_rad = (sp.pi / 180) if graus else sp.Integer(1)
    if graus:
        for nome in ("sin", "cos", "tan", "cot", "sec", "csc"):
            fn = getattr(sp, nome)
            ns[nome] = lambda x, fn=fn: fn(x * sp.pi / 180)
        for nome in ("asin", "acos", "atan", "acot", "asec", "acsc", "atan2"):
            fn = getattr(sp, nome)
            ns[nome] = lambda *a, fn=fn: fn(*a) * 180 / sp.pi
        ns["arg"] = lambda z: sp.arg(z) * 180 / sp.pi
    ns["grau_"] = sp.Integer(1) if graus else sp.pi / 180

    def polar(r, theta):
        return r * sp.exp(sp.I * theta * para_rad)

    ns["polar"] = ns["polar_"] = polar
    ns["deriv_"] = DERIV

    for nome, info in REGISTRO.items():
        ns[nome] = (
            _em_graus(info) if graus and (info.angulos or info.retorna_angulo) else info.funcao
        )
    for nome, (valor, *_) in CONSTANTES.items():
        ns[nome] = valor
    ns.update(sessao.funcoes_programas())
    ns.update(sessao.valores())
    if sessao.ans is not None:
        ns["Ans"] = sessao.ans
    for nome in ocultar:
        ns.pop(nome, None)
    return ns


# ---------------------------------------------------------------- avaliação


def _interpretar(texto: str, ns: dict, parametros: tuple[str, ...] = ()):
    local = {p: sp.Symbol(p) for p in parametros}
    valor = parse_expr(preprocessar(texto), local_dict=local, global_dict=ns,
                       transformations=TRANSFORMACOES)  # fmt: skip
    return normalizar(valor)


# Acima disso o simplify do SymPy pode levar minutos (logs e raízes aninhados, com
# coeficientes decimais); o valor aproximado continua exato, só a forma não é simplificada.
_MAX_OPS_SIMPLIFICAR = 60


def _simplificar(valor):
    """Só números: mostrar na forma mais simples (ex.: (1+2i)(3-i) → 5 + 5i)."""
    if isinstance(valor, Lista):
        return Lista(*[_simplificar(v) for v in valor.args])
    if isinstance(valor, sp.MatrixBase):
        return valor.applyfunc(_simplificar) if not valor.free_symbols else valor
    if isinstance(valor, sp.Expr) and not valor.free_symbols:
        if sp.count_ops(valor) > _MAX_OPS_SIMPLIFICAR:
            return valor
        valor = sp.simplify(valor)
        if valor.is_real is not True and valor.is_finite:
            # complexo: forma retangular a + b·i, com cada parte simplificada
            re_, im_ = valor.as_real_imag()
            valor = sp.simplify(re_) + sp.I * sp.simplify(im_)
    return valor


def _aproximar(valor, precisao: int):
    if isinstance(valor, Lista):
        return Lista(*[_aproximar(v, precisao) for v in valor.args])
    if isinstance(valor, sp.MatrixBase):
        return valor.evalf(precisao)
    if isinstance(valor, sp.Lambda):
        return sp.Lambda(valor.variables, _aproximar(valor.expr, precisao))
    if isinstance(valor, sp.Expr | sp.core.relational.Relational):
        return valor.evalf(precisao)
    return valor


def _tem_float(valor) -> bool:
    return isinstance(valor, sp.Basic) and valor.has(sp.Float)


def _simbolos_livres(valor) -> set:
    if isinstance(valor, sp.Lambda):
        return valor.expr.free_symbols - set(valor.variables)
    return getattr(valor, "free_symbols", set())


def avaliar(entrada: str, opcoes: Opcoes | None = None, sessao: Sessao | None = None) -> Resultado:
    """Avalia uma entrada (expressão, definição ou comando) e devolve o resultado."""
    opcoes = opcoes or Opcoes()
    sessao = sessao if sessao is not None else Sessao()
    try:
        texto = validar(entrada)

        m = _RE_PURGE.match(texto)
        if m:
            nomes = [n.strip() for n in m.group(1).split(",")]
            apagados = [n for n in nomes if sessao.apagar(n)]
            msg = f"apagado: {', '.join(apagados)}" if apagados else "nada a apagar"
            latex = rf"\text{{{msg}}}"
            return Resultado(ok=True, entrada=entrada, exato=msg, aproximado=msg,
                             latex=latex, latex_aproximado=latex)  # fmt: skip

        nome, parametros, corpo = _reconhecer_definicao(texto)
        if nome:
            if nome in nomes_reservados():
                raise ValueError(f"'{nome}' é um nome reservado da calculadora")
            valor = _interpretar(corpo, _namespace(opcoes, sessao, parametros), parametros)
            if parametros:
                valor = sp.Lambda(tuple(sp.Symbol(p) for p in parametros), valor)
        else:
            valor = _interpretar(texto, _namespace(opcoes, sessao))

        if isinstance(valor, sp.Basic) and valor.has(DERIV):
            raise ValueError("a notação y' (derivada) só vale dentro de desolve")
        decimal = tem_decimal(corpo or texto)
        if not isinstance(valor, sp.Lambda) and not decimal:
            valor = _simplificar(valor)  # com decimais, o que se mostra é o aproximado
        precisao = max(opcoes.digitos, opcoes.casas) + 5
        aprox = _aproximar(valor, precisao)

        if opcoes.modo == "home" and not isinstance(valor, sp.Lambda):
            livres = _simbolos_livres(aprox)
            if livres:
                nomes = ", ".join(sorted(str(s) for s in livres))
                raise ValueError(
                    f"variável sem valor: {nomes} (use o modo CAS para cálculo simbólico)"
                )
            valor = aprox
        elif decimal or _tem_float(valor):
            # entrada com decimais (ou função numérica): o resultado mostrado é o aproximado
            valor = aprox

        if nome:
            sessao.definir(Definicao(nome, valor, texto, opcoes.para_dict(), parametros))

        fmt = dict(formato=opcoes.formato, digitos=opcoes.digitos, casas=opcoes.casas,
                   polar=opcoes.complexo == "polar", angulo=opcoes.angulo)  # fmt: skip
        mostrar = valor.expr if isinstance(valor, sp.Lambda) else valor
        mostrar_aprox = aprox.expr if isinstance(aprox, sp.Lambda) else aprox
        exato, latex = imprimir(mostrar, **fmt)
        aproximado, latex_aprox = imprimir(mostrar_aprox, **fmt)
        if nome:
            cabeca = f"{nome}({', '.join(parametros)})" if parametros else nome
            cabeca_latex = sp.latex(sp.Symbol(nome)) + (
                r"\left(" + ", ".join(sp.latex(sp.Symbol(p)) for p in parametros) + r"\right)"
                if parametros
                else ""
            )
            latex = rf"{cabeca_latex} := {latex}"
            latex_aprox = rf"{cabeca_latex} := {latex_aprox}"
            exato, aproximado = f"{cabeca} := {exato}", f"{cabeca} := {aproximado}"
        else:
            sessao.ans = valor

        return Resultado(ok=True, entrada=entrada, exato=exato, aproximado=aproximado,
                         latex=latex, latex_aproximado=latex_aprox, definiu=nome)  # fmt: skip
    except Exception as exc:  # o usuário vê a mensagem; o app nunca quebra
        return Resultado(ok=False, entrada=entrada, erro=_mensagem_erro(exc))


def _reconhecer_definicao(texto: str) -> tuple[str, tuple[str, ...], str]:
    """(nome, parâmetros, corpo) se o texto for uma definição; senão ("", (), "")."""
    m = _RE_DEF_FUN.match(texto)
    if m:
        params = tuple(p.strip() for p in m.group(2).split(","))
        if len(set(params)) != len(params):
            raise ValueError("parâmetros repetidos")
        return m.group(1), params, m.group(3)
    m = _RE_DEF_VAR.match(texto)
    if m:
        return m.group(1), (), m.group(2)
    m = _RE_STO.match(texto)
    if m:
        return m.group(2), (), m.group(1)
    return "", (), ""


def restaurar(sessao: Sessao, itens: list[dict]) -> list[str]:
    """Reaplica definições salvas. Devolve as mensagens de erro (se alguma falhar)."""
    erros = []
    for item in itens:
        r = avaliar(str(item.get("fonte", "")), Opcoes.de_dict(item.get("opcoes")), sessao)
        if not r.ok:
            erros.append(f"{item.get('fonte')}: {r.erro}")
    return erros


def _mensagem_erro(exc: Exception) -> str:
    if isinstance(exc, ZeroDivisionError):
        return "divisão por zero"
    if isinstance(exc, SyntaxError | TokenError):
        return "erro de sintaxe"
    if isinstance(exc, NameError):
        return f"nome desconhecido: {exc}"
    if isinstance(exc, TypeError) and "can't multiply sequence" in str(exc):
        # foo(1, 2) com foo desconhecido vira foo·(1, 2): símbolo vezes tupla
        return "função desconhecida: confira o nome no catálogo"
    if isinstance(exc, TypeError) and "cannot determine truth value" in str(exc):
        return "esta função precisa de valores numéricos (há variável sem valor)"
    if isinstance(exc, TypeError) and "Invalid NaN comparison" in str(exc):
        return "resultado indefinido (0/0 ou divisão por zero no meio da conta)"
    if isinstance(exc, TypeError) and "argument" in str(exc):
        return f"número de argumentos errado: {exc}"
    if "Both dimensions must be positive" in str(exc):
        return "as dimensões da matriz devem ser inteiros positivos"
    return str(exc) or type(exc).__name__
