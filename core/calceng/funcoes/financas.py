"""Finanças no catálogo: TVM, fluxo de caixa, taxas, juros simples, depreciação e tabelas
de amortização. Taxas em % (12 = 12 %). Sinais da HP: recebido +, pago −.
"""

from __future__ import annotations

import sympy as sp

from calceng import financas as fin
from calceng.lista import Lista
from calceng.registro import funcao

_s = sp.sympify


def tvm(descricao, formula, exemplo, **kw):
    return funcao("TVM", descricao, formula, exemplo=exemplo, **kw)


def fluxo(descricao, formula, exemplo, **kw):
    return funcao("Fluxo de caixa", descricao, formula, exemplo=exemplo, **kw)


def taxa(descricao, formula, exemplo, **kw):
    return funcao("Taxas de juros", descricao, formula, exemplo=exemplo, **kw)


def amort(descricao, formula, exemplo, **kw):
    return funcao("Amortização e depreciação", descricao, formula, exemplo=exemplo, **kw)


def _num(x, nome: str):
    x = _s(x)
    if not x.is_number:
        raise ValueError(f"{nome}: precisa de um valor numérico")
    if x.is_real is False:
        raise ValueError(f"{nome}: precisa de um valor real")
    return x


def _opcoes(ppy, cpy, inicio):
    ppy = _num(ppy, "P/YR")
    cpy = ppy if cpy is None else _num(cpy, "C/YR")
    return {"ppy": ppy, "cpy": cpy, "inicio": bool(_num(inicio, "início"))}


_EQ_TVM = "PV·(1+i)^N + PMT·(1+i·S)·((1+i)^N − 1)/i + FV = 0"
_SINT = "[P/YR=1], [C/YR=P/YR], [início=0]"


@tvm(
    "Valor futuro (FV). P/YR: pagamentos por ano; C/YR: capitalizações por ano; início=1 para "
    "pagamentos antecipados",
    _EQ_TVM,
    "tvmfv(12, 12, -1000, 0, 12)",
    sintaxe=f"tvmfv(N, I%YR, PV, PMT, {_SINT})",
)
def tvmfv(n, i, pv, pmt, ppy=1, cpy=None, inicio=0):
    return fin._limpar(
        fin.tvm_fv(
            _num(n, "N"),
            _num(i, "I%YR"),
            _num(pv, "PV"),
            _num(pmt, "PMT"),
            **_opcoes(ppy, cpy, inicio),
        )
    )


@tvm(
    "Valor presente (PV)",
    _EQ_TVM,
    "tvmpv(360, 9, -1500, 0, 12)",
    sintaxe=f"tvmpv(N, I%YR, PMT, FV, {_SINT})",
)
def tvmpv(n, i, pmt, fv, ppy=1, cpy=None, inicio=0):
    return fin._limpar(
        fin.tvm_pv(
            _num(n, "N"),
            _num(i, "I%YR"),
            _num(pmt, "PMT"),
            _num(fv, "FV"),
            **_opcoes(ppy, cpy, inicio),
        )
    )


@tvm(
    "Pagamento periódico (PMT): a prestação",
    _EQ_TVM,
    "tvmpmt(360, 9, 200000, 0, 12)",
    sintaxe=f"tvmpmt(N, I%YR, PV, FV, {_SINT})",
)
def tvmpmt(n, i, pv, fv, ppy=1, cpy=None, inicio=0):
    return fin._limpar(
        fin.tvm_pmt(
            _num(n, "N"),
            _num(i, "I%YR"),
            _num(pv, "PV"),
            _num(fv, "FV"),
            **_opcoes(ppy, cpy, inicio),
        )
    )


@tvm(
    "Número de pagamentos (N)",
    _EQ_TVM,
    "tvmn(12, 10000, -500, 0, 12)",
    sintaxe=f"tvmn(I%YR, PV, PMT, FV, {_SINT})",
)
def tvmn(i, pv, pmt, fv, ppy=1, cpy=None, inicio=0):
    return fin._limpar(
        fin.tvm_n(
            _num(i, "I%YR"),
            _num(pv, "PV"),
            _num(pmt, "PMT"),
            _num(fv, "FV"),
            **_opcoes(ppy, cpy, inicio),
        )
    )


@tvm(
    "Taxa de juros anual I%YR (numérica)",
    _EQ_TVM,
    "tvmi(36, 10000, -332.14, 0, 12)",
    sintaxe=f"tvmi(N, PV, PMT, FV, {_SINT})",
)
def tvmi(n, pv, pmt, fv, ppy=1, cpy=None, inicio=0):
    op = _opcoes(ppy, cpy, inicio)
    return sp.Float(
        fin.tvm_i(_num(n, "N"), _num(pv, "PV"), _num(pmt, "PMT"), _num(fv, "FV"), **op), 15
    )


# ---------------------------------------------------------------- fluxo de caixa


def _fluxos(cfs, freq=None) -> list:
    if isinstance(cfs, sp.MatrixBase) and 1 in cfs.shape:
        cfs = Lista(*cfs)
    if not isinstance(cfs, Lista) or len(cfs) == 0:
        raise ValueError("os fluxos vão numa lista, começando pelo fluxo 0: {-1000, 300, 400, 500}")
    valores = [_num(v, "fluxo") for v in cfs.args]
    f = None
    if freq is not None:
        if not isinstance(freq, Lista):
            raise ValueError("as repetições vão numa lista do mesmo tamanho dos fluxos")
        f = [_num(v, "repetição") for v in freq.args]
    return fin.expandir_fluxos(valores, f)


@fluxo(
    "Valor presente líquido (VPL/NPV) à taxa i % por período; o primeiro fluxo é em t = 0",
    "VPL = Σ CFt/(1 + i)^t",
    "npv(10, {-1000, 300, 400, 500})",
    sintaxe="npv(i, {CF0, CF1, …}, [repetições])",
)
def npv(i, cfs, freq=None):
    return fin._limpar(fin.vpl(_num(i, "i"), _fluxos(cfs, freq)))


@fluxo(
    "Taxa interna de retorno (TIR/IRR) em %; com várias trocas de sinal, devolve todas",
    "Σ CFt/(1 + TIR)^t = 0",
    "irr({-1000, 300, 400, 500})",
    sintaxe="irr({CF0, CF1, …}, [repetições])",
)
def irr(cfs, freq=None):
    taxas = fin.tir(_fluxos(cfs, freq))
    valores = [sp.Float(t, 15) for t in taxas]
    return valores[0] if len(valores) == 1 else Lista(*valores)


@fluxo(
    "TIR modificada (TIRM/MIRR) em %: negativos trazidos à taxa de financiamento, positivos "
    "levados à de reinvestimento",
    "TIRM = (VF(positivos)/|VP(negativos)|)^(1/n) − 1",
    "mirr({-1000, 300, 400, 500}, 10, 12)",
    sintaxe="mirr({CF0, …}, i_financiamento, i_reinvestimento)",
)
def mirr(cfs, financiamento, reinvestimento):
    return sp.Float(
        fin.tirm(_fluxos(cfs), _num(financiamento, "taxa"), _num(reinvestimento, "taxa")), 15
    )


@fluxo(
    "Payback simples: períodos até recuperar o investimento (com fração do período)",
    "menor t com Σ CF ≥ 0",
    "payback({-1000, 300, 400, 500})",
)
def payback(cfs):
    t = fin.payback(_fluxos(cfs))
    if t is None:
        raise ValueError("o investimento não se paga dentro do horizonte")
    return sp.Float(t, 15)


@fluxo(
    "Payback descontado à taxa i %",
    "menor t com Σ CFt/(1 + i)^t ≥ 0",
    "dpayback({-1000, 400, 500, 600}, 10)",
)
def dpayback(cfs, i):
    t = fin.payback(_fluxos(cfs), _num(i, "i"))
    if t is None:
        raise ValueError("o investimento não se paga dentro do horizonte, com essa taxa")
    return sp.Float(t, 15)


@fluxo(
    "Índice de lucratividade: VP das entradas futuras / investimento inicial",
    "IL = VP(CF1…CFn)/|CF0|",
    "profindex(10, {-1000, 300, 400, 500})",
)
def profindex(i, cfs):
    return fin._limpar(fin.indice_lucratividade(_num(i, "i"), _fluxos(cfs)))


# ---------------------------------------------------------------- taxas


@taxa(
    "Taxa efetiva (%) de uma nominal com m capitalizações no período (EFF%)",
    "(1 + j/m)^m − 1",
    "effrate(12, 12)",
)
def effrate(j, m):
    return fin._limpar(fin.efetiva(_num(j, "taxa nominal"), _num(m, "m")))


@taxa(
    "Taxa nominal (%) com m capitalizações equivalente à efetiva (NOM%)",
    "m·((1 + i)^(1/m) − 1)",
    "nomrate(12.6825, 12)",
)
def nomrate(i, m):
    return fin._limpar(fin.nominal(_num(i, "taxa efetiva"), _num(m, "m")))


@taxa(
    "Taxa equivalente (compostos): de um período de duração 'de' para 'para' (mesma unidade). "
    "12 % a.a. ao mês: eqrate(12, 12, 1)",
    "(1 + i)^(para/de) − 1",
    "eqrate(12, 12, 1)",
)
def eqrate(i, de, para):
    return fin._limpar(fin.equivalente(_num(i, "taxa"), _num(de, "de"), _num(para, "para")))


@taxa("Taxa real descontada a inflação (Fisher)", "(1 + i)/(1 + π) − 1", "realrate(13.75, 4.5)")
def realrate(i, inflacao):
    return fin._limpar(fin.real(_num(i, "taxa"), _num(inflacao, "inflação")))


@taxa("Taxa contínua → efetiva no mesmo período", "e^r − 1", "cont2eff(10)")
def cont2eff(r):
    return fin._limpar(fin.continua_para_efetiva(_num(r, "taxa")))


@taxa("Taxa efetiva → contínua no mesmo período", "ln(1 + i)", "eff2cont(10)")
def eff2cont(i):
    return fin._limpar(fin.efetiva_para_continua(_num(i, "taxa")))


@taxa("Montante a juros simples", "M = C·(1 + i·n)", "simplefv(1000, 2, 6)")
def simplefv(c, i, n):
    return _num(c, "capital") * (1 + _num(i, "taxa") / 100 * _num(n, "n"))


@taxa(
    "Valor atual pelo desconto comercial (por fora) de um título de valor nominal N",
    "A = N·(1 − d·n)",
    "comdisc(5000, 3, 4)",
)
def comdisc(nominal_, d, n):
    a = _num(nominal_, "valor nominal") * (1 - _num(d, "taxa") / 100 * _num(n, "n"))
    if a.is_number and a < 0:
        raise ValueError("desconto maior que o título: reduza a taxa ou o prazo")
    return a


@taxa(
    "Valor atual pelo desconto racional (por dentro, juros simples)",
    "A = N/(1 + i·n)",
    "ratdisc(5000, 3, 4)",
)
def ratdisc(nominal_, i, n):
    return fin._limpar(_num(nominal_, "valor nominal") / (1 + _num(i, "taxa") / 100 * _num(n, "n")))


# ---------------------------------------------------------------- depreciação e amortização


@amort("Depreciação linear em um ano", "(custo − residual)/vida", "deprsl(10000, 1000, 5, 1)")
def deprsl(custo, residual, vida, ano):
    return fin.depreciacao_linear(*[_num(v, "valor") for v in (custo, residual, vida, ano)])


@amort(
    "Depreciação pela soma dos dígitos dos anos (SOYD) em um ano",
    "(custo − residual)·(vida − ano + 1)/(vida·(vida + 1)/2)",
    "deprsoyd(10000, 1000, 5, 1)",
)
def deprsoyd(custo, residual, vida, ano):
    return fin.depreciacao_soma_digitos(*[_num(v, "valor") for v in (custo, residual, vida, ano)])


@amort(
    "Depreciação por saldo decrescente em um ano (fator 200 = dupla, como a HP)",
    "valor contábil·fator/(100·vida), sem passar do residual",
    "deprdb(10000, 1000, 5, 1)",
    sintaxe="deprdb(custo, residual, vida, ano, [fator=200])",
)
def deprdb(custo, residual, vida, ano, fator=200):
    return fin._limpar(
        fin.depreciacao_saldo(*[_num(v, "valor") for v in (custo, residual, vida, ano, fator)])
    )


def _tabela(sistema: str, pv, i, n):
    linhas = fin.tabela_amortizacao(sistema, _num(pv, "valor"), _num(i, "taxa"), _num(n, "n"))
    return sp.Matrix(
        [[sp.Integer(r[0])] + [sp.Float(sp.N(v, 20), 15) for v in r[1:]] for r in linhas]
    )


_COLUNAS = "Cada linha: [k, prestação, juros, amortização, saldo]"


@amort(
    f"Tabela Price (prestações iguais). {_COLUNAS}",
    "PMT = PV·i/(1 − (1 + i)^−n)",
    "price(1000, 2, 4)",
    sintaxe="price(PV, i, n)",
)
def price(pv, i, n):
    return _tabela("price", pv, i, n)


@amort(
    f"Tabela SAC (amortizações iguais). {_COLUNAS}",
    "A = PV/n; juros = saldo·i",
    "sac(1000, 2, 4)",
    sintaxe="sac(PV, i, n)",
)
def sac(pv, i, n):
    return _tabela("sac", pv, i, n)


@amort(
    f"Tabela SAM (média entre Price e SAC). {_COLUNAS}",
    "prestação = (Price + SAC)/2",
    "sam(1000, 2, 4)",
    sintaxe="sam(PV, i, n)",
)
def sam(pv, i, n):
    return _tabela("sam", pv, i, n)
