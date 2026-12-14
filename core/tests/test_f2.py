"""F2 — Telecom I: conversões de RF, linhas, enlace, ruído e Solve.

Os valores de referência vêm de exemplos resolvidos de livro (citados) ou de
valores clássicos fáceis de conferir à mão.
"""

import json

import pytest
import sympy as sp

from calceng import api
from calceng.formulas import FORMULAS, resolver, valor_numerico
from calceng.motor import Opcoes, avaliar
from calceng.sessao import Sessao


def num(expr, **op) -> float:
    r = avaliar(expr, Opcoes(digitos=15, **op))
    assert r.ok, f"{expr}: {r.erro}"
    return complex(sp.N(sp.sympify(r.aproximado.replace("i", "*I")))).real


def aprox(expr, valor, rel=1e-9, abs_=0.0):
    assert num(expr) == pytest.approx(valor, rel=rel, abs=abs_), expr


# ---------------------------------------------------------------- conversões


@pytest.mark.parametrize(
    "expr, esperado",
    [
        ("dbm2w(30)", 1), ("w2dbm(1)", 30), ("dbw2w(10)", 10), ("w2dbw(100)", 20),
        ("db2vratio(20)", 10), ("vratio2db(10)", 20),
        ("np2db(1)", 8.685889638065035), ("db2np(20/ln(10))", 1),
        ("dbm2v(0, 50)", 0.22360679774997896),  # 1 mW em 50 Ω
        ("v2dbm(1, 50)", 13.010299956639813),
        ("dbm2dbuv(0)", 106.98970004336019),  # ≈ 107 dBµV em 50 Ω
        ("dbuv2dbm(dbm2dbuv(-37))", -37),
        ("dbi2dbd(2.15)", 0), ("dbd2dbi(0)", 2.15),
        ("vswr2gamma(2)", 1 / 3), ("gamma2vswr(1/3)", 2), ("gamma2rl(0.1)", 20),
        ("rl2gamma(20)", 0.1), ("vswr2rl(2)", 9.542425094393248), ("rl2vswr(vswr2rl(1.5))", 1.5),
        ("mismatch(1/3)", 0.5115252244738129),  # VSWR 2 → 0,51 dB
        ("gamma2zl(1/3, 50)", 100), ("abs(zl2gamma(150, 50))", 0.5),
        ("wavelength(1e9)", 0.299792458), ("freq(wavelength(5.8e9, 2.2), 2.2)", 5.8e9),
        ("wavenumber(c0/(2*pi))", 1),
        ("skindepth(1e9, 5.8e7)", 2.0898067849e-6),  # cobre a 1 GHz ≈ 2,09 µm
        ("eta0", 376.730313461770), ("eta(4)", 376.730313461770 / 2),
    ],
)  # fmt: skip
def test_conversoes(expr, esperado):
    aprox(expr, esperado, rel=1e-9, abs_=1e-12)


def test_conversoes_em_lista():
    assert avaliar("vswr2gamma({1, 3})").exato == "{0, 1/2}"


def test_erros_de_dominio():
    assert "VSWR" in avaliar("vswr2gamma(0.5)").erro
    assert "< 1" in avaliar("gamma2vswr(1)").erro


# ---------------------------------------------------------------- linhas


class TestLinhas:
    def test_zin_quarto_de_onda(self):
        assert avaliar("zin(100, 50, 1/4)").exato == "25"
        assert avaliar("zin(100, 50, 1/2)").exato == "100"

    def test_zin_casada_e_curto(self):
        assert avaliar("zin(50, 50, 0.137)").aproximado == "50"
        aprox("im(zin(0, 50, 1/8))", 50)  # curto + λ/8 = j·Z0
        aprox("im(zshort(50, 1/8))", 50)
        aprox("im(zopen(50, 1/8))", -50)

    def test_zin_com_perdas_tende_a_z0(self):
        aprox("re(zin(0, 50, 0.3, 60))", 50, rel=1e-4)

    def test_qwt_e_coax(self):
        aprox("qwt(50, 100)", 70.71067811865476)
        aprox("z0coax(exp(1), 1)", 376.730313461770 / (2 * 3.141592653589793))

    def test_microfita_pozar_ex_3_7(self):
        # Pozar, Microwave Engineering, Ex. 3.7:
        # εr = 2,20, d = 0,127 cm, 50 Ω → W = 0,391 cm, εe = 1,87
        aprox("msw(50, 0.127, 2.2)", 0.391, rel=2e-3)
        aprox("mseeff(0.391, 0.127, 2.2)", 1.87, rel=3e-3)
        aprox("msz0(msw(50, 0.127, 2.2), 0.127, 2.2)", 50, rel=1e-2)

    def test_microfita_estreita(self):
        # ramo W/h < 2 da síntese e W/h ≤ 1 da análise devem ser coerentes
        aprox("msz0(msw(100, 1.6, 4.4), 1.6, 4.4)", 100, rel=1e-2)

    def test_stripline_pozar_ex_3_6(self):
        # Pozar, Ex. 3.6: b = 0,32 cm, εr = 2,20, 50 Ω → W = 0,266 cm
        aprox("slw(50, 0.32, 2.2)", 0.266, rel=2e-3)
        aprox("slz0(slw(50, 0.32, 2.2), 0.32, 2.2)", 50, rel=1e-9)

    def test_cpw_no_ar(self):
        # εr = 1 e k = 1/√2 → K(k') = K(k) → Z0 = 30π
        aprox("cpwz0(1, (sqrt(2) - 1)/2, 1, 1)", 30 * 3.141592653589793)

    def test_cpw_substrato_espesso(self):
        # substrato muito espesso: εe → (εr + 1)/2
        z_ar = num("cpwz0(1, 0.5, 1e6, 1)")
        aprox("cpwz0(1, 0.5, 1e6, 9)", z_ar / (5**0.5), rel=1e-6)

    def test_rede_l_pozar_ex_5_1(self):
        # Pozar, Ex. 5.1: ZL = 200 − j100, Z0 = 100, 500 MHz
        r = avaliar("lmatch(200 - 100i, 100)", Opcoes(digitos=4))
        assert r.aproximado == "{{122.5, 0.002899}, {-122.5, -0.006899}}"
        aprox("b2lc(0.0029, 500e6)", 0.92e-12, rel=5e-3)  # C = 0,92 pF
        aprox("x2lc(122.5, 500e6)", 38.99e-9, rel=5e-3)  # L ≈ 39 nH
        aprox("-x2lc(-122.5, 500e6)", 2.60e-12, rel=5e-3)  # C = 2,6 pF

    def test_rede_l_carga_menor_que_z0(self):
        # Re(ZL) < Z0: verificação direta — a rede deve levar ZL a Z0
        r = avaliar("lmatch(25, 50)", Opcoes(digitos=15))
        assert r.ok
        x, b = sp.sqrt(25 * 25), sp.sqrt(sp.Rational(25, 25)) / 50
        z = 1 / (sp.I * b + 1 / (25 + sp.I * x))
        assert complex(sp.N(z)) == pytest.approx(50)


# ---------------------------------------------------------------- enlace


class TestEnlace:
    def test_fspl(self):
        aprox("fspl(1000, 2.4e9)", 100.05200805, rel=1e-9)
        aprox("fspl(1000, 1e6)", 32.44778322, rel=1e-8)  # a constante "32,44" de dB(km, MHz)

    def test_friis_e_eirp(self):
        aprox("friis(20, 12, 3, 1000, 2.4e9)", 35 - 100.05200805, rel=1e-9)
        aprox("eirp(30, 15, 2)", 43)

    def test_fresnel(self):
        # meio do enlace de 10 km a 2,4 GHz: r1 = √(λ·5000·5000/10000)
        aprox("fresnel(1, 5000, 5000, 2.4e9)", (0.124913524 * 2500) ** 0.5, rel=1e-8)

    def test_horizonte(self):
        aprox("horizon(30)", (2 * 4 / 3 * 6371e3 * 30) ** 0.5)
        aprox("horizon(30, 1)", (2 * 6371e3 * 30) ** 0.5)

    def test_dois_raios(self):
        aprox(
            "tworay(30, 0, 0, 30, 1.5, 5000)",
            30 + 20 * 1.6532125137753437 - 40 * 3.6989700043360187,
        )

    def test_hata(self):
        aprox("hata(900, 30, 1.5, 1)", 126.4, rel=5e-4)  # valor clássico ≈ 126,4 dB
        urbano = num("hata(900, 30, 1.5, 5)")
        assert num("hata(900, 30, 1.5, 5, 2)") < urbano  # suburbano perde menos
        assert num("hata(900, 30, 1.5, 5, 3)") < num(
            "hata(900, 30, 1.5, 5, 2)"
        )  # aberto, menos ainda
        assert "ambiente" in avaliar("hata(900, 30, 1.5, 5, 7)").erro

    def test_cost231(self):
        assert num("cost231(1800, 30, 1.5, 1, 1)") == pytest.approx(
            num("cost231(1800, 30, 1.5, 1)") + 3
        )

    def test_densidade_e_campo(self):
        aprox("pdensity(4*pi, 1)", 1)
        aprox("efield(1)", 376.730313461770**0.5)


# ---------------------------------------------------------------- ruído


class TestRuido:
    def test_ktb(self):
        aprox("ktb(1)", -173.975, rel=1e-5)  # −174 dBm/Hz
        aprox("ktb(1e6)", -113.975, rel=1e-5)

    def test_nf_temperatura(self):
        aprox("nf2t(3)", 290 * (10**0.3 - 1))
        aprox("t2nf(290)", 3.0103, rel=1e-5)
        aprox("t2nf(nf2t(1.7))", 1.7)

    def test_friis_cascata(self):
        # LNA (NF 1 dB, G 20 dB) + misturador (NF 10 dB): F = 1,2589 + 9/100
        aprox("friisnf({1, 10}, {20, 0})", 1.2998793622)
        aprox("friisnf({3}, {})", 3)
        aprox("friiste({35, 600}, {20})", 41)
        assert "listas" in avaliar("friisnf(1, 2)").erro

    def test_sensibilidade_gt_ebn0_shannon(self):
        aprox("sensitivity(5, 1e6, 10)", -113.975 + 15, rel=1e-5)
        aprox("gt(40, 100)", 20)
        aprox("ebn0(10, 1e6, 2e6)", 10 - 3.0103, rel=1e-5)
        aprox("ebn02snr(ebn0(7, 1e6, 3e6), 1e6, 3e6)", 7)
        aprox("shannon(1e6, 0)", 1e6)  # SNR = 1 → 1 bit/s/Hz


# ---------------------------------------------------------------- constantes


def test_constantes():
    aprox("c0", 299792458)
    aprox("1/sqrt(mu0*eps0)", 299792458)
    aprox("kB", 1.380649e-23, rel=1e-12)
    assert "reservado" in avaliar("c0 := 3").erro


# ---------------------------------------------------------------- Solve


@pytest.mark.parametrize(
    "texto, esperado",
    [("2.4G", 2.4e9), ("47p", 47e-12), ("10k", 1e4), ("3.3m", 3.3e-3), ("1M", 1e6),
     ("4/3", 4 / 3), ("2*pi", 6.283185307179586), ("1e3", 1000)],
)  # fmt: skip
def test_valor_com_prefixo_si(texto, esperado):
    assert float(valor_numerico(texto)) == pytest.approx(esperado)


def test_valor_usa_variaveis_da_sessao():
    s = Sessao()
    avaliar("dist := 2500", sessao=s)
    assert valor_numerico("2*dist", s) == 5000


def test_solve_friis_distancia():
    sol = resolver("friis", {"Pr": "-65.052008056", "Pt": "20", "Gt": "12", "Gr": "3", "f": "2.4G"})
    assert float(sol[0]) == pytest.approx(1000, rel=1e-9)


def test_solve_shannon_snr():
    sol = resolver("shannon", {"C": "6.658211482751795M", "B": "1M"})
    assert float(sol[0]) == pytest.approx(20, rel=1e-9)


def test_solve_erros():
    with pytest.raises(ValueError, match="exatamente uma"):
        resolver("friis", {"Pt": "20"})
    with pytest.raises(ValueError, match="preencha também"):
        resolver("friis", {"Pt": "20"}, alvo="d")
    with pytest.raises(ValueError, match="positiva"):
        resolver("vswr", {"VSWR": "0.5"})
    with pytest.raises(ValueError, match="desconhecida"):
        resolver("xyz", {})


@pytest.mark.parametrize("formula", list(FORMULAS.values()), ids=lambda f: f.id)
def test_solve_ida_e_volta(formula):
    """Calcula a 1ª variável a partir do exemplo e depois resolve para cada uma das
    outras: tem de voltar ao valor original."""
    primeira = formula.variaveis[0].nome
    assert set(formula.exemplo) == {v.nome for v in formula.variaveis[1:]}, "exemplo incompleto"
    v0 = resolver(formula.id, formula.exemplo, precisao=30)[0]
    completo = {**formula.exemplo, primeira: sp.sstr(v0, full_prec=True)}
    for var in formula.variaveis[1:]:
        valores = {n: t for n, t in completo.items() if n != var.nome}
        sol = resolver(formula.id, valores, precisao=30)
        original = float(valor_numerico(formula.exemplo[var.nome]))
        assert any(float(s) == pytest.approx(original, rel=1e-9) for s in sol), (var.nome, sol)


def test_api_formulas():
    lista = json.loads(api.formulas_json())
    assert {f["id"] for f in lista} == set(FORMULAS)
    r = json.loads(
        api.resolver_formula_json(
            "lambda", json.dumps({"f": "2.4G", "εr": "4.4"}), "", json.dumps({"digitos": 6})
        )
    )
    assert r["ok"] and r["alvo"] == "λ" and r["solucoes"][0]["aproximado"] == "0.0595502"
    r = json.loads(api.resolver_formula_json("lambda", json.dumps({"f": "abc"}), "λ"))
    assert not r["ok"]


@pytest.mark.parametrize(
    "expr, esperado",
    [("round(pi, 3)", "1571/500"), ("round(2.5)", "3"), ("round(-2.5)", "-3"),
     ("round(1234, -2)", "1200"), ("round({1.26, 2.71}, 1)", "{1.3, 2.7}")],
)  # fmt: skip
def test_round(expr, esperado):
    assert avaliar(expr).exato == esperado


def test_round_erros():
    assert "números" in avaliar("round(x)").erro
    assert "inteiro" in avaliar("round(2, 1/2)").erro


# ---------------------------------------------------------------- revisão


@pytest.mark.parametrize(
    "f, kh, ah, kv, av",
    [  # Tabela 5 da Recomendação ITU-R P.838-3
        (1, 0.0000259, 0.9691, 0.0000308, 0.8592),
        (4, 0.0001071, 1.6009, 0.0002461, 1.2476),
        (10, 0.01217, 1.2571, 0.01129, 1.2156),
        (30, 0.2403, 0.9485, 0.2291, 0.9129),
        (100, 1.3671, 0.6815, 1.3680, 0.6765),
    ],
)
def test_chuva_p838_tabela(f, kh, ah, kv, av):
    aprox(f"raink({f})", kh, rel=6e-4)
    aprox(f"rainalpha({f})", ah, abs_=6e-5)
    aprox(f"raink({f}, pi/2)", kv, rel=6e-4)
    aprox(f"rainalpha({f}, pi/2)", av, abs_=1.1e-4)


def test_chuva_p838():
    # γ = k·R^α; polarização circular (τ = 45°) fica entre H e V
    aprox("rainatt(50, 12)", num("raink(12)") * 50 ** num("rainalpha(12)"))
    h, c, v = (num(f"rainatt(50, 30, {tau})", angulo="deg") for tau in (0, 45, 90))
    assert v < c < h
    meio = (num("raink(30)") + num("raink(30, pi/2)")) / 2
    assert num("raink(30, 45)", angulo="deg") == pytest.approx(meio)
    # elevação de 90°: a polarização deixa de importar
    assert num("raink(30, 0, 90)", angulo="deg") == pytest.approx(
        num("raink(30, 90, 90)", angulo="deg")
    )
    assert num("rainatt(0, 10)") == 0
    assert avaliar("rainatt(R, 30)").ok  # R simbólico: k·R^α
    assert "1 a 1000 GHz" in avaliar("raink(0.5)").erro
    assert "negativa" in avaliar("rainatt(-1, 10)").erro
    assert not avaliar("raink(f)").ok


def test_formulas_empiricas_com_inteiros():
    # só com inteiros a forma exata explodia (erro do Python em hata, minutos em msw)
    aprox("hata(900, 30, 2, 1)", 125.128453101, rel=1e-10)
    aprox("cost231(1800, 30, 2, 1)", 134.75654778, rel=1e-10)
    aprox("msw(50, 1, 3)", 2.51379657818, rel=1e-10)
    aprox("msz0(3, 1, 4)", num("msz0(3.0, 1, 4)"))
    aprox("slw(50, 1, 2)", num("slw(50.0, 1, 2)"))
    aprox("slz0(1, 3, 2)", num("slz0(1.0, 3, 2)"))
    for e in ("hata(900, 30, 0, 1)", "hata(0, 30, 2, 1)", "cost231(1800, 0, 2, 1)",
              "cost231(1800, 30, 2, 0)"):  # fmt: skip
        assert "positivo" in avaliar(e).erro, e
    assert "valores numéricos" in avaliar("msw(Z, 1, 3)").erro
