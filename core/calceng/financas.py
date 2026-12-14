"""Matemática financeira: TVM (valor do dinheiro no tempo), fluxo de caixa (VPL, TIR, TIRM,
payback), taxas de juros, juros simples e descontos, depreciação e sistemas de amortização.

As funções aceitam números do SymPy (contas exatas, para o catálogo) ou float (painel).
Taxas são sempre em % (como na HP): 12 significa 12 %.

Convenção de sinais da HP: dinheiro recebido é positivo e dinheiro pago é negativo. A
equação do TVM, com i a taxa por período de pagamento e S = 1 com pagamento no início:

    PV·(1 + i)^N + PMT·(1 + i·S)·[(1 + i)^N − 1]/i + FV = 0
"""

from __future__ import annotations

import math
import re

import mpmath as mp
import numpy as np
import sympy as sp

from calceng.sessao import Sessao

# ---------------------------------------------------------------- utilidades genéricas


def _simb(*v) -> bool:
    return any(isinstance(x, sp.Basic) for x in v)


def _ln(x):
    return sp.log(x) if isinstance(x, sp.Basic) else math.log(x)


def _exp(x):
    return sp.exp(x) if isinstance(x, sp.Basic) else math.exp(x)


def _f(x) -> float:
    return float(sp.N(x, 20)) if isinstance(x, sp.Basic) else float(x)


def _zero(x) -> bool:
    return _f(x) == 0


def _limpar(x):
    """Resultado para o catálogo: exato se curto (1120, 31250/7), senão decimal de 15
    dígitos (frações com dezenas de algarismos não ajudam ninguém a ler dinheiro)."""
    if not isinstance(x, sp.Basic):
        return x
    if x.free_symbols:
        return sp.simplify(x)
    if x.is_Rational and len(str(x)) <= 16:
        return x
    v = sp.N(x, 20)
    if v.is_real is False:
        raise ValueError("o resultado não é real: confira os valores")
    return sp.Float(v, 15)


# ---------------------------------------------------------------- TVM


def taxa_periodo(i_ano, ppy=1, cpy=None):
    """Taxa por período de pagamento a partir de I%YR, P/YR e C/YR (fração, não %)."""
    cpy = ppy if cpy is None else cpy
    if _f(ppy) <= 0 or _f(cpy) <= 0:
        raise ValueError("P/YR e C/YR devem ser positivos")
    j = i_ano / 100
    if _f(cpy) == _f(ppy):
        return j / ppy
    if _f(1 + j / cpy) <= 0:
        raise ValueError("taxa abaixo de −100 % por período de capitalização")
    return (1 + j / cpy) ** (sp.Rational(1) * cpy / ppy if _simb(cpy, ppy) else cpy / ppy) - 1


def taxa_anual(i, ppy=1, cpy=None):
    """Inverso de taxa_periodo: I%YR a partir da taxa por período de pagamento."""
    cpy = ppy if cpy is None else cpy
    if _f(cpy) == _f(ppy):
        return i * ppy * 100
    return cpy * ((1 + i) ** (ppy / cpy) - 1) * 100


_SEM_N = "não há N positivo que satisfaça esses valores: confira os sinais (recebido +, pago −)"


def _fatores(n, i, inicio):
    """(A, B) com PV·A + PMT·B + FV = 0."""
    if _zero(i):
        return 1, n
    a = (1 + i) ** n
    return a, (1 + i * (1 if inicio else 0)) * (a - 1) / i


def tvm_fv(n, i_ano, pv, pmt, ppy=1, cpy=None, inicio=False):
    a, b = _fatores(n, taxa_periodo(i_ano, ppy, cpy), inicio)
    return -(pv * a + pmt * b)


def tvm_pv(n, i_ano, pmt, fv, ppy=1, cpy=None, inicio=False):
    a, b = _fatores(n, taxa_periodo(i_ano, ppy, cpy), inicio)
    return -(pmt * b + fv) / a


def tvm_pmt(n, i_ano, pv, fv, ppy=1, cpy=None, inicio=False):
    if _zero(n):
        raise ValueError("com N = 0 não há pagamentos")
    a, b = _fatores(n, taxa_periodo(i_ano, ppy, cpy), inicio)
    return -(pv * a + fv) / b


def tvm_n(i_ano, pv, pmt, fv, ppy=1, cpy=None, inicio=False):
    i = taxa_periodo(i_ano, ppy, cpy)
    if _zero(i):
        if _zero(pmt):
            raise ValueError("com taxa zero e PMT = 0 não há como achar N")
        n = -(pv + fv) / pmt
        if _f(n) <= 0:
            raise ValueError(_SEM_N)
        return n
    k = pmt * (1 + i * (1 if inicio else 0)) / i
    num, den = k - fv, k + pv
    if _zero(den) or _f(num) / _f(den) <= 0:
        raise ValueError(
            "não há N que satisfaça esses valores: confira os sinais (recebido +, pago −)"
        )
    n = _ln(num / den) / _ln(1 + i)
    if _f(n) <= 0:
        raise ValueError(_SEM_N)
    return n


def tvm_i(n, pv, pmt, fv, ppy=1, cpy=None, inicio=False):
    """I%YR (numérico): procura a taxa por período com mudança de sinal e refina."""
    n, pv, pmt, fv = (_f(v) for v in (n, pv, pmt, fv))
    if n <= 0:
        raise ValueError("N deve ser positivo")
    s = 1 if inicio else 0

    def f(i):
        if abs(i) < mp.mpf(10) ** -18:
            return pv + pmt * n + fv
        a = (1 + i) ** n
        return pv * a + pmt * (1 + i * s) * (a - 1) / i + fv

    with mp.workdps(30):
        grade = [mp.mpf(-0.999999)] + [mp.mpf(x) for x in np.concatenate(
            [-np.logspace(-0.0001, -8, 80), [0], np.logspace(-8, 2, 160)]
        )]  # fmt: skip
        valores = []
        for x in grade:
            try:
                valores.append((x, f(x)))
            except (ZeroDivisionError, OverflowError, ValueError):
                pass
        raizes = []
        for (x0, f0), (x1, f1) in zip(valores, valores[1:], strict=False):
            if f0 == 0:
                raizes.append(x0)
            elif f0 * f1 < 0:
                raizes.append(mp.findroot(f, (x0, x1), solver="anderson"))
        if not raizes:
            raise ValueError(
                "não há taxa que satisfaça esses valores: confira os sinais (recebido +, pago −)"
            )
        i = min(raizes, key=lambda r: abs(r))  # a mais próxima de zero (a usual)
        return float(taxa_anual(i, _f(ppy), _f(cpy if cpy is not None else ppy)))


# ---------------------------------------------------------------- fluxo de caixa


def expandir_fluxos(fluxos: list, freq: list | None = None) -> list:
    if freq is None:
        return list(fluxos)
    if len(freq) != len(fluxos):
        raise ValueError("a lista de repetições deve ter o mesmo tamanho dos fluxos")
    saida = []
    for cf, k in zip(fluxos, freq, strict=True):
        kf = _f(k)
        if kf < 0 or kf != int(kf):
            raise ValueError("as repetições devem ser inteiros ≥ 0")
        saida += [cf] * int(kf)
    if len(saida) > 10_000:
        raise ValueError("no máximo 10 000 períodos")
    return saida


def vpl(i_pct, fluxos: list):
    """Valor presente líquido com o fluxo 0 em t = 0."""
    if not fluxos:
        raise ValueError("informe os fluxos de caixa")
    if _f(i_pct) <= -100:
        raise ValueError("a taxa deve ser maior que −100 %")
    v = 1 / (1 + i_pct / 100)
    return sum((cf * v**t for t, cf in enumerate(fluxos)), 0 * fluxos[0])


def tir(fluxos: list) -> list[float]:
    """Todas as TIRs reais (em %), pelas raízes do polinômio em v = 1/(1 + i)."""
    cf = [_f(c) for c in fluxos]
    while cf and cf[-1] == 0:
        cf.pop()
    if len(cf) < 2:
        raise ValueError("a TIR precisa de pelo menos dois fluxos")
    if not (any(c > 0 for c in cf) and any(c < 0 for c in cf)):
        raise ValueError("a TIR só existe com fluxos de sinais opostos (entradas e saídas)")
    if len(cf) > 1001:
        raise ValueError("a TIR aceita até 1000 períodos")
    inicio = next(k for k, c in enumerate(cf) if c != 0)
    raizes = np.roots(cf[::-1][: len(cf) - inicio])  # Σ cf_t·v^t, maior grau primeiro
    taxas = []
    with mp.workdps(30):
        for r in raizes:
            if abs(r.imag) > 1e-7 * max(1, abs(r)) or r.real <= 0:
                continue

            def g(v):
                return sum(c * v**t for t, c in enumerate(cf))

            try:
                v = mp.findroot(g, mp.mpf(r.real))
            except (ValueError, ZeroDivisionError):
                v = mp.mpf(r.real)
            if v > 0:
                taxas.append(float((1 / v - 1) * 100))
    taxas = sorted({round(t, 10) for t in taxas})
    if not taxas:
        raise ValueError("esses fluxos não têm TIR real")
    return taxas


def tirm(fluxos: list, taxa_financiamento, taxa_reinvestimento) -> float:
    cf = [_f(c) for c in fluxos]
    n = len(cf) - 1
    if n < 1:
        raise ValueError("a TIRM precisa de pelo menos dois fluxos")
    f, r = _f(taxa_financiamento) / 100, _f(taxa_reinvestimento) / 100
    vp_neg = sum(c / (1 + f) ** t for t, c in enumerate(cf) if c < 0)
    vf_pos = sum(c * (1 + r) ** (n - t) for t, c in enumerate(cf) if c > 0)
    if vp_neg == 0 or vf_pos == 0:
        raise ValueError("a TIRM precisa de fluxos negativos e positivos")
    return ((vf_pos / -vp_neg) ** (1 / n) - 1) * 100


def payback(fluxos: list, i_pct=None) -> float | None:
    """Períodos até recuperar o investimento (fração por interpolação no período).
    Com taxa: payback descontado. None se não se paga."""
    cf = [_f(c) for c in fluxos]
    if i_pct is not None:
        v = 1 / (1 + _f(i_pct) / 100)
        cf = [c * v**t for t, c in enumerate(cf)]
    acumulado = 0.0
    for t, c in enumerate(cf):
        anterior = acumulado
        acumulado += c
        if t > 0 and anterior < 0 <= acumulado:
            return t - 1 + (-anterior / c)
    return None


def indice_lucratividade(i_pct, fluxos: list):
    cf0 = fluxos[0]
    if _f(cf0) >= 0:
        raise ValueError(
            "o índice de lucratividade supõe um investimento inicial (fluxo 0 negativo)"
        )
    return (vpl(i_pct, fluxos) - cf0) / -cf0


# ---------------------------------------------------------------- taxas


def _capitalizacoes(m) -> None:
    if _f(m) <= 0:
        raise ValueError("o número de capitalizações deve ser positivo")


def efetiva(nominal_pct, m):
    """Taxa efetiva (%) de uma nominal com m capitalizações no período (HP: EFF%)."""
    _capitalizacoes(m)
    return ((1 + nominal_pct / 100 / m) ** m - 1) * 100


def nominal(efetiva_pct, m):
    """Taxa nominal (%) com m capitalizações que equivale à efetiva (HP: NOM%)."""
    _capitalizacoes(m)
    e = efetiva_pct / 100
    if _f(e) <= -1:
        raise ValueError("a taxa efetiva deve ser maior que −100 %")
    raiz = (1 + e) ** (sp.Rational(1) / m if _simb(m, e) else 1 / m)
    return m * (raiz - 1) * 100


def equivalente(i_pct, de, para):
    """Taxa equivalente (juros compostos) de um período de duração `de` para `para`
    (mesma unidade: dias, meses…). Ex.: 12 % a.a. → ao mês: equivalente(12, 12, 1)."""
    if _f(de) <= 0 or _f(para) <= 0:
        raise ValueError("as durações dos períodos devem ser positivas")
    expoente = sp.Rational(1) * para / de if _simb(para, de) else para / de
    return ((1 + i_pct / 100) ** expoente - 1) * 100


def real(nominal_pct, inflacao_pct):
    """Taxa real pela equação de Fisher: (1 + i) = (1 + r)(1 + π)."""
    if _f(inflacao_pct) <= -100:
        raise ValueError("a inflação deve ser maior que −100 %")
    return ((1 + nominal_pct / 100) / (1 + inflacao_pct / 100) - 1) * 100


def continua_para_efetiva(r_pct):
    return (_exp(r_pct / 100) - 1) * 100


def efetiva_para_continua(e_pct):
    return _ln(1 + e_pct / 100) * 100


# ---------------------------------------------------------------- depreciação


def _vida(custo, residual, vida, ano):
    if _f(vida) <= 0:
        raise ValueError("a vida útil deve ser positiva")
    if not 1 <= _f(ano) <= _f(vida) or _f(ano) != int(_f(ano)):
        raise ValueError("o ano deve ser inteiro entre 1 e a vida útil")
    if _f(residual) > _f(custo):
        raise ValueError("o valor residual não pode passar do custo")


def depreciacao_linear(custo, residual, vida, ano):
    _vida(custo, residual, vida, ano)
    return (custo - residual) / vida


def depreciacao_soma_digitos(custo, residual, vida, ano):
    _vida(custo, residual, vida, ano)
    return (custo - residual) * (vida - ano + 1) / (vida * (vida + 1) / 2)


def depreciacao_saldo(custo, residual, vida, ano, fator=200):
    """Saldo decrescente (HP DB): taxa = fator/(100·vida), sem passar do residual."""
    _vida(custo, residual, vida, ano)
    taxa = fator / (100 * vida)
    livro = custo
    dep = 0 * custo
    for _ in range(int(_f(ano))):
        dep = livro * taxa
        if _f(livro - dep) < _f(residual):
            dep = livro - residual if _f(livro) > _f(residual) else 0 * custo
        livro = livro - dep
    return dep


# ---------------------------------------------------------------- amortização

SISTEMAS = {
    "price": "Price (prestações iguais)",
    "sac": "SAC (amortizações iguais)",
    "sam": "SAM (média entre Price e SAC)",
    "americano": "Americano (só juros; o principal no fim)",
}


def tabela_amortizacao(sistema: str, pv, i_pct, n, carencia: int = 0) -> list[list]:
    """Linhas [k, prestação, juros, amortização, saldo]; k = 0 é a contratação.

    Carência: nos primeiros períodos paga-se só o juro e o saldo não muda.
    """
    if sistema not in SISTEMAS:
        raise ValueError(f"sistema desconhecido: {sistema}")
    nf = _f(n)
    if nf < 1 or nf != int(nf) or nf > 1200:
        raise ValueError("o número de prestações deve ser inteiro entre 1 e 1200")
    n = int(nf)
    if _f(pv) <= 0:
        raise ValueError("o valor financiado deve ser positivo")
    if carencia < 0 or carencia > 600:
        raise ValueError("carência entre 0 e 600 períodos")
    i = i_pct / 100
    if _f(i) < 0:
        raise ValueError("a taxa não pode ser negativa")
    linhas = [[0, 0 * pv, 0 * pv, 0 * pv, pv]]
    saldo = pv
    for k in range(1, carencia + 1):
        juros = saldo * i
        linhas.append([k, juros, juros, 0 * pv, saldo])
    pmt_price = pv * i / (1 - (1 + i) ** (-n)) if _f(i) else pv / n
    amort_sac = pv / n
    for k in range(1, n + 1):
        juros = saldo * i
        if sistema == "price":
            prestacao = pmt_price
            amort = prestacao - juros
        elif sistema == "sac":
            amort = amort_sac
            prestacao = amort + juros
        elif sistema == "sam":
            p_sac = amort_sac + juros
            prestacao = (pmt_price + p_sac) / 2
            amort = prestacao - juros
        else:  # americano
            amort = pv if k == n else 0 * pv
            prestacao = juros + amort
        saldo = saldo - amort
        if k == n:  # elimina o resíduo de arredondamento
            amort, saldo = amort + saldo, 0 * pv
            prestacao = juros + amort
        linhas.append([carencia + k, prestacao, juros, amort, saldo])
    return linhas


# ================================================================ painel

_RE_NUM = re.compile(r"[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?")


def numero(
    texto, rotulo: str, sessao: Sessao | None = None, opcional: bool = False
) -> float | None:
    """Número digitado (aceita vírgula decimal) ou expressão da calculadora (30*12, R…)."""
    t = str(texto if texto is not None else "").strip()
    if not t:
        if opcional:
            return None
        raise ValueError(f"preencha {rotulo}")
    t2 = t.replace(" ", "")
    if re.fullmatch(r"[+-]?\d+,\d+", t2):
        t2 = t2.replace(",", ".")
    if _RE_NUM.fullmatch(t2):
        return float(t2)
    from calceng.motor import Opcoes, avaliar

    s = sessao if sessao is not None else Sessao()
    ans = s.ans
    try:
        r = avaliar(t, Opcoes(modo="home"), s)
        valor = s.ans
    finally:
        s.ans = ans
    if not r.ok:
        raise ValueError(f"{rotulo}: {r.erro}")
    try:
        v = complex(sp.N(valor))
    except TypeError as exc:
        raise ValueError(f"{rotulo}: precisa ser um número") from exc
    if v.imag:
        raise ValueError(f"{rotulo}: precisa ser um número real")
    return v.real


TVM_VARS = ("n", "i", "pv", "pmt", "fv")


def tvm(pedido: dict, sessao: Sessao | None = None) -> dict:
    alvo = pedido.get("resolver", "fv")
    if alvo not in TVM_VARS:
        raise ValueError(f"variável desconhecida: {alvo}")
    rotulos = {"n": "N", "i": "I%YR", "pv": "PV", "pmt": "PMT", "fv": "FV"}
    v = {k: numero(pedido.get(k), rotulos[k], sessao) for k in TVM_VARS if k != alvo}
    ppy = numero(pedido.get("ppy", 1), "P/YR", sessao)
    cpy = numero(pedido.get("cpy") or ppy, "C/YR", sessao)
    inicio = bool(pedido.get("inicio", False))
    kw = {"ppy": ppy, "cpy": cpy, "inicio": inicio}
    if alvo == "fv":
        v["fv"] = tvm_fv(v["n"], v["i"], v["pv"], v["pmt"], **kw)
    elif alvo == "pv":
        v["pv"] = tvm_pv(v["n"], v["i"], v["pmt"], v["fv"], **kw)
    elif alvo == "pmt":
        v["pmt"] = tvm_pmt(v["n"], v["i"], v["pv"], v["fv"], **kw)
    elif alvo == "n":
        v["n"] = tvm_n(v["i"], v["pv"], v["pmt"], v["fv"], **kw)
    else:
        v["i"] = tvm_i(v["n"], v["pv"], v["pmt"], v["fv"], **kw)
    for k in TVM_VARS:
        if not math.isfinite(v[k]):
            raise ValueError("o resultado não é finito: confira os valores")

    # saldo ao fim de cada período e o diagrama de fluxo de caixa (até 600 períodos)
    i = taxa_periodo(v["i"], ppy, cpy)
    nint = math.ceil(v["n"] - 1e-9)
    saldos, fluxos = [v["pv"]], []
    if nint <= 600:
        saldo = v["pv"]
        for _ in range(nint):
            if inicio:
                saldo = (saldo + v["pmt"]) * (1 + i)
            else:
                saldo = saldo * (1 + i) + v["pmt"]
            saldos.append(saldo)
        fluxos = [v["pv"] + (v["pmt"] if inicio else 0)]
        fluxos += [v["pmt"]] * (nint - 1 if inicio else nint)
        if inicio:
            fluxos.append(0.0)
        fluxos[-1] += v["fv"]
    total_pmt = v["pmt"] * v["n"]
    return {
        "valores": v,
        "resolvido": alvo,
        "taxa_periodo": i * 100,
        "taxa_efetiva_anual": ((1 + i) ** ppy - 1) * 100,
        "total_pagamentos": total_pmt,
        "juros_totais": -(v["pv"] + total_pmt + v["fv"]),
        "saldos": saldos,
        "fluxos": fluxos,
    }


def amortizacao(pedido: dict, sessao: Sessao | None = None) -> dict:
    sistema = pedido.get("sistema", "price")
    pv = numero(pedido.get("pv"), "valor financiado", sessao)
    i_pct = numero(pedido.get("i"), "taxa por período", sessao)
    n = numero(pedido.get("n"), "número de prestações", sessao)
    carencia = numero(pedido.get("carencia") or 0, "carência", sessao)
    if carencia != int(carencia):
        raise ValueError("a carência deve ser inteira")
    linhas = tabela_amortizacao(sistema, pv, i_pct, n, int(carencia))
    corpo = linhas[1:]
    return {
        "sistema": sistema,
        "nome": SISTEMAS[sistema],
        "linhas": linhas,
        "totais": {
            "prestacoes": sum(r[1] for r in corpo),
            "juros": sum(r[2] for r in corpo),
            "amortizacao": sum(r[3] for r in corpo),
        },
    }


def fluxo_caixa(pedido: dict, sessao: Sessao | None = None) -> dict:
    from calceng.estatistica import ler_dados

    fluxos = ler_dados(pedido.get("fluxos", ""), sessao, "fluxos")
    freq_txt = (pedido.get("repeticoes") or "").strip()
    freq = ler_dados(freq_txt, sessao, "repetições") if freq_txt else None
    cf = expandir_fluxos(fluxos, freq)
    taxa = numero(pedido.get("taxa"), "taxa mínima de atratividade", sessao)
    reinv = numero(pedido.get("reinvestimento"), "taxa de reinvestimento", sessao, opcional=True)
    if reinv is None:
        reinv = taxa
    resultado = {"n": len(cf) - 1, "fluxos": cf, "taxa": taxa, "vpl": vpl(taxa, cf)}
    avisos = []
    try:
        resultado["tir"] = tir(cf)
        if len(resultado["tir"]) > 1:
            avisos.append("mais de uma TIR: com várias trocas de sinal, prefira o VPL ou a TIRM")
    except ValueError as exc:
        resultado["tir"] = []
        avisos.append(str(exc))
    try:
        resultado["tirm"] = tirm(cf, taxa, reinv)
    except ValueError:
        resultado["tirm"] = None
    resultado["payback"] = payback(cf)
    resultado["payback_descontado"] = payback(cf, taxa)
    try:
        resultado["il"] = indice_lucratividade(taxa, cf)
    except ValueError:
        resultado["il"] = None
    # perfil do VPL: de −50 % (ou menos) até além da maior TIR
    alto = max([taxa * 2, 30.0] + [t * 1.5 for t in resultado["tir"] if t > 0])
    baixo = min([0.0] + [t * 1.5 for t in resultado["tir"] if t < 0])
    baixo = max(baixo, -90.0)
    taxas = np.linspace(baixo, alto, 241).tolist()
    perfil = []
    for t in taxas:
        try:
            valor = vpl(t, cf)
            perfil.append(valor if math.isfinite(valor) and abs(valor) < 1e300 else None)
        except (OverflowError, ZeroDivisionError):
            perfil.append(None)
    resultado["perfil"] = {"taxa": taxas, "vpl": perfil}
    acumulado, desc, a, d = [], [], 0.0, 0.0
    for t, c in enumerate(cf):
        a += c
        d += c / (1 + taxa / 100) ** t
        acumulado.append(a)
        desc.append(d)
    resultado["acumulado"] = acumulado
    resultado["acumulado_descontado"] = desc
    resultado["avisos"] = avisos
    return resultado


PERIODOS = {  # duração em dias (ano comercial de 360 dias)
    "dia": ("ao dia", 1),
    "mes": ("ao mês", 30),
    "bimestre": ("ao bimestre", 60),
    "trimestre": ("ao trimestre", 90),
    "semestre": ("ao semestre", 180),
    "ano": ("ao ano", 360),
}


def taxas(pedido: dict, sessao: Sessao | None = None) -> dict:
    """Converte uma taxa (efetiva, nominal ou contínua) para todos os períodos usuais."""
    valor = numero(pedido.get("taxa"), "taxa", sessao)
    tipo = pedido.get("tipo", "efetiva")
    periodo = pedido.get("periodo", "ano")
    capitalizacao = pedido.get("capitalizacao", "mes")
    if periodo not in PERIODOS or capitalizacao not in PERIODOS:
        raise ValueError("período desconhecido")
    dias = PERIODOS[periodo][1]
    # taxa efetiva num período-base (em dias); cada conversão é uma única potência
    if tipo == "efetiva":
        base, ef = dias, valor
    elif tipo == "nominal":
        dc = PERIODOS[capitalizacao][1]
        if dc > dias:
            raise ValueError("a capitalização não pode ser mais longa que o período da taxa")
        base, ef = dc, valor * dc / dias  # taxa proporcional por período de capitalização
    elif tipo == "continua":
        base, ef = dias, continua_para_efetiva(valor)
    else:
        raise ValueError(f"tipo de taxa desconhecido: {tipo}")
    if ef <= -100:
        raise ValueError("taxa abaixo de −100 %")
    efetivas = [
        {"periodo": chave, "rotulo": rot, "taxa": equivalente(ef, base, d)}
        for chave, (rot, d) in PERIODOS.items()
    ]
    anual = equivalente(ef, base, 360)
    extras = [
        ("Nominal ao ano, capitalizada mensalmente", nominal(anual, 12)),
        ("Nominal ao ano, capitalizada diariamente", nominal(anual, 360)),
        ("Contínua ao ano", efetiva_para_continua(anual)),
    ]
    inflacao = numero(pedido.get("inflacao"), "inflação", sessao, opcional=True)
    if inflacao is not None:
        extras.append(("Real ao ano (descontada a inflação anual)", real(anual, inflacao)))
    return {"efetivas": efetivas, "outras": [{"rotulo": r, "taxa": t} for r, t in extras]}
