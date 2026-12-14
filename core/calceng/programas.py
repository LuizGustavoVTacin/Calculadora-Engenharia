"""Programas do usuário em Python (o "PPL" desta calculadora).

Um programa é um texto Python executado no Pyodide, dentro do navegador do próprio
usuário (o mesmo lugar onde roda o resto do núcleo). As funções públicas que ele define
(nome sem `_` no começo) viram funções da calculadora: `deff(x) = …` num programa e
`deff(3)` na linha de comando.

No namespace do programa já estão o SymPy (`from sympy import *` e `sp`), `math`,
`numpy as np`, todas as funções do catálogo, as constantes e:

- `calc("expressão")`: avalia na sessão, como na linha de comando, e devolve o valor;
- `valor("R")`: o valor de uma variável da calculadora.

`print` vai para a saída do editor. `input` não existe (não há console); passe os dados
como argumentos. Um laço infinito é interrompido pelo tempo limite do worker, que é
recriado e restaura a sessão (programas incluídos).
"""

from __future__ import annotations

import builtins
import contextlib
import io
import math
import re
import traceback
from dataclasses import dataclass, field

import sympy as sp

from calceng.lista import Lista

_RE_NOME_PROGRAMA = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,39}$")
LIMITE_SAIDA = 50_000  # caracteres de print guardados por execução
LIMITE_CODIGO = 200_000


@dataclass
class Programa:
    nome: str
    codigo: str
    funcoes: dict = field(default_factory=dict)  # nome → função embrulhada


def _sem_input(*_a, **_k):
    raise RuntimeError("input() não está disponível: passe os dados como argumentos da função")


def _converter_saida(r):
    """Resultado de uma função de programa → objeto da calculadora."""
    from calceng.funcoes.basicas import normalizar

    if r is None:
        raise ValueError("a função não devolveu nada (faltou return?)")
    if isinstance(r, str):
        raise ValueError("a função devolveu texto; para mostrar texto use print")
    try:
        import numpy as np

        if isinstance(r, np.ndarray):
            if r.ndim == 1:
                return Lista(*[sp.sympify(v.item() if hasattr(v, "item") else v) for v in r])
            if r.ndim == 2:
                return sp.Matrix(r.tolist())
            raise ValueError("arrays com mais de 2 dimensões não são suportados")
        if isinstance(r, np.generic):
            r = r.item()
    except ImportError:  # pragma: no cover - numpy sempre presente
        pass
    if isinstance(r, bool):  # como as comparações da calculadora (3 > 2 → true)
        return sp.true if r else sp.false
    if isinstance(r, float | int | complex):
        return sp.sympify(r)
    if isinstance(r, list | tuple):
        return Lista(*[_converter_saida(v) for v in r])
    if not isinstance(r, sp.Basic | sp.MatrixBase):
        raise ValueError(
            f"a função devolveu um {type(r).__name__}, que a calculadora não usa: "
            "devolva número, expressão, lista (list) ou matriz"
        )
    return normalizar(r)


def _embrulhar(nome: str, fn):
    def chamada(*args):
        try:
            return _converter_saida(fn(*args))
        except ZeroDivisionError as exc:
            raise ValueError(f"{nome}: divisão por zero") from exc
        except Exception as exc:  # erro dentro do programa: diz de qual função veio
            raise ValueError(f"{nome}: {exc}") from exc

    chamada.__name__ = nome
    chamada.__doc__ = fn.__doc__
    chamada.programa_original = fn
    return chamada


def _namespace_programa(sessao, opcoes) -> dict:
    from calceng.constantes import CONSTANTES
    from calceng.motor import Opcoes, _namespace, avaliar
    from calceng.registro import REGISTRO

    ns: dict = {}
    exec("from sympy import *", ns)
    embutidos = dict(vars(builtins))
    embutidos["input"] = _sem_input
    ns["__builtins__"] = embutidos
    ns["sp"] = sp
    ns["math"] = math
    try:
        import numpy as np

        ns["np"] = np
    except ImportError:  # pragma: no cover
        pass
    for nome, info in REGISTRO.items():
        ns[nome] = info.funcao
    for nome, (valor, *_) in CONSTANTES.items():
        ns[nome] = valor
    ns["Lista"] = Lista
    ns.update(sessao.funcoes_programas())
    # builtins do Python que o `from sympy import *` escondeu e que todo mundo espera
    for nome in ("sum", "min", "max", "abs", "round", "pow", "range", "len"):
        ns[nome] = getattr(builtins, nome)

    op = opcoes or Opcoes()

    def calc(texto: str):
        """Avalia uma expressão da calculadora na sessão atual e devolve o valor."""
        if not isinstance(texto, str):
            raise TypeError("calc espera o texto da expressão, como calc('2*pi*R')")
        r = avaliar(texto, op, sessao)
        if not r.ok:
            raise ValueError(f"calc({texto!r}): {r.erro}")
        return sessao.ans if not r.definiu else sessao.definicoes[r.definiu].valor

    def valor(nome: str):
        """Valor de uma variável da calculadora."""
        ns_calc = _namespace(op, sessao)
        if nome not in sessao.definicoes and nome not in ns_calc:
            raise NameError(f"a calculadora não tem a variável {nome!r}")
        return sessao.definicoes[nome].valor if nome in sessao.definicoes else ns_calc[nome]

    ns["calc"] = calc
    ns["valor"] = valor
    return ns


def _mensagem(exc: BaseException, arquivo: str) -> str:
    if isinstance(exc, SyntaxError) and exc.filename == arquivo:
        linha = f"linha {exc.lineno}: " if exc.lineno else ""
        return f"{linha}erro de sintaxe: {exc.msg}"
    quadros = [q for q in traceback.extract_tb(exc.__traceback__) if q.filename == arquivo]
    onde = f"linha {quadros[-1].lineno}: " if quadros else ""
    return f"{onde}{type(exc).__name__}: {exc}"


def executar(nome: str, codigo: str, sessao, opcoes=None) -> dict:
    """Executa (ou reexecuta) um programa e registra suas funções na sessão.

    Devolve {ok, saida, funcoes: [{nome, assinatura, doc}], erro}. Se der erro, o
    programa fica salvo com o texto novo, mas as funções antigas são mantidas.
    """
    from calceng.motor import nomes_reservados

    if not _RE_NOME_PROGRAMA.match(nome or ""):
        raise ValueError("nome do programa: letras, números e _, começando por letra")
    if len(codigo) > LIMITE_CODIGO:
        raise ValueError("programa grande demais")
    arquivo = f"<programa {nome}>"
    saida = io.StringIO()
    anterior = sessao.programas.get(nome)
    sessao.programas[nome] = Programa(nome, codigo, anterior.funcoes if anterior else {})
    ns = _namespace_programa(sessao, opcoes)
    try:
        objeto = compile(codigo, arquivo, "exec")
        with contextlib.redirect_stdout(saida):
            exec(objeto, ns)
    except Exception as exc:
        return {
            "ok": False,
            "saida": saida.getvalue()[:LIMITE_SAIDA],
            "erro": _mensagem(exc, arquivo),
            "funcoes": _descrever(sessao.programas[nome]),
        }

    reservados = nomes_reservados()
    outros = {n for p in sessao.programas.values() if p.nome != nome for n in p.funcoes}
    funcoes, avisos = {}, []
    for chave, obj in ns.items():
        if chave.startswith("_") or not callable(obj):
            continue
        codigo_fn = getattr(obj, "__code__", None)
        if codigo_fn is None or codigo_fn.co_filename != arquivo:
            continue  # importada, não definida aqui
        if chave in reservados:
            avisos.append(f"'{chave}' é um nome da calculadora; renomeie a função para usá-la")
            continue
        if chave in outros:
            avisos.append(f"'{chave}' já é definida em outro programa; esta versão foi ignorada")
            continue
        funcoes[chave] = _embrulhar(chave, obj)
    sessao.programas[nome].funcoes = funcoes
    texto = saida.getvalue()
    if len(texto) > LIMITE_SAIDA:
        texto = texto[:LIMITE_SAIDA] + "\n… (saída cortada)"
    return {
        "ok": True,
        "saida": texto,
        "avisos": avisos,
        "funcoes": _descrever(sessao.programas[nome]),
    }


def _descrever(p: Programa) -> list[dict]:
    import inspect

    itens = []
    for nome, fn in p.funcoes.items():
        original = getattr(fn, "programa_original", fn)
        try:
            assinatura = f"{nome}{inspect.signature(original)}"
        except (TypeError, ValueError):
            assinatura = f"{nome}(…)"
        itens.append(
            {"nome": nome, "assinatura": assinatura, "doc": (original.__doc__ or "").strip()}
        )
    return itens


def apagar(nome: str, sessao) -> bool:
    return sessao.programas.pop(nome, None) is not None


def listar(sessao) -> list[dict]:
    return [{"nome": p.nome, "codigo": p.codigo, "funcoes": _descrever(p)}
            for p in sessao.programas.values()]  # fmt: skip


EXEMPLOS = {
    "friis": '''"""Enlace de rádio: potência recebida pela equação de Friis."""


def prx(pt_dbm, gt_dbi, gr_dbi, f_hz, d_m):
    """Potência recebida (dBm) no espaço livre."""
    lam = float(c0) / f_hz  # c0 vem das constantes da calculadora
    fspl = 20 * math.log10(4 * math.pi * d_m / lam)
    return pt_dbm + gt_dbi + gr_dbi - fspl


print("Prx a 2,4 GHz e 1 km:", round(prx(20, 2, 2, 2.4e9, 1000), 2), "dBm")
''',
    "bisseccao": '''"""Raiz de uma função da calculadora pelo método da bissecção."""


def bissec(expr, a, b, tol=1e-10):
    """Raiz de expr(x) em [a, b]; expr é uma expressão em x, como x^3 - 2."""
    x = Symbol("x")
    f = lambdify(x, expr)
    a, b = float(a), float(b)
    fa = f(a)
    if fa * f(b) > 0:
        raise ValueError("f(a) e f(b) precisam ter sinais opostos")
    while b - a > tol:
        m = (a + b) / 2
        if fa * f(m) <= 0:
            b = m
        else:
            a, fa = m, f(m)
    return (a + b) / 2


print(bissec(Symbol("x")**3 - 2, 0, 2))
''',
    "fibonacci": '''"""Sequência de Fibonacci: devolve uma lista da calculadora."""


def fib(n):
    """Os n primeiros números de Fibonacci."""
    a, b, termos = 0, 1, []
    for _ in range(int(n)):
        termos.append(a)
        a, b = b, a + b
    return termos


for k, v in enumerate(fib(10)):
    print(k, v)
''',
}
