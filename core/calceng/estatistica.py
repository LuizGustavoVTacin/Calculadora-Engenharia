"""Painel de estatística (como os apps Statistics 1Var/2Var e Inference da HP Prime).

Recebe pedidos em dicionário (vindos do app em JSON) e devolve números em float, prontos
para tabelas e gráficos. A matemática é a mesma das funções do catálogo
(calceng.funcoes.estatistica, calceng.inferencia e calceng.distribuicoes).
"""

from __future__ import annotations

import math
import re

import mpmath as mp
import numpy as np
import sympy as sp

from calceng import inferencia as inf
from calceng.distribuicoes import CONTINUAS, DISCRETAS, DPS, inversa, validar
from calceng.formatacao import imprimir
from calceng.funcoes import estatistica as est
from calceng.lista import Lista
from calceng.sessao import Sessao

MAX_VALORES = 100_000
_RE_NUMERO = re.compile(r"[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?")
_RE_DECIMAL_VIRGULA = re.compile(r"[+-]?\d+,\d+")


# ---------------------------------------------------------------- leitura dos dados


def ler_dados(texto: str, sessao: Sessao | None = None, nome: str = "dados") -> list[float]:
    """Números separados por espaço, vírgula, ponto e vírgula ou linha; ou uma expressão
    da calculadora que dê uma lista (o nome de uma variável, seq(…), …).

    Colado de planilha em português (um número por linha, como 1,5), a vírgula é decimal.
    """
    texto = (texto or "").strip()
    if not texto:
        raise ValueError(f"{nome}: digite os valores")
    if re.search(r"[\n;\t]", texto) or " " not in texto.strip():
        pedacos = [p for p in re.split(r"[\s;]+", texto) if p]
        if pedacos and all(
            _RE_DECIMAL_VIRGULA.fullmatch(p) or _RE_NUMERO.fullmatch(p) for p in pedacos
        ):
            if any("," in p for p in pedacos) and re.search(r"[\n;\t]", texto):
                return _limitar([float(p.replace(",", ".")) for p in pedacos], nome)
    pedacos = [p for p in re.split(r"[\s,;]+", texto) if p]
    if all(_RE_NUMERO.fullmatch(p) for p in pedacos):
        return _limitar([float(p) for p in pedacos], nome)
    return _limitar(_avaliar_lista(texto, sessao, nome), nome)


def _avaliar_lista(texto: str, sessao: Sessao | None, nome: str) -> list[float]:
    from calceng.motor import Opcoes, avaliar

    s = sessao if sessao is not None else Sessao()
    ans = s.ans
    try:
        r = avaliar(texto, Opcoes(modo="home"), s)
        valor = s.ans
    finally:
        s.ans = ans  # o painel não mexe no Ans da calculadora
    if not r.ok:
        raise ValueError(f"{nome}: {r.erro}")
    if isinstance(valor, sp.MatrixBase) and 1 in valor.shape:
        valor = Lista(*valor)
    if not isinstance(valor, Lista):
        raise ValueError(f"{nome}: a expressão não resultou numa lista")
    try:
        return [float(sp.N(v)) for v in valor.args]
    except TypeError as exc:
        raise ValueError(f"{nome}: a lista tem valores não numéricos") from exc


def _limitar(v: list[float], nome: str) -> list[float]:
    if len(v) > MAX_VALORES:
        raise ValueError(f"{nome}: no máximo {MAX_VALORES} valores")
    if not all(math.isfinite(x) for x in v):
        raise ValueError(f"{nome}: há valores infinitos ou indefinidos")
    return v


def _f(v) -> float | None:
    if v is None:
        return None
    v = float(v)
    return v if math.isfinite(v) else None


# ---------------------------------------------------------------- 1 variável


def uma_variavel(pedido: dict, sessao: Sessao | None = None) -> dict:
    x = ler_dados(pedido.get("dados", ""), sessao)
    freq_texto = (pedido.get("frequencias") or "").strip()
    f = ler_dados(freq_texto, sessao, "frequências") if freq_texto else None
    if f is not None:
        if len(f) != len(x):
            raise ValueError(f"há {len(x)} valores e {len(f)} frequências")
        if any(w < 0 or w != int(w) for w in f):
            raise ValueError("as frequências devem ser inteiros ≥ 0")
        if sum(f) == 0:
            raise ValueError("a soma das frequências é zero")

    n = sum(f) if f else len(x)
    expandido = est._expandir(x, [int(w) for w in f]) if f else x
    ordenados = sorted(expandido)
    m = est.media(x, f)
    ss, _ = est.soma_quadrados(x, f)
    resumo = [
        ("n", "n", n),
        ("Soma", "Σx", sum(xi * wi for xi, wi in zip(x, f or [1] * len(x), strict=True))),
        ("Média", "x̄", m),
        ("Desvio padrão amostral", "s", math.sqrt(ss / (n - 1)) if n > 1 else None),
        ("Desvio padrão populacional", "σ", math.sqrt(ss / n)),
        ("Variância amostral", "s²", ss / (n - 1) if n > 1 else None),
        ("Mínimo", "mín", ordenados[0]),
    ]
    caixa = None
    if len(ordenados) >= 2:
        q1, med, q3 = est.quartis(ordenados)
        iq = q3 - q1
        li, ls = q1 - 1.5 * iq, q3 + 1.5 * iq
        dentro = [v for v in ordenados if li <= v <= ls]
        caixa = {
            "q1": q1,
            "mediana": med,
            "q3": q3,
            "bigode_inf": dentro[0],
            "bigode_sup": dentro[-1],
            "atipicos": sorted({v for v in ordenados if v < li or v > ls}),
        }
        resumo += [("Q1", "Q1", q1), ("Mediana", "Med", med), ("Q3", "Q3", q3)]
    else:
        resumo.append(("Mediana", "Med", ordenados[0]))
    resumo.append(("Máximo", "máx", ordenados[-1]))
    if caixa:
        resumo.append(("Amplitude interquartil", "IQR", caixa["q3"] - caixa["q1"]))
    resumo.append(("Amplitude", "R", ordenados[-1] - ordenados[0]))
    for rotulo, simbolo, fn in (
        ("Assimetria", "G1", est.assimetria),
        ("Curtose (excesso)", "G2", est.curtose),
    ):
        try:
            resumo.append((rotulo, simbolo, fn(ordenados)))
        except ValueError:
            pass
    modas = est.modas(ordenados)
    if len(modas) < len(set(ordenados)) and len(modas) <= 5:
        resumo.append(("Moda", "Mo", ", ".join(f"{v:.12g}" for v in modas)))

    return {
        "n": n,
        "resumo": [
            {"rotulo": r, "simbolo": s, "valor": v if isinstance(v, str) else _f(v)}
            for r, s, v in resumo
        ],
        "valores": x,
        "frequencias": f,
        "caixa": caixa,
        "histograma": histograma(ordenados, pedido.get("classes"), pedido.get("largura")),
    }


def histograma(ordenados: list[float], classes=None, largura=None) -> dict:
    lo, hi = ordenados[0], ordenados[-1]
    n = len(ordenados)
    if largura:
        largura = float(largura)
        if largura <= 0:
            raise ValueError("a largura das classes deve ser positiva")
        k = max(1, math.ceil((hi - lo) / largura + 1e-12))
        if k > 500:
            raise ValueError("largura pequena demais (mais de 500 classes)")
    else:
        k = int(classes) if classes else max(1, math.ceil(math.log2(n) + 1))  # Sturges
        k = min(max(k, 1), 500)
        largura = (hi - lo) / k if hi > lo else 1.0
    bordas = [lo + i * largura for i in range(k + 1)]
    if bordas[-1] < hi:
        bordas.append(bordas[-1] + largura)
    contagens, _ = np.histogram(ordenados, bins=bordas)
    return {"bordas": bordas, "contagens": [int(c) for c in contagens], "largura": largura}


# ---------------------------------------------------------------- 2 variáveis

MODELOS = {
    "linear": ("Linear", "y = m·x + b"),
    "quadratico": ("Quadrático", "y = a·x² + b·x + c"),
    "cubico": ("Cúbico", "y = a·x³ + b·x² + c·x + d"),
    "exponencial": ("Exponencial", "y = a·e^(b·x)"),
    "logaritmico": ("Logarítmico", "y = a + b·ln x"),
    "potencia": ("Potência", "y = a·x^b"),
}


def _ajustar(modelo: str, x: list[float], y: list[float]):
    X, Y = Lista(*x), Lista(*y)
    if modelo == "linear":
        return est.linfit(X, Y)
    if modelo == "quadratico":
        return est.polyfit(X, Y, 2)
    if modelo == "cubico":
        return est.polyfit(X, Y, 3)
    if modelo == "exponencial":
        return est.expfit(X, Y)
    if modelo == "logaritmico":
        return est.logfit(X, Y)
    if modelo == "potencia":
        return est.powfit(X, Y)
    raise ValueError(f"modelo desconhecido: {modelo}")


def duas_variaveis(pedido: dict, sessao: Sessao | None = None, digitos: int = 6) -> dict:
    x = ler_dados(pedido.get("x", ""), sessao, "X")
    y = ler_dados(pedido.get("y", ""), sessao, "Y")
    if len(x) != len(y):
        raise ValueError(f"X tem {len(x)} valores e Y tem {len(y)}")
    if len(x) < 2:
        raise ValueError("são necessários pelo menos 2 pares (x, y)")
    xs = sp.Symbol("x")
    escolhido = pedido.get("modelo", "linear")
    if escolhido not in MODELOS:
        raise ValueError(f"modelo desconhecido: {escolhido}")

    ajustes = []
    for chave, (nome, forma) in MODELOS.items():
        item = {"modelo": chave, "nome": nome, "forma": forma}
        try:
            expr = _ajustar(chave, x, y)
            f = sp.lambdify(xs, expr, "math")
            previsto = [f(v) for v in x]
            item.update(
                {
                    "ok": True,
                    "r2": _f(est.r_quadrado(x, y, previsto)),
                    "texto": imprimir(expr, "padrao", digitos)[0],
                    "latex": imprimir(expr, "padrao", digitos)[1],
                    "completo": imprimir(expr, "padrao", 15)[0],
                }
            )
            if chave == escolhido:
                lo, hi = min(x), max(x)
                margem = (hi - lo) * 0.05 or 1.0
                grade = np.linspace(lo - margem, hi + margem, 241)
                curva = []
                for v in grade:
                    try:
                        c = f(float(v))
                        curva.append(c if isinstance(c, float | int) and math.isfinite(c) else None)
                    except (ValueError, ZeroDivisionError, OverflowError):
                        curva.append(None)
                item["curva"] = {"x": grade.tolist(), "y": curva}
                item["residuos"] = [yi - p for yi, p in zip(y, previsto, strict=True)]
        except ValueError as exc:
            item.update({"ok": False, "erro": str(exc)})
        ajustes.append(item)

    sel = next(a for a in ajustes if a["modelo"] == escolhido)
    if not sel["ok"]:
        raise ValueError(sel["erro"])
    mx, my = sum(x) / len(x), sum(y) / len(y)
    resumo = [
        ("n", "n", len(x)),
        ("Média de X", "x̄", mx),
        ("Média de Y", "ȳ", my),
        ("Desvio padrão de X", "sx", math.sqrt(est.variancia(x))),
        ("Desvio padrão de Y", "sy", math.sqrt(est.variancia(y))),
        ("Covariância", "sxy", est.covariancia(x, y)),
    ]
    try:
        resumo.append(("Correlação de Pearson", "r", est.correlacao(x, y)))
    except ValueError:
        pass
    resumo.append(("Coeficiente de determinação", "R²", sel["r2"]))
    return {
        "n": len(x),
        "x": x,
        "y": y,
        "resumo": [{"rotulo": r, "simbolo": s, "valor": _f(v)} for r, s, v in resumo],
        "ajustes": ajustes,
        "modelo": escolhido,
    }


# ---------------------------------------------------------------- inferência


def _num(campos: dict, chave: str, rotulo: str) -> float:
    v = campos.get(chave)
    if v is None or str(v).strip() == "":
        raise ValueError(f"preencha {rotulo}")
    try:
        return float(str(v).replace(",", "."))
    except ValueError as exc:
        raise ValueError(f"{rotulo}: número inválido") from exc


def _amostra(campos: dict, sufixo: str, sessao) -> tuple[float, float, int] | None:
    texto = (campos.get("dados" + sufixo) or "").strip()
    if not texto:
        return None
    v = ler_dados(texto, sessao, "amostra " + sufixo if sufixo else "amostra")
    if len(v) < 2:
        raise ValueError("a amostra precisa de pelo menos 2 valores")
    return sum(v) / len(v), math.sqrt(est.variancia(v)), len(v)


def _media_s_n(campos, sufixo, sessao, rot_s="s"):
    a = _amostra(campos, sufixo, sessao)
    if a:
        return a
    return (
        _num(campos, "media" + sufixo, "x̄" + sufixo),
        _num(campos, "s" + sufixo, rot_s + sufixo),
        _num(campos, "n" + sufixo, "n" + sufixo),
    )


def _distribuicao_do_teste(r: dict) -> tuple[str, list[float]]:
    if r.get("estatistica") == "χ²":
        return "chi2", [float(r["gl"])]
    if "gl" in r:
        return "t", [float(r["gl"])]
    return "normal", [0.0, 1.0]


def _curva(nome: str, params: list[float], lo: float, hi: float, pontos: int = 301):
    d = CONTINUAS[nome]
    with mp.workdps(15):
        xs = np.linspace(lo, hi, pontos)
        ys = [float(d.pdf(mp.mpf(float(v)), *[mp.mpf(p) for p in params])) for v in xs]
    return xs.tolist(), ys


def inferencia(pedido: dict, sessao: Sessao | None = None) -> dict:
    teste = pedido.get("teste", "z1")
    tipo = pedido.get("tipo", "teste")
    campos = pedido.get("campos", {})
    alfa = float(pedido.get("alfa", 0.05))
    conf = float(pedido.get("confianca", 0.95))
    cauda = int(pedido.get("cauda", 0))
    agrupado = bool(pedido.get("agrupado", False))
    if not 0 < alfa < 1:
        raise ValueError("α deve estar entre 0 e 1")

    linhas: list[tuple[str, object]] = []
    if teste in ("z1", "t1"):
        if teste == "z1":
            m, n = _num(campos, "media", "x̄"), _num(campos, "n", "n")
            a = _amostra(campos, "", sessao)
            if a:
                m, _, n = a
            sigma = _num(campos, "sigma", "σ")
            if tipo == "teste":
                r = inf.z1(m, _num(campos, "mu0", "μ0"), sigma, n, cauda)
            else:
                r = inf.zint1(m, sigma, n, conf)
        else:
            m, s, n = _media_s_n(campos, "", sessao)
            linhas += [("x̄", m), ("s", s), ("n", n)]
            r = (
                inf.t1(m, _num(campos, "mu0", "μ0"), s, n, cauda)
                if tipo == "teste"
                else inf.tint1(m, s, n, conf)
            )
    elif teste in ("z2", "t2"):
        if teste == "z2":
            m1, m2 = _num(campos, "media1", "x̄1"), _num(campos, "media2", "x̄2")
            n1, n2 = _num(campos, "n1", "n1"), _num(campos, "n2", "n2")
            s1, s2 = _num(campos, "sigma1", "σ1"), _num(campos, "sigma2", "σ2")
            args = (m1, m2, s1, s2, n1, n2)
            r = inf.z2(*args, cauda) if tipo == "teste" else inf.zint2(*args, conf)
        else:
            m1, s1, n1 = _media_s_n(campos, "1", sessao)
            m2, s2, n2 = _media_s_n(campos, "2", sessao)
            linhas += [("x̄1", m1), ("s1", s1), ("n1", n1), ("x̄2", m2), ("s2", s2), ("n2", n2)]
            args = (m1, m2, s1, s2, n1, n2)
            r = (
                inf.t2(*args, cauda, agrupado)
                if tipo == "teste"
                else inf.tint2(*args, conf, agrupado)
            )
    elif teste == "p1":
        x, n = _num(campos, "x", "x (sucessos)"), _num(campos, "n", "n")
        r = (
            inf.prop1(x, n, _num(campos, "p0", "p0"), cauda)
            if tipo == "teste"
            else inf.propint1(x, n, conf)
        )
        linhas.append(("p̂", x / n))
    elif teste == "p2":
        args = (
            _num(campos, "x1", "x1"),
            _num(campos, "n1", "n1"),
            _num(campos, "x2", "x2"),
            _num(campos, "n2", "n2"),
        )
        r = inf.prop2(*args, cauda) if tipo == "teste" else inf.propint2(*args, conf)
        linhas += [("p̂1", args[0] / args[1]), ("p̂2", args[2] / args[3])]
    elif teste == "chi2gof":
        tipo = "teste"
        r = inf.chi2_aderencia(
            ler_dados(campos.get("observados", ""), sessao, "observados"),
            ler_dados(campos.get("esperados", ""), sessao, "esperados"),
        )
    elif teste == "chi2ind":
        tipo = "teste"
        r = inf.chi2_independencia(_tabela(campos.get("tabela", "")))
    elif teste == "slope":
        x = ler_dados(campos.get("x", ""), sessao, "X")
        y = ler_dados(campos.get("y", ""), sessao, "Y")
        if tipo == "teste":
            r = inf.inclinacao_teste(x, y, cauda)
            linhas += [("b (inclinação)", r["inclinacao"]), ("a (intercepto)", r["intercepto"])]
        else:
            r = inf.inclinacao_intervalo(x, y, conf)
    else:
        raise ValueError(f"teste desconhecido: {teste}")

    if tipo == "intervalo":
        return _resposta_intervalo(r, conf, linhas)
    return _resposta_teste(r, alfa, linhas)


def _tabela(texto: str) -> list[list[float]]:
    linhas = [ln for ln in (texto or "").strip().splitlines() if ln.strip()]
    if not linhas:
        raise ValueError("digite a tabela: uma linha por categoria, valores separados por espaço")
    return [
        [float(v.replace(",", ".")) for v in re.split(r"[\s;]+", ln.strip()) if v] for ln in linhas
    ]


def _resposta_teste(r: dict, alfa: float, linhas: list) -> dict:
    nome, params = _distribuicao_do_teste(r)
    d = CONTINUAS[nome]
    estat, p, cauda = float(r["valor"]), float(r["p"]), r["cauda"]
    with mp.workdps(DPS):
        if cauda == 0:
            crit = [float(inversa(d, alfa / 2, *params)), float(inversa(d, 1 - alfa / 2, *params))]
            regioes = [[None, crit[0]], [crit[1], None]]
        elif cauda == -1:
            crit = [float(inversa(d, alfa, *params))]
            regioes = [[None, crit[0]]]
        else:
            crit = [float(inversa(d, 1 - alfa, *params))]
            regioes = [[crit[0], None]]
    rejeita = p < alfa
    simbolo = {"z": "z", "t": "t", "χ²": "χ²"}[r["estatistica"]]
    tabela = [(simbolo, estat)]
    if "gl" in r:
        tabela.append(("gl", float(r["gl"])))
    tabela += [
        ("p", p),
        ("crítico" if len(crit) == 1 else "críticos", ", ".join(f"{c:.6g}" for c in crit)),
    ]
    if "erro_padrao" in r:
        tabela.append(("erro padrão", float(r["erro_padrao"])))
    tabela += linhas

    # faixa do gráfico: cobre a estatística e os críticos
    if nome == "chi2":
        k = params[0]
        hi = max(estat, crit[-1], k + 4 * math.sqrt(2 * k)) * 1.1
        lo = 0.0
    else:
        alcance = max(4.0, abs(estat) * 1.15, *[abs(c) * 1.2 for c in crit])
        lo, hi = -alcance, alcance
    xs, ys = _curva(nome, params, lo, hi)
    return {
        "tipo": "teste",
        "rejeita": rejeita,
        "decisao": (
            f"p = {p:.4g} < α = {alfa:g}: rejeita H0"
            if rejeita
            else f"p = {p:.4g} ≥ α = {alfa:g}: não rejeita H0"
        ),
        "linhas": [{"rotulo": a, "valor": v if isinstance(v, str) else _f(v)} for a, v in tabela],
        "grafico": {
            "distribuicao": nome,
            "params": params,
            "x": xs,
            "y": ys,
            "estatistica": estat,
            "simbolo": simbolo,
            "criticos": crit,
            "regioes": [[lo if a is None else a, hi if b is None else b] for a, b in regioes],
        },
    }


def _resposta_intervalo(r: dict, conf: float, linhas: list) -> dict:
    tabela = [
        ("inferior", r["inf"]),
        ("superior", r["sup"]),
        ("centro", r["centro"]),
        ("margem de erro", r["margem"]),
        ("valor crítico", r["critico"]),
    ]
    if "gl" in r:
        tabela.append(("gl", r["gl"]))
    tabela += linhas
    c = conf / 100 if conf >= 1 else conf
    return {
        "tipo": "intervalo",
        "confianca": c,
        "linhas": [{"rotulo": a, "valor": _f(v)} for a, v in tabela],
        "intervalo": [float(r["inf"]), float(r["sup"]), float(r["centro"])],
    }


# ---------------------------------------------------------------- probabilidades


def probabilidade(pedido: dict) -> dict:
    nome = pedido.get("distribuicao", "normal")
    params = [float(str(p).replace(",", ".")) for p in pedido.get("params", [])]
    modo = pedido.get("modo", "menor")  # menor, maior, entre, inversa
    if nome in CONTINUAS:
        return _prob_continua(nome, params, modo, pedido)
    if nome in DISCRETAS:
        return _prob_discreta(nome, params, modo, pedido)
    raise ValueError(f"distribuição desconhecida: {nome}")


def _valor(pedido: dict, chave: str, rotulo: str) -> float:
    return _num(pedido, chave, rotulo)


def _prob_continua(nome: str, params: list[float], modo: str, pedido: dict) -> dict:
    d = CONTINUAS[nome]
    with mp.workdps(DPS):
        validar(nome, params)
        pm = [mp.mpf(p) for p in params]
        if modo == "inversa":
            p = _valor(pedido, "p", "p")
            x = float(inversa(d, p, *pm))
            a, b, prob = None, x, p
        else:
            a = _valor(pedido, "a", "a") if modo in ("maior", "entre") else None
            b = _valor(pedido, "b", "b") if modo in ("menor", "entre") else None
            if modo == "entre" and a > b:
                raise ValueError("use a ≤ b")
            if modo == "menor":
                prob = d.cdf(mp.mpf(b), *pm)
            elif modo == "maior":
                prob = d.sf(mp.mpf(a), *pm)
            else:
                prob = d.cdf(mp.mpf(b), *pm) - d.cdf(mp.mpf(a), *pm)
            x = None
        lo, hi = _faixa(d, pm)
    for v in (a, b):
        if v is not None:
            lo, hi = min(lo, v), max(hi, v)
    xs, ys = _curva(nome, params, lo, hi)
    return {
        "discreta": False,
        "probabilidade": float(prob),
        "x": x,
        "curva": {"x": xs, "y": ys},
        "regiao": [lo if a is None else a, hi if b is None else b],
    }


def _faixa(d, pm) -> tuple[float, float]:
    """Do quantil 0,0005 ao 0,9995, para o gráfico."""
    if d.nome == "uniforme":
        a, b = float(pm[0]), float(pm[1])
        m = (b - a) * 0.1
        return a - m, b + m
    lo = float(inversa(d, mp.mpf("0.0005"), *pm, digitos=8))
    hi = float(inversa(d, mp.mpf("0.9995"), *pm, digitos=8))
    if d.suporte[0] == 0:
        lo = 0.0
    return lo, hi


def _prob_discreta(nome: str, params: list[float], modo: str, pedido: dict) -> dict:
    d = DISCRETAS[nome]
    with mp.workdps(DPS):
        validar(nome, params)
        kmin, kmax = d.faixa(*params)
        if kmax - kmin > 2000:
            kmax = kmin + 2000
        if modo == "inversa":
            p = _valor(pedido, "p", "p")
            if not 0 < p < 1:
                raise ValueError("a probabilidade deve estar entre 0 e 1 (exclusive)")
            k = kmin
            while d.cdf(k, *params) < p:
                k += 1
                if k > 10**7:
                    raise ValueError("não consegui inverter a distribuição")
            a, b, prob, x = None, k, float(d.cdf(k, *params)), k
        else:
            a = _valor(pedido, "a", "a") if modo in ("maior", "entre") else None
            b = _valor(pedido, "b", "b") if modo in ("menor", "entre") else None
            if modo == "menor":
                prob = d.cdf(b, *params)
            elif modo == "maior":  # P(X ≥ a)
                prob = 1 - d.cdf(math.ceil(a) - 1, *params)
            else:
                if a > b:
                    raise ValueError("use a ≤ b")
                prob = d.cdf(b, *params) - d.cdf(math.ceil(a) - 1, *params)
            prob, x = float(prob), None
        for v in (a, b):
            if v is not None and kmin <= v <= kmin + 5000:
                kmax = max(kmax, int(math.floor(v)))
        ks = list(range(kmin, kmax + 1))
        pmf = [float(d.pmf(k, *params)) for k in ks]
    return {
        "discreta": True,
        "probabilidade": prob,
        "x": x,
        "barras": {"k": ks, "p": pmf},
        "regiao": [kmin - 0.5 if a is None else a, kmax + 0.5 if b is None else b],
    }
