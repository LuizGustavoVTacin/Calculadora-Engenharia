"""F7 — Finanças: TVM, fluxo de caixa, taxas, juros simples, depreciação e amortização.

Valores de referência: financiamento de 200 000 em 360 meses a 9 % a.a. (PMT = 1 609,25),
12 % a.a. capitalizados mensalmente (efetiva 12,6825 %), e propriedades: ida e volta do
TVM, VPL nulo na TIR, soma das depreciações igual ao depreciável.
"""

import json
import math

import pytest
import sympy as sp

from calceng import api
from calceng import financas as fin
from calceng.motor import Opcoes, avaliar
from calceng.sessao import Sessao


def num(expr: str) -> float:
    r = avaliar(expr, Opcoes())
    assert r.ok, f"{expr}: {r.erro}"
    return float(r.aproximado)


def cas(expr: str):
    s = Sessao()
    r = avaliar(expr, Opcoes(), s)
    assert r.ok, f"{expr}: {r.erro}"
    return s.ans


def erro(expr: str) -> str:
    r = avaliar(expr, Opcoes())
    assert not r.ok, f"{expr} deveria falhar"
    return r.erro


# ---------------------------------------------------------------- TVM


def test_financiamento_imobiliario():
    assert num("tvmpmt(360, 9, 200000, 0, 12)") == pytest.approx(-1609.2452339, abs=1e-6)
    assert num("tvmpv(360, 9, -1609.2452339, 0, 12)") == pytest.approx(200000, abs=1e-3)
    assert num("tvmn(9, 200000, -1609.2452339, 0, 12)") == pytest.approx(360, abs=1e-6)
    assert num("tvmi(360, 200000, -1609.2452339, 0, 12)") == pytest.approx(9, abs=1e-8)
    assert num("tvmfv(360, 9, 200000, -1609.2452339, 12)") == pytest.approx(0, abs=1e-3)


def test_tvm_poupanca_e_capitalizacao():
    # 1000 aplicados por 12 meses a 12 % a.a. capitalizados mensalmente
    assert num("tvmfv(12, 12, -1000, 0, 12)") == pytest.approx(1000 * 1.01**12)
    # capitalização diária (C/YR = 365) com pagamentos mensais
    assert num("tvmfv(12, 12, -1000, 0, 12, 365)") == pytest.approx(1000 * (1 + 0.12 / 365) ** 365)
    # taxa zero: soma simples
    assert cas("tvmfv(10, 0, -100, -10)") == 200
    # exato quando a resposta é curta
    assert cas("tvmfv(1, 10, -1000, 0)") == 1100


def test_tvm_pagamento_antecipado():
    # antecipado = postecipado/(1 + i)
    post = num("tvmpmt(10, 10, -1000, 0)")
    ante = num("tvmpmt(10, 10, -1000, 0, 1, 1, 1)")
    assert ante == pytest.approx(post / 1.1)
    assert num("tvmpv(10, 10, 147.95035898, 0, 1, 1, 1)") == pytest.approx(-1000, abs=1e-5)


def test_tvm_sem_solucao():
    assert "sinais" in erro("tvmn(12, 10000, 500, 0, 12)")
    assert "sinais" in erro("tvmi(12, 1000, 100, 1000)")
    assert "valor numérico" in erro("tvmfv(n, 12, -1000, 0)")


# ---------------------------------------------------------------- fluxo de caixa


def test_vpl_tir_e_tirm():
    assert cas("npv(10, {-1000, 300, 400, 500})") == sp.Rational(-28000, 1331)
    t = num("irr({-1000, 300, 400, 500})")
    assert t == pytest.approx(8.8963394693, abs=1e-9)
    assert fin.vpl(t, [-1000, 300, 400, 500]) == pytest.approx(0, abs=1e-8)
    # duas TIRs: (1 + i)² − 2,3(1 + i) + 1,32 = 0 → 10 % e 20 %
    assert [float(v) for v in cas("irr({-100, 230, -132})").args] == pytest.approx([10, 20])
    # repetições: 12 fluxos de 100
    assert num("irr({-1000, 100}, {1, 12})") == num(
        "irr({-1000, 100, 100, 100, 100, 100, 100, 100, 100, 100, 100, 100, 100})"
    )
    vf = 300 * 1.12**2 + 400 * 1.12 + 500
    assert num("mirr({-1000, 300, 400, 500}, 10, 12)") == pytest.approx(
        ((vf / 1000) ** (1 / 3) - 1) * 100
    )
    assert "sinais opostos" in erro("irr({100, 200})")


def test_payback_e_indice():
    assert num("payback({-1000, 300, 400, 500})") == pytest.approx(2.6)
    d = [-1000, 400 / 1.1, 500 / 1.21, 600 / 1.331]
    falta = -(d[0] + d[1] + d[2])
    assert num("dpayback({-1000, 400, 500, 600}, 10)") == pytest.approx(2 + falta / d[3])
    assert "não se paga" in erro("dpayback({-1000, 300, 400, 500}, 10)")
    assert cas("profindex(10, {-1000, 300, 400, 500})") == sp.Rational(1303, 1331)


# ---------------------------------------------------------------- taxas


def test_taxas():
    assert num("effrate(12, 12)") == pytest.approx(12.682503013197, abs=1e-10)
    assert num("nomrate(effrate(12, 12), 12)") == pytest.approx(12, abs=1e-12)
    assert num("eqrate(12, 12, 1)") == pytest.approx((1.12 ** (1 / 12) - 1) * 100)
    assert num("eqrate(1, 1, 12)") == pytest.approx((1.01**12 - 1) * 100)
    assert num("realrate(13.75, 4.5)") == pytest.approx((1.1375 / 1.045 - 1) * 100)
    assert num("eff2cont(cont2eff(7))") == pytest.approx(7)


def test_juros_simples_e_descontos():
    assert cas("simplefv(1000, 2, 6)") == 1120
    assert cas("comdisc(5000, 3, 4)") == 4400
    assert cas("ratdisc(5000, 3, 4)") == sp.Rational(31250, 7)
    assert "maior que o título" in erro("comdisc(1000, 30, 4)")


# ---------------------------------------------------------------- depreciação e amortização


def test_depreciacao():
    assert cas("deprsl(10000, 1000, 5, 3)") == 1800
    soyd = sum(fin.depreciacao_soma_digitos(10000, 1000, 5, a) for a in range(1, 6))
    assert soyd == pytest.approx(9000)
    db = [fin.depreciacao_saldo(10000, 1000, 5, a) for a in range(1, 6)]
    assert db[:3] == pytest.approx([4000, 2400, 1440]) and sum(db) == pytest.approx(9000)
    assert cas("deprdb(10000, 1000, 5, 5)") == 296  # limitado pelo residual
    assert "entre 1 e a vida" in erro("deprsl(10000, 1000, 5, 6)")


def test_tabelas_price_sac_sam():
    pmt = 1000 * 0.02 / (1 - 1.02**-4)
    price = cas("price(1000, 2, 4)")
    assert price.shape == (5, 5) and all(
        float(price[k, 1]) == pytest.approx(pmt) for k in range(1, 5)
    )
    assert float(price[4, 4]) == 0
    sac = cas("sac(1000, 2, 4)")
    assert [float(sac[k, 3]) for k in range(1, 5)] == [250] * 4
    assert sum(float(sac[k, 2]) for k in range(1, 5)) == pytest.approx(0.02 * 1000 * 2.5)  # juros
    sam = cas("sam(1000, 2, 4)")
    assert float(sam[1, 1]) == pytest.approx((pmt + 270) / 2)


def test_carencia_e_americano():
    linhas = fin.tabela_amortizacao("sac", 1000.0, 2.0, 4, carencia=2)
    assert [r[1] for r in linhas[1:3]] == [20, 20] and linhas[2][4] == 1000
    assert linhas[-1][0] == 6 and linhas[-1][4] == 0
    am = fin.tabela_amortizacao("americano", 1000.0, 2.0, 3)
    assert [r[1] for r in am[1:]] == pytest.approx([20, 20, 1020])


# ---------------------------------------------------------------- painel


@pytest.mark.parametrize("alvo", ["n", "i", "pv", "pmt", "fv"])
def test_painel_tvm_ida_e_volta(alvo):
    v = {"n": "360", "i": "9", "pv": "200000", "pmt": "-1609.2452338895", "fv": "0"}
    pedido = {k: x for k, x in v.items() if k != alvo} | {"ppy": 12, "resolver": alvo}
    r = fin.tvm(pedido)
    assert r["valores"][alvo] == pytest.approx(float(v[alvo]), abs=1e-3)
    assert len(r["saldos"]) == 361 and abs(r["saldos"][-1]) < 1e-2
    assert r["juros_totais"] == pytest.approx(1609.2452338895 * 360 - 200000, abs=1e-2)


def test_painel_tvm_expressoes_e_antecipado():
    r = fin.tvm({"n": "30*12", "i": "9", "pv": "200000", "fv": "0", "ppy": "12", "resolver": "pmt"})
    assert r["valores"]["pmt"] == pytest.approx(-1609.2452339, abs=1e-6)
    r = fin.tvm({"n": "10", "i": "10", "pv": "-1000", "fv": "0", "resolver": "pmt", "inicio": True})
    assert len(r["fluxos"]) == 11 and r["fluxos"][0] == pytest.approx(-1000 + r["valores"]["pmt"])
    assert r["fluxos"][-1] == 0
    with pytest.raises(ValueError, match="preencha FV"):
        fin.tvm({"n": "1", "i": "1", "pv": "1", "pmt": "1", "resolver": "n"})


def test_painel_amortizacao_fluxo_e_taxas():
    r = fin.amortizacao({"sistema": "price", "pv": "1000", "i": "2", "n": "4"})
    assert r["totais"]["amortizacao"] == pytest.approx(1000)
    assert r["totais"]["prestacoes"] == pytest.approx(r["totais"]["juros"] + 1000)
    f = fin.fluxo_caixa({"fluxos": "-1000 300 400 500", "taxa": "10"})
    assert f["tir"] == pytest.approx([8.8963394693]) and f["payback"] == pytest.approx(2.6)
    assert f["payback_descontado"] is None and len(f["perfil"]["taxa"]) == 241
    assert f["acumulado"][-1] == 200
    dupla = fin.fluxo_caixa({"fluxos": "-100 230 -132", "taxa": "15"})
    assert "mais de uma TIR" in dupla["avisos"][0]
    t = fin.taxas(
        {
            "taxa": "12",
            "tipo": "nominal",
            "periodo": "ano",
            "capitalizacao": "mes",
            "inflacao": "4.5",
        }
    )
    mensal = next(e for e in t["efetivas"] if e["periodo"] == "mes")["taxa"]
    assert mensal == pytest.approx(1, abs=1e-12)
    assert t["outras"][-1]["taxa"] == pytest.approx((1.01**12 / 1.045 - 1) * 100)
    c = fin.taxas({"taxa": "10", "tipo": "continua", "periodo": "ano"})
    assert c["efetivas"][-1]["taxa"] == pytest.approx((math.exp(0.1) - 1) * 100)


def test_api_json():
    r = json.loads(
        api.tvm_json(
            json.dumps(
                {"n": "12", "i": "12", "pv": "-1000", "pmt": "0", "ppy": 12, "resolver": "fv"}
            )
        )
    )
    assert r["ok"] and r["valores"]["fv"] == pytest.approx(1126.825030131970)
    r = json.loads(
        api.amortizacao_json(json.dumps({"sistema": "xyz", "pv": "1", "i": "1", "n": "1"}))
    )
    assert not r["ok"] and "desconhecido" in r["erro"]
    r = json.loads(api.fluxo_caixa_json(json.dumps({"fluxos": "-10 11", "taxa": "5"})))
    assert r["tir"] == pytest.approx([10])
    r = json.loads(api.taxas_json(json.dumps({"taxa": "abc", "tipo": "efetiva"})))
    assert not r["ok"]


def test_revisao_taxas_e_funcao_desconhecida():
    from calceng.motor import Opcoes, avaliar
    from calceng.sessao import Sessao

    o, s = Opcoes(), Sessao()
    for e in ("effrate(12, 0)", "nomrate(12, 0)", "effrate(12, -1)", "realrate(10, -100)"):
        r = avaliar(e, o, s)
        assert not r.ok, e
    r = avaliar("foo(1, 2)", o, s)
    assert not r.ok and "função desconhecida" in r.erro
