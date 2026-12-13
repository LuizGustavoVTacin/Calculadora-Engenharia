"""Gráficos: amostra funções, curvas paramétricas e polares, sequências e regiões
(inequações e equações implícitas) para a interface desenhar, e monta a visão Tabela.

Cada traço é uma expressão na sintaxe da calculadora:
- funcao:      y = f(x)                      (variável x)
- parametrica: x(t) e y(t)                   (variável t)
- polar:       r(θ)                          (variável θ ou theta; opção em dB)
- sequencia:   u(n), explícita ou recursiva  (u(n−1), u(n−2)… com termos iniciais)
- implicita:   relação em x e y: x^2 + y^2 < 4 (região) ou x^2 + y^2 = 4 (curva)

Nomes sem valor (que não são variáveis da sessão nem comandos) são parâmetros:
a interface mostra um slider para cada um e manda o valor atual em `parametros`.

As expressões passam pelo mesmo parser seguro do motor; só depois a árvore do SymPy
é compilada (lambdify) para NumPy, sem texto do usuário no código gerado.
"""

from __future__ import annotations

import math
import re
from collections import OrderedDict
from dataclasses import dataclass

import numpy as np
import sympy as sp
from sympy.parsing.sympy_parser import parse_expr

from calceng.entrada import preprocessar
from calceng.funcoes.basicas import normalizar
from calceng.lista import Lista
from calceng.motor import TRANSFORMACOES, Opcoes, _namespace, nomes_conhecidos
from calceng.sessao import Sessao

TIPOS = ("funcao", "parametrica", "polar", "sequencia", "implicita")
_VARIAVEIS = {
    "funcao": ("x",),
    "parametrica": ("t",),
    "polar": ("θ", "theta"),
    "sequencia": ("n", "u"),
    "implicita": ("x", "y"),
}
# Prefixo opcional "y =", "r =", "u(n) =" que o usuário pode digitar antes da expressão.
_RE_PREFIXO = {
    "funcao": re.compile(r"^\s*(?:y|f\s*\(\s*x\s*\))\s*=(?!=)"),
    "polar": re.compile(r"^\s*r\s*(?:\(\s*(?:θ|theta)\s*\))?\s*=(?!=)"),
    "sequencia": re.compile(r"^\s*u\s*\(\s*n\s*\)\s*=(?!=)"),
}

PONTOS = {"funcao": 800, "parametrica": 1000, "polar": 720}
GRADE = 201  # pontos por eixo nas regiões implícitas
MAX_TERMOS = 5000
MAX_LINHAS = 500

_RE_NUMERO = re.compile(r"(?<![\wͰ-Ͽ])(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")
_RE_NOME = re.compile(r"[A-Za-z_Ͱ-Ͽ][\wͰ-Ͽ]*")
_RE_RECURSIVA = re.compile(r"(?<![\wͰ-Ͽ])u\s*\(|(?<=\d)u\s*\(")  # u(…), também em 2u(n−1)


@dataclass
class Traco:
    id: str
    tipo: str
    expr: str
    expr2: str = ""  # y(t) da paramétrica
    iniciais: str = ""  # termos iniciais da sequência recursiva: "1, 1"
    db: bool = False  # polar em dB (normalizado ao máximo)

    @classmethod
    def de_dict(cls, d: dict) -> Traco:
        t = cls(
            id=str(d.get("id", "")),
            tipo=str(d.get("tipo", "funcao")),
            expr=str(d.get("expr", "")),
            expr2=str(d.get("expr2", "")),
            iniciais=str(d.get("iniciais", "")),
            db=bool(d.get("db", False)),
        )
        if t.tipo not in TIPOS:
            raise ValueError(f"tipo de gráfico desconhecido: {t.tipo}")
        return t

    def textos(self) -> list[str]:
        if self.tipo == "parametrica":
            return [self.expr, self.expr2]
        if self.tipo == "sequencia":
            return [self.expr, self.iniciais]
        return [self.expr]


# ---------------------------------------------------------------- parâmetros


def _nomes(texto: str) -> list[str]:
    """Nomes usados no texto, na ordem, sem os que são chamadas de função (nome seguido de "(")."""
    texto = _RE_NUMERO.sub(" ", texto)
    nomes = []
    for m in _RE_NOME.finditer(texto):
        if texto[m.end() :].lstrip().startswith("("):
            continue
        if m.group(0) not in nomes:
            nomes.append(m.group(0))
    return nomes


def parametros(tracos: list[Traco], sessao: Sessao) -> list[str]:
    """Nomes livres dos traços (sem valor na sessão, nem comandos): viram sliders."""
    conhecidos = nomes_conhecidos() | set(sessao.definicoes) | {"π"}
    saida: list[str] = []
    for t in tracos:
        proprias = set(_VARIAVEIS[t.tipo])
        for texto in t.textos():
            for nome in _nomes(_sem_prefixo(t.tipo, texto)):
                if nome not in conhecidos and nome not in proprias and nome not in saida:
                    saida.append(nome)
    return saida


def _sem_prefixo(tipo: str, texto: str) -> str:
    rx = _RE_PREFIXO.get(tipo)
    return rx.sub("", texto, count=1) if rx else texto


# ---------------------------------------------------------------- compilação


def _numero_param(v) -> sp.Expr:
    v = float(v)
    if not math.isfinite(v):
        raise ValueError("valor de parâmetro inválido")
    return sp.Integer(int(v)) if v.is_integer() else sp.Float(v, 15)


def _contexto(opcoes: Opcoes, sessao: Sessao, valores: dict[str, float]) -> dict:
    ns = _namespace(Opcoes(modo="home", angulo=opcoes.angulo), sessao)
    for nome, v in valores.items():
        ns[nome] = _numero_param(v)
    return ns


def _interpretar(texto: str, ns: dict, locais: dict) -> sp.Basic:
    texto = re.sub(r"\btheta\b", "θ", texto)
    valor = parse_expr(preprocessar(texto), local_dict=dict(locais), global_dict=ns,
                       transformations=TRANSFORMACOES)  # fmt: skip
    return normalizar(valor)


def _verificar(expr, simbolos) -> sp.Expr:
    if isinstance(expr, sp.Lambda):
        raise ValueError("isto é uma função: chame-a com a variável, ex.: f(x)")
    if not isinstance(expr, sp.Expr):
        raise ValueError("a expressão não dá um número")
    sobra = expr.free_symbols - set(simbolos)
    if sobra:
        nomes = ", ".join(sorted(str(s) for s in sobra))
        raise ValueError(f"variável sem valor: {nomes}")
    return expr


def _compilar(expr: sp.Expr, simbolos: tuple[sp.Symbol, ...]):
    """Função vetorizada (arrays NumPy → array complexo). NaN onde não há valor."""
    expr = _verificar(expr, simbolos)
    try:
        f = sp.lambdify(simbolos, expr, modules="numpy")
        teste = np.linspace(0.3, 0.7, 3)
        with np.errstate(all="ignore"):
            np.asarray(f(*[teste] * len(simbolos)), dtype=complex)

        def vetorizada(*arrays):
            with np.errstate(all="ignore"):
                r = np.asarray(f(*arrays), dtype=complex)
            return np.broadcast_to(r, np.broadcast(*arrays).shape).copy()

        return vetorizada
    except Exception:  # noqa: BLE001 — sem equivalente no NumPy: ponto a ponto com mpmath
        g = sp.lambdify(simbolos, expr, modules="mpmath")

        def ponto_a_ponto(*arrays):
            b = np.broadcast_arrays(*arrays)
            saida = np.full(b[0].shape, np.nan, dtype=complex)
            for idx in np.ndindex(saida.shape):
                try:
                    saida[idx] = complex(g(*[float(a[idx]) for a in b]))
                except Exception:  # noqa: BLE001, S112
                    continue
            return saida

        return ponto_a_ponto


def _real(c: np.ndarray) -> np.ndarray:
    """Parte real onde o valor é real (parte imaginária desprezível); NaN no resto."""
    c = np.asarray(c, dtype=complex)
    with np.errstate(all="ignore"):
        real = np.abs(c.imag) <= 1e-9 * (1 + np.abs(c.real))
        y = np.where(real & np.isfinite(c.real), c.real, np.nan)
    return y


def _avaliar(f, x: np.ndarray) -> np.ndarray:
    """Avalia e preenche singularidades removíveis (sin(x)/x em 0) pelos vizinhos."""
    y = _real(f(x))
    buracos = np.flatnonzero(np.isnan(y))
    if buracos.size and buracos.size < y.size:
        passo = (x[-1] - x[0]) / max(len(x) - 1, 1) if len(x) > 1 else 1.0
        h = 1e-6 * (abs(passo) or 1.0)
        xb = x[buracos]
        a, b = _real(f(xb - h)), _real(f(xb + h))
        with np.errstate(all="ignore"):
            perto = np.abs(a - b) <= 1e-4 * (1 + np.abs(a) + np.abs(b))
        ok = np.isfinite(a) & np.isfinite(b) & perto
        y[buracos[ok]] = (a[ok] + b[ok]) / 2
    return y


class _Cache:
    """Funções já compiladas (parse + lambdify), para os sliders responderem rápido."""

    def __init__(self, tamanho: int = 96) -> None:
        self.itens: OrderedDict = OrderedDict()
        self.tamanho = tamanho

    def obter(self, chave, criar):
        if chave in self.itens:
            self.itens.move_to_end(chave)
            return self.itens[chave]
        valor = criar()
        self.itens[chave] = valor
        if len(self.itens) > self.tamanho:
            self.itens.popitem(last=False)
        return valor


_CACHE = _Cache()


class _Compilador:
    def __init__(self, opcoes: Opcoes, sessao: Sessao, valores: dict[str, float]) -> None:
        self.opcoes, self.sessao, self.valores = opcoes, sessao, valores
        self._ns: dict | None = None
        self._assinatura = (
            opcoes.angulo,
            tuple((d.nome, d.fonte) for d in sessao.definicoes.values()),
        )

    @property
    def ns(self) -> dict:
        if self._ns is None:
            self._ns = _contexto(self.opcoes, self.sessao, self.valores)
        return self._ns

    def expressao(self, texto: str, variaveis: tuple[str, ...], extra: dict | None = None):
        locais = {v: sp.Symbol(v) for v in variaveis}
        locais.update(extra or {})
        return _interpretar(texto, self.ns, locais)

    def funcoes(self, texto: str, variaveis: tuple[str, ...]) -> list:
        """Compila o texto (uma expressão ou uma lista delas) em funções vetorizadas."""
        usados = tuple(sorted((n, self.valores[n]) for n in _nomes(texto) if n in self.valores))
        chave = (texto, variaveis, usados, self._assinatura)

        def criar():
            expr = self.expressao(texto, variaveis)
            simbolos = tuple(sp.Symbol(v) for v in variaveis)
            partes = list(expr.args) if isinstance(expr, Lista) else [expr]
            if not partes:
                raise ValueError("lista vazia")
            return [_compilar(p, simbolos) for p in partes]

        return _CACHE.obter(chave, criar)


# ---------------------------------------------------------------- amostragem


def _json_array(a: np.ndarray, digitos: int = 10) -> list:
    return [float(f"{v:.{digitos}g}") if math.isfinite(v) else None for v in np.asarray(a, float)]


def _quebrar_assintotas(x: np.ndarray, y: np.ndarray, ymin: float, ymax: float):
    """Insere NaN entre pontos vizinhos que pulam de um lado ao outro da janela (tan, 1/x)."""
    altura = ymax - ymin
    with np.errstate(invalid="ignore"):
        salto = np.abs(np.diff(y)) > altura
        lados = ((y[:-1] > ymax) & (y[1:] < ymin)) | ((y[:-1] < ymin) & (y[1:] > ymax))
    cortes = np.flatnonzero(salto & lados) + 1
    if cortes.size:
        x = np.insert(x, cortes, np.nan)
        y = np.insert(y, cortes, np.nan)
    return x, y


def _faixa_automatica(valores: list[np.ndarray]) -> tuple[float, float]:
    """Faixa de y que mostra as curvas sem deixar assíntotas achatarem o resto."""
    v = np.concatenate([a[np.isfinite(a)] for a in valores]) if valores else np.array([])
    if v.size == 0:
        return -10.0, 10.0
    lo, hi = float(v.min()), float(v.max())
    plo, phi = (float(q) for q in np.percentile(v, [2, 98]))
    if hi - lo > 3 * max(phi - plo, 1e-300):
        lo, hi = plo, phi
    if hi - lo < 1e-12 * max(1.0, abs(hi)):
        meio = (hi + lo) / 2
        folga = max(1.0, abs(meio) * 0.1)
        return meio - folga, meio + folga
    margem = 0.08 * (hi - lo)
    return lo - margem, hi + margem


def _intervalo(janela: dict, a: str, b: str, padrao: tuple[float, float]) -> tuple[float, float]:
    try:
        lo = float(janela[a]) if janela.get(a) is not None else padrao[0]
        hi = float(janela[b]) if janela.get(b) is not None else padrao[1]
    except (TypeError, ValueError) as exc:
        raise ValueError("janela inválida") from exc
    if not (math.isfinite(lo) and math.isfinite(hi)) or hi <= lo:
        raise ValueError(f"intervalo inválido: {a} deve ser menor que {b}")
    return lo, hi


def _volta(opcoes: Opcoes) -> float:
    return 360.0 if opcoes.angulo == "deg" else 2 * math.pi


def _funcao(comp: _Compilador, t: Traco, xmin: float, xmax: float) -> list[dict]:
    x = np.linspace(xmin, xmax, PONTOS["funcao"] + 1)
    return [
        {"x": x, "y": _avaliar(f, x)} for f in comp.funcoes(_sem_prefixo("funcao", t.expr), ("x",))
    ]


def _parametrica(comp: _Compilador, t: Traco, tmin: float, tmax: float) -> list[dict]:
    if not t.expr.strip() or not t.expr2.strip():
        raise ValueError("preencha x(t) e y(t)")
    tt = np.linspace(tmin, tmax, PONTOS["parametrica"] + 1)
    fx, fy = comp.funcoes(t.expr, ("t",)), comp.funcoes(t.expr2, ("t",))
    if len(fx) != len(fy):
        raise ValueError("x(t) e y(t) devem ter o mesmo número de curvas")
    return [
        {"t": tt, "x": _avaliar(a, tt), "y": _avaliar(b, tt)} for a, b in zip(fx, fy, strict=True)
    ]


def _polar(comp: _Compilador, t: Traco, tmin: float, tmax: float, piso_db: float) -> list[dict]:
    theta = np.linspace(tmin, tmax, PONTOS["polar"] + 1)
    rad = theta * (math.pi / 180 if comp.opcoes.angulo == "deg" else 1.0)
    curvas = []
    for f in comp.funcoes(_sem_prefixo("polar", t.expr), ("θ",)):
        r = _avaliar(f, theta)
        raio = r
        if t.db:
            mag = np.abs(r)
            pico = np.nanmax(mag) if np.isfinite(mag).any() else np.nan
            if not (pico > 0):
                raise ValueError("em dB, r precisa ter algum valor diferente de zero")
            with np.errstate(divide="ignore", invalid="ignore"):
                r = np.maximum(20 * np.log10(mag / pico), piso_db)
            r = np.where(np.isfinite(mag), r, np.nan)
            raio = r - piso_db
        curvas.append({
            "theta": np.degrees(rad), "r": r,
            "x": raio * np.cos(rad), "y": raio * np.sin(rad),
        })  # fmt: skip
    return curvas


def _termos_recursivos(comp: _Compilador, t: Traco, n0: int, n1: int) -> np.ndarray:
    """Calcula u(n0)…u(n1) de uma sequência com u(n−1), u(n−2)…"""
    u = sp.Function("u")
    n = sp.Symbol("n")
    expr = comp.expressao(_sem_prefixo("sequencia", t.expr), ("n",), {"u": u})
    if isinstance(expr, Lista):
        raise ValueError("sequência recursiva com lista não é suportada")
    atrasos: dict[sp.Basic, sp.Symbol] = {}
    for chamada in expr.atoms(sp.Function):
        if chamada.func != u:
            continue
        k = sp.simplify(n - chamada.args[0])
        if len(chamada.args) != 1 or not (k.is_Integer and k > 0):
            raise ValueError("use termos anteriores na forma u(n−1), u(n−2)…")
        atrasos[chamada] = sp.Symbol(f"u_{int(k)}")
    ordem = max(int(str(s)[2:]) for s in atrasos.values())
    if ordem > 50:
        raise ValueError("recursão profunda demais (máximo u(n−50))")
    iniciais = [x for x in (p.strip() for p in t.iniciais.split(",")) if x]
    if len(iniciais) < ordem:
        raise ValueError(f"informe {ordem} termo(s) inicial(is): u({n0})…u({n0 + ordem - 1})")
    valores = []
    for texto in iniciais[:ordem]:
        v = _real(np.array([complex(sp.N(_verificar(comp.expressao(texto, ()), ())))]))[0]
        valores.append(v)
    simbolos = (n, *[sp.Symbol(f"u_{k}") for k in range(1, ordem + 1)])
    f = _compilar(expr.xreplace(atrasos), simbolos)
    termos = valores[: n1 - n0 + 1]
    for m in range(n0 + ordem, n1 + 1):
        anteriores = [np.array([termos[-k]]) for k in range(1, ordem + 1)]
        termos.append(float(_real(f(np.array([float(m)]), *anteriores))[0]))
    return np.array(termos, dtype=float)


def _sequencia(comp: _Compilador, t: Traco, n0: int, n1: int) -> list[dict]:
    n = np.arange(n0, n1 + 1, dtype=float)
    texto = _sem_prefixo("sequencia", t.expr)
    if _RE_RECURSIVA.search(texto):
        return [{"x": n, "y": _termos_recursivos(comp, t, n0, n1)}]
    return [{"x": n, "y": _real(f(n))} for f in comp.funcoes(texto, ("n",))]


def _limites_sequencia(janela: dict) -> tuple[int, int]:
    try:
        n0 = int(janela.get("nmin", 0) if janela.get("nmin") is not None else 0)
        n1 = int(janela.get("nmax", 20) if janela.get("nmax") is not None else 20)
    except (TypeError, ValueError) as exc:
        raise ValueError("n deve ser inteiro") from exc
    if n1 < n0:
        raise ValueError("nmin deve ser menor que nmax")
    if n1 - n0 + 1 > MAX_TERMOS:
        raise ValueError(f"no máximo {MAX_TERMOS} termos")
    return n0, n1


_RELACOES = {
    sp.StrictLessThan: "<",
    sp.LessThan: "<=",
    sp.StrictGreaterThan: ">",
    sp.GreaterThan: ">=",
    sp.Eq: "=",
}


def _implicita(
    comp: _Compilador, t: Traco, xs: tuple[float, float], ys: tuple[float, float]
) -> dict:
    """Valores de F = lado esquerdo − lado direito numa grade, e a relação (<, <=, >, >=, =).

    A interface pinta a região onde a relação vale e traça a borda F = 0
    (tracejada nas desigualdades estritas, como nos livros).
    """
    expr = comp.expressao(t.expr, ("x", "y"))
    relacao = _RELACOES.get(type(expr))
    if relacao is None:
        raise ValueError("escreva uma equação (x^2 + y^2 = 4) ou inequação (y > x^2) em x e y")
    x = np.linspace(*xs, GRADE)
    y = np.linspace(*ys, GRADE)
    gx, gy = np.meshgrid(x, y)
    simbolos = (sp.Symbol("x"), sp.Symbol("y"))
    f = _real(_compilar(expr.lhs - expr.rhs, simbolos)(gx, gy))
    z = [_json_array(linha, 6) for linha in f]
    modo = "curva" if relacao == "=" else "regiao"
    return {"x": _json_array(x), "y": _json_array(y), "z": z, "modo": modo, "relacao": relacao}


def _erro(exc: Exception) -> str:
    from calceng.motor import _mensagem_erro

    return _mensagem_erro(exc)


def grafico(pedido: dict, opcoes: Opcoes, sessao: Sessao) -> dict:
    """Amostra todos os traços na janela pedida.

    pedido = {"tracos": [...], "janela": {xmin, xmax, ymin, ymax, tmin, tmax,
              θmin, θmax, nmin, nmax, piso_db}, "parametros": {nome: valor}}
    """
    tracos = [Traco.de_dict(d) for d in pedido.get("tracos", [])]
    janela = dict(pedido.get("janela") or {})
    nomes = parametros(tracos, sessao)
    entrada = pedido.get("parametros") or {}
    valores = {n: float(entrada.get(n, 1)) for n in nomes}
    comp = _Compilador(opcoes, sessao, valores)

    xs = _intervalo(janela, "xmin", "xmax", (-10.0, 10.0))
    volta = _volta(opcoes)
    ts = _intervalo(janela, "tmin", "tmax", (0.0, volta))
    thetas = _intervalo(janela, "θmin", "θmax", (0.0, volta))
    piso = float(janela.get("piso_db") if janela.get("piso_db") is not None else -40)
    if not (math.isfinite(piso) and piso < 0):
        raise ValueError("o piso em dB deve ser negativo")

    saida: dict[str, dict] = {}
    curvas_y: list[np.ndarray] = []
    for t in tracos:
        if t.tipo == "implicita" or not t.expr.strip():
            continue
        try:
            if t.tipo == "funcao":
                curvas = _funcao(comp, t, *xs)
                curvas_y += [c["y"] for c in curvas]
            elif t.tipo == "parametrica":
                curvas = _parametrica(comp, t, *ts)
            elif t.tipo == "polar":
                curvas = _polar(comp, t, *thetas, piso)
            else:
                curvas = _sequencia(comp, t, *_limites_sequencia(janela))
                curvas_y += [c["y"] for c in curvas]
            saida[t.id] = {"curvas": curvas}
        except Exception as exc:  # noqa: BLE001 — o erro aparece ao lado do traço
            saida[t.id] = {"erro": _erro(exc)}

    automatico = janela.get("ymin") is None or janela.get("ymax") is None
    ys = (
        _faixa_automatica(curvas_y) if automatico else _intervalo(janela, "ymin", "ymax", (-10, 10))
    )

    resposta = []
    for t in tracos:
        item: dict = {"id": t.id, "tipo": t.tipo}
        if not t.expr.strip():
            item.update(ok=True, curvas=[])
        elif t.tipo == "implicita":
            try:
                item.update(ok=True, curvas=[], grade=_implicita(comp, t, xs, ys))
            except Exception as exc:  # noqa: BLE001
                item.update(ok=False, erro=_erro(exc))
        elif "erro" in saida[t.id]:
            item.update(ok=False, erro=saida[t.id]["erro"])
        else:
            curvas = []
            for c in saida[t.id]["curvas"]:
                if t.tipo == "funcao":
                    c["x"], c["y"] = _quebrar_assintotas(c["x"], c["y"], *ys)
                curvas.append({k: _json_array(v) for k, v in c.items()})
            item.update(ok=True, curvas=curvas)
        resposta.append(item)
    return {"tracos": resposta, "parametros": nomes, "y": list(ys)}


# ---------------------------------------------------------------- tabela

_PREFIXO_COLUNA = {
    "funcao": ("F",),
    "parametrica": ("X", "Y"),
    "polar": ("R",),
    "sequencia": ("U",),
}


def tabela(pedido: dict, opcoes: Opcoes, sessao: Sessao) -> dict:
    """Valores dos traços em `linhas` pontos a partir de `inicio`, de `passo` em `passo`.

    O mesmo valor vale como x, t, θ ou n, conforme o tipo de cada traço.
    """
    tracos = [Traco.de_dict(d) for d in pedido.get("tracos", []) if d.get("tipo") != "implicita"]
    tracos = [t for t in tracos if t.expr.strip()]
    nomes = parametros(tracos, sessao)
    entrada = pedido.get("parametros") or {}
    comp = _Compilador(opcoes, sessao, {n: float(entrada.get(n, 1)) for n in nomes})
    try:
        inicio, passo = float(pedido.get("inicio", 0)), float(pedido.get("passo", 1))
        linhas = int(pedido.get("linhas", 20))
    except (TypeError, ValueError) as exc:
        raise ValueError("início, passo e linhas devem ser números") from exc
    if not (math.isfinite(inicio) and math.isfinite(passo)) or passo == 0:
        raise ValueError("o passo deve ser diferente de zero")
    linhas = max(1, min(linhas, MAX_LINHAS))
    v = inicio + passo * np.arange(linhas)

    colunas: list[dict] = []
    for t in tracos:
        prefixos = _PREFIXO_COLUNA[t.tipo]
        try:
            if t.tipo == "funcao":
                valores = [
                    _avaliar(f, v) for f in comp.funcoes(_sem_prefixo("funcao", t.expr), ("x",))
                ]
            elif t.tipo == "polar":
                valores = [
                    _avaliar(f, v) for f in comp.funcoes(_sem_prefixo("polar", t.expr), ("θ",))
                ]
            elif t.tipo == "parametrica":
                fx, fy = comp.funcoes(t.expr, ("t",)), comp.funcoes(t.expr2 or "0", ("t",))
                valores = [_avaliar(f, v) for par in zip(fx, fy, strict=False) for f in par]
            else:
                valores = _tabela_sequencia(comp, t, v, _limites_sequencia(pedido)[0])
            nomes_col = _nomes_colunas(t, prefixos, len(valores))
            for nome, coluna in zip(nomes_col, valores, strict=True):
                colunas.append({"nome": nome, "id": t.id, "valores": _json_array(coluna, 12)})
        except Exception as exc:  # noqa: BLE001
            colunas.append({"nome": prefixos[0] + t.id, "id": t.id, "erro": _erro(exc)})
    return {"variavel": _json_array(v, 12), "colunas": colunas, "parametros": nomes}


def _nomes_colunas(t: Traco, prefixos: tuple[str, ...], quantos: int) -> list[str]:
    por_curva = len(prefixos)
    curvas = quantos // por_curva
    nomes = []
    for k in range(curvas):
        sufixo = f".{k + 1}" if curvas > 1 else ""
        nomes += [f"{p}{t.id}{sufixo}" for p in prefixos]
    return nomes


def _tabela_sequencia(comp: _Compilador, t: Traco, v: np.ndarray, n0: int) -> list[np.ndarray]:
    """Termos da sequência nos valores inteiros de v; a recursiva começa em n0 (o nmin)."""
    inteiros = np.isclose(v, np.round(v))
    texto = _sem_prefixo("sequencia", t.expr)
    if not _RE_RECURSIVA.search(texto):
        return [np.where(inteiros, _real(f(v)), np.nan) for f in comp.funcoes(texto, ("n",))]
    pedidos = np.round(v[inteiros]).astype(int)
    if pedidos.size == 0:
        return [np.full(v.shape, np.nan)]
    n1 = int(pedidos.max())
    if n1 - n0 + 1 > MAX_TERMOS:
        raise ValueError(f"no máximo {MAX_TERMOS} termos")
    termos = _termos_recursivos(comp, t, n0, max(n1, n0))
    saida = np.full(v.shape, np.nan)
    for k in np.flatnonzero(inteiros):
        m = int(round(v[k])) - n0
        if 0 <= m < termos.size:
            saida[k] = termos[m]
    return [saida]
