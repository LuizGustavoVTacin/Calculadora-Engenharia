"""F4 — Redes de micro-ondas, carta de Smith, Touchstone e guias de onda.

Referências: Pozar, Microwave Engineering (exemplos 3.1, 5.2 e 12.3), guia WR-90
(a = 22,86 mm, b = 10,16 mm) e a própria álgebra (conversões de ida e volta).
"""

import json
import math
import re

import numpy as np
import pytest
import sympy as sp

from calceng import api
from calceng.microondas import amplificador, analisar, ler_touchstone, mu, rollett, smith
from calceng.motor import Opcoes, avaliar
from calceng.sessao import Sessao

# Pozar, exemplo 12.3: GaAs FET a 4 GHz
S_POZAR = "[[0.72∠-116°, 0.03∠57°], [2.6∠76°, 0.73∠-54°]]"


def valor(expr: str, sessao: Sessao | None = None):
    r = avaliar(expr, Opcoes(modo="home", digitos=15), sessao if sessao is not None else Sessao())
    assert r.ok, f"{expr}: {r.erro}"
    texto = re.sub(r"\bi\b", "I", r.aproximado).replace("{", "[").replace("}", "]")
    v = sp.sympify(texto)
    return sp.Matrix(v) if isinstance(v, list) and v and isinstance(v[0], list) else v


def perto(m, esperado, tol=1e-12):
    assert max(abs(complex(a) - complex(b)) for a, b in zip(m, esperado, strict=True)) < tol


def num(expr: str) -> complex:
    return complex(valor(expr))


def polar(m: float, graus: float) -> complex:
    return m * complex(math.cos(math.radians(graus)), math.sin(math.radians(graus)))


# ---------------------------------------------------------------- amplificador (Pozar 12.3)


def test_pozar_12_3_simbolico():
    assert abs(num(f"sdelta({S_POZAR})")) == pytest.approx(0.488, abs=1e-3)
    assert num(f"rollett({S_POZAR})").real == pytest.approx(1.195, abs=1e-3)
    assert num(f"stabmu({S_POZAR})").real > 1
    gs, gl = valor(f"conjmatch({S_POZAR})")
    gs, gl = complex(gs), complex(gl)
    assert abs(gs) == pytest.approx(0.872, abs=1e-3)
    assert math.degrees(np.angle(gs)) == pytest.approx(123.4, abs=0.1)
    assert abs(gl) == pytest.approx(0.876, abs=1e-3)
    assert math.degrees(np.angle(gl)) == pytest.approx(61.0, abs=0.1)
    assert num(f"gmax({S_POZAR})").real == pytest.approx(16.7, abs=0.05)
    # com o casamento conjugado, GT = MAG
    s = Sessao()
    avaliar(f"S := {S_POZAR}", Opcoes(modo="home"), s)
    gt = complex(valor(f"gtrans(S, {gs.real} + {gs.imag}i, {gl.real} + {gl.imag}i)", s)).real
    assert gt == pytest.approx(16.71, abs=0.01)
    # e as entradas ficam conjugadamente casadas: Γin = ΓS*
    gin = complex(valor(f"gammain(S, {gl.real} + {gl.imag}i)", s))
    assert gin == pytest.approx(gs.conjugate(), abs=1e-6)


def test_amplificador_numerico_igual_ao_simbolico():
    r = amplificador(
        {"s11": "0.72∠-116°", "s21": "2.6∠76°", "s12": "0.03∠57°", "s22": "0.73∠-54°"}, Sessao()
    )
    assert r["incondicional"] and r["tipo_ganho"] == "MAG"
    assert r["k"] == pytest.approx(num(f"rollett({S_POZAR})").real, rel=1e-9)
    assert r["mu"] == pytest.approx(num(f"stabmu({S_POZAR})").real, rel=1e-9)
    assert r["gmax_db"] == pytest.approx(num(f"gmax({S_POZAR})").real, rel=1e-9)
    assert r["gs"]["modulo"] == pytest.approx(0.8718, abs=1e-4)
    # os dois círculos ficam fora da carta neste transistor estável: região estável fora deles
    for c in r["circulos"].values():
        assert not c["estavel_dentro"]
        centro = complex(*c["centro"])
        assert abs(centro) - c["raio"] > 1  # o círculo não cruza |Γ| = 1


def test_circulos_de_estabilidade_potencialmente_instavel():
    # Pozar, exemplo 12.2 (FET a 1,9 GHz): K < 1
    m = "[[0.869∠-159°, 0.031∠-9°], [4.250∠61°, 0.507∠-117°]]"
    assert num(f"rollett({m})").real < 1
    centro, raio = valor(f"stabcircout({m})")
    # pontos do círculo têm |Γin| = 1 (é a definição do círculo de estabilidade de saída)
    for phi in (0.3, 2.0, 4.0):
        gl = complex(centro) + float(raio) * complex(math.cos(phi), math.sin(phi))
        s = Sessao()
        avaliar(f"S := {m}", Opcoes(modo="home"), s)
        gin = complex(valor(f"gammain(S, {gl.real} + {gl.imag}i)", s))
        assert abs(gin) == pytest.approx(1, abs=1e-9)
    assert num(f"gmax({m})").real == pytest.approx(10 * math.log10(4.25 / 0.031), rel=1e-9)  # MSG
    with pytest.raises(AssertionError, match="incondicionalmente"):
        valor(f"conjmatch({m})")


# ---------------------------------------------------------------- conversões


@pytest.mark.parametrize("conv", ["s2z", "s2y", "s2abcd", "s2t"])
def test_conversoes_ida_e_volta(conv):
    volta = {"s2z": "z2s", "s2y": "y2s", "s2abcd": "abcd2s", "s2t": "t2s"}[conv]
    m = valor(f"{volta}({conv}({S_POZAR})) - {S_POZAR}")
    assert max(abs(complex(x)) for x in m) < 1e-12


def test_redes_conhecidas():
    # impedância de 50 Ω em série numa linha de 50 Ω: S11 = 1/3, S21 = 2/3
    perto(valor("abcd2s(abcdseries(50))"), sp.Matrix([[1, 2], [2, 1]]) / 3)
    # linha de λ/4: S21 = −j
    perto(valor("abcd2s(abcdtl(50, pi/2))"), sp.Matrix([[0, -sp.I], [-sp.I, 0]]))
    # no CAS, entradas simples ficam exatas
    assert avaliar("abcd2s(abcdseries(50))", Opcoes()).exato == "[[1/3, 2/3], [2/3, 1/3]]"
    # cascata: o produto das ABCD equivale ao produto das T
    a = "abcd2s(abcdseries(20) * abcdtl(50, pi/3) * abcdshunt(1/100))"
    t = (
        "t2s(s2t(abcd2s(abcdseries(20))) * s2t(abcd2s(abcdtl(50, pi/3)))"
        " * s2t(abcd2s(abcdshunt(1/100))))"
    )
    dif = valor(f"{a} - {t}")
    assert max(abs(complex(x)) for x in dif) < 1e-12
    # 3 portas: S ↔ Z
    s3 = "[[0.1, 0.3, 0.2], [0.3, 0.1, 0.4], [0.2, 0.4, 0.1]]"
    dif = valor(f"z2s(s2z({s3})) - {s3}")
    assert max(abs(complex(x)) for x in dif) < 1e-12


def test_erros_de_redes():
    for expr, msg in [
        ("s2z([[0, 1], [1, 0]])", "singular"),
        ("s2abcd([[1, 2, 3], [4, 5, 6], [7, 8, 9]])", "2×2"),
        ("rollett(5)", "matriz"),
        ("s2z([[0.1, 0], [0, 0.2]], -50)", "Z0"),
    ]:
        r = avaliar(expr, Opcoes(modo="home"))
        assert not r.ok and msg in r.erro, (expr, r.erro)


# ---------------------------------------------------------------- casamento por toco


@pytest.mark.parametrize(
    "zl, z0", [(60 - 80j, 50), (100 + 50j, 50), (25 - 10j, 75), (50 + 30j, 50)]
)
def test_toco_casa_a_carga(zl, z0):
    m = valor(f"stubmatch({zl.real} + {zl.imag}i, {z0})")
    assert m.rows in (1, 2)
    for d, lo, ls in m.tolist():
        d, lo, ls = float(d), float(lo), float(ls)
        assert 0 <= d < 0.5 and 0 <= lo < 0.5 and 0 <= ls < 0.5
        t = math.tan(2 * math.pi * d)
        zin = z0 * (zl + 1j * z0 * t) / (z0 + 1j * zl * t)
        y = 1 / zin
        assert y.real * z0 == pytest.approx(1, abs=1e-9)
        assert (y + 1j / z0 * math.tan(2 * math.pi * lo)) * z0 == pytest.approx(1, abs=1e-9)
        assert (y - 1j / (z0 * math.tan(2 * math.pi * ls))) * z0 == pytest.approx(1, abs=1e-9)


def test_toco_pozar_5_2():
    # ZL = 60 − j80 Ω, Z0 = 50 Ω: tocos a d = 0,110λ e d = 0,259λ da carga
    d = sorted(float(x) for x in valor("stubmatch(60 - 80i, 50)").col(0))
    assert d == pytest.approx([0.1104, 0.2594], abs=1e-4)


# ---------------------------------------------------------------- guias de onda


def test_guia_wr90():
    a, b = "22.86e-3", "10.16e-3"
    assert num(f"wgfc({a}, {b}, 1, 0)").real == pytest.approx(6.557e9, rel=1e-3)
    assert num(f"wgfc({a}, {b}, 2, 0)").real == pytest.approx(2 * 6.557e9, rel=1e-3)
    assert num(f"wglambdag(10e9, {a}, {b}, 1, 0)") == pytest.approx(0.03971, rel=1e-3)
    zte = num(f"wgzte(10e9, {a}, {b}, 1, 0)").real
    assert zte == pytest.approx(376.73 / math.sqrt(1 - (6.557 / 10) ** 2), rel=1e-3)
    # abaixo do corte: β imaginário (modo evanescente)
    beta = num(f"wgbeta(5e9, {a}, {b}, 1, 0)")
    assert beta.real == pytest.approx(0, abs=1e-9) and beta.imag > 0
    # TE e TM: Z_TE·Z_TM = η²
    zte11 = num(f"wgzte(20e9, {a}, {b}, 1, 1)").real
    ztm11 = num(f"wgztm(20e9, {a}, {b}, 1, 1)").real
    assert zte11 * ztm11 == pytest.approx(376.730313**2, rel=1e-6)


def test_guia_pozar_3_1():
    # guia de banda K com teflon (εr = 2,08, tanδ = 0,0004), cobre, a 15 GHz
    a, b = "1.07e-2", "0.43e-2"
    assert num(f"wgalphad(15e9, {a}, {b}, 1, 0, 2.08, 0.0004)").real == pytest.approx(
        0.119, abs=1e-3
    )
    assert num(f"wgalphac(15e9, {a}, {b}, 5.8e7, 2.08)").real == pytest.approx(0.050, abs=1e-3)
    modos = valor(f"wgmodes({a}, {b}, 25e9, 2.08)")
    assert [tuple(int(x) for x in modos.row(k)[:2]) for k in range(modos.rows)] == [
        (1, 0), (2, 0), (0, 1),
    ]  # fmt: skip


def test_guia_circular():
    # TE11 é o modo dominante: p'11 = 1,8412; TM01: p01 = 2,4048
    a = 0.01
    assert num("cwfcte(0.01, 1, 1)").real == pytest.approx(
        1.84118 * 299792458 / (2 * math.pi * a), rel=1e-5
    )
    assert num("cwfctm(0.01, 0, 1)").real == pytest.approx(
        2.40483 * 299792458 / (2 * math.pi * a), rel=1e-5
    )
    assert num("cwfcte(0.01, 0, 1)").real == pytest.approx(
        num("cwfctm(0.01, 1, 1)").real
    )  # p'01 = p11 = 3,8317
    assert num("cwfcte(0.01, 0, 1)").real == pytest.approx(
        3.83171 * 299792458 / (2 * math.pi * a), rel=1e-5
    )
    assert not avaliar("wgztm(20e9, 1, 1, 1, 0)", Opcoes()).ok


# ---------------------------------------------------------------- Touchstone

S2 = np.array(
    [
        [[polar(0.72, -116), polar(0.03, 57)], [polar(2.6, 76), polar(0.73, -54)]],
        [[polar(0.5, -150), polar(0.05, 40)], [polar(2.0, 50), polar(0.6, -80)]],
    ]
)
F = [4.0, 6.0]


def _linha(z: complex, formato: str) -> str:
    if formato == "RI":
        return f"{z.real:.12g} {z.imag:.12g}"
    ang = math.degrees(math.atan2(z.imag, z.real))
    mag = abs(z) if formato == "MA" else 20 * math.log10(abs(z))
    return f"{mag:.12g} {ang:.12g}"


def _s2p(formato: str, ruido: bool = False) -> str:
    linhas = ["! teste", f"# GHz S {formato} R 50"]
    for f, s in zip(F, S2, strict=True):
        partes = [
            _linha(s[0, 0], formato),
            _linha(s[1, 0], formato),
            _linha(s[0, 1], formato),
            _linha(s[1, 1], formato),
        ]
        linhas.append(f"{f} " + " ".join(partes) + "  ! comentário")
    if ruido:
        linhas += ["! ruído", "4 0.5 0.6 120 0.3", "6 0.7 0.5 140 0.25"]
    return "\n".join(linhas)


@pytest.mark.parametrize("formato", ["MA", "DB", "RI"])
def test_touchstone_v1_formatos(formato):
    r = ler_touchstone(_s2p(formato, ruido=True), "fet.s2p")
    assert r.portas == 2 and r.z0 == 50 and r.formato == formato
    assert r.f == pytest.approx([4e9, 6e9])
    assert r.s == pytest.approx(
        S2, abs=1e-9
    )  # ordem 11 21 12 22 do arquivo → matriz [[11, 12], [21, 22]]


def test_touchstone_metricas_por_frequencia():
    r = ler_touchstone(_s2p("MA"), "fet.s2p")
    assert rollett(r.s)[0] == pytest.approx(num(f"rollett({S_POZAR})").real, rel=1e-9)
    assert mu(r.s)[0] == pytest.approx(num(f"stabmu({S_POZAR})").real, rel=1e-9)
    a = analisar(r)
    assert a["s"]["21"]["db"][0] == pytest.approx(20 * math.log10(2.6), rel=1e-6)
    assert a["s"]["12"]["fase"][0] == pytest.approx(57, abs=1e-6)
    assert a["quadripolo"]["incondicional"][0] is True
    assert a["quadripolo"]["gmax_db"][0] == pytest.approx(16.7102, abs=1e-3)


def test_touchstone_1_porta_varias_linhas_e_unidades():
    texto = "# MHz S RI R 75\n100 0.1 0.2\n200\n0.3 -0.4\n"
    r = ler_touchstone(texto, "antena.S1P")
    assert r.portas == 1 and r.z0 == 75
    assert r.f == pytest.approx([1e8, 2e8])
    assert r.s[:, 0, 0] == pytest.approx([0.1 + 0.2j, 0.3 - 0.4j])


def test_touchstone_padroes_e_parametros_z():
    # sem opções: GHz, S, MA, R 50
    r = ler_touchstone("1 0.5 0\n", "x.s1p")
    assert r.f[0] == 1e9 and r.s[0, 0, 0] == pytest.approx(0.5)
    # Z normalizado (1.x): z = 2 → Γ = 1/3
    r = ler_touchstone("# Hz Z RI R 50\n1 2 0\n", "x.s1p")
    assert r.s[0, 0, 0] == pytest.approx(1 / 3) and r.parametro == "Z"
    # Y normalizado: y = 2 → Γ = −1/3
    r = ler_touchstone("# Hz Y RI R 50\n1 2 0\n", "x.s1p")
    assert r.s[0, 0, 0] == pytest.approx(-1 / 3)


def test_touchstone_3_portas_ordem_por_linha():
    m = np.arange(1, 10).reshape(3, 3) / 10
    linhas = ["# GHz S RI R 50", "1 " + " ".join(f"{v} 0" for v in m[0])]
    linhas += [" ".join(f"{v} 0" for v in m[k]) for k in (1, 2)]
    r = ler_touchstone("\n".join(linhas), "div.s3p")
    assert r.s[0].real == pytest.approx(m)


def test_touchstone_v2():
    texto = """! Touchstone 2.0
[Version] 2.0
# GHz Z RI R 50
[Number of Ports] 1
[Number of Frequencies] 1
[Reference]
100
[Network Data]
2 200 0
[End]
"""
    r = ler_touchstone(texto)
    # Z = 200 Ω em ohms (não normalizado na 2.0), referência 100 Ω → Γ = 1/3
    assert r.versao == "2" and r.z0 == 100 and r.s[0, 0, 0] == pytest.approx(1 / 3)
    texto = """[Version] 2.0
# GHz S RI
[Number of Ports] 2
[Two-Port Data Order] 12_21
[Network Data]
1 0.1 0 0.12 0 0.21 0 0.22 0
"""
    r = ler_touchstone(texto)
    assert r.s[0].real == pytest.approx(np.array([[0.1, 0.12], [0.21, 0.22]]))


@pytest.mark.parametrize(
    "texto, nome, msg",
    [
        ("1 0.5 0\n", "dados.txt", "portas"),
        ("# GHz H RI\n1 0 0 0 0 0 0 0 0\n", "x.s2p", "H"),
        ("# GHz S XX\n", "x.s1p", "XX"),
        ("# GHz S RI\n1 0.1 abc\n", "x.s1p", "inválido"),
        ("! só comentário\n", "x.s1p", "nenhum dado"),
        ("1 0.1 0 0.2\n", "x.s3p", "nenhum dado"),
        (
            "[Version] 2.0\n[Number of Ports] 2\n[Reference] 50 75\n[Network Data]\n",
            "",
            "referência",
        ),
    ],
)
def test_touchstone_erros(texto, nome, msg):
    with pytest.raises(ValueError, match=msg):
        ler_touchstone(texto, nome)


# ---------------------------------------------------------------- carta de Smith e API


def test_smith():
    s = Sessao()
    avaliar("ZL := 60 - 80i", Opcoes(), s)
    r = smith({"z0": "50", "itens": [
        {"id": "1", "valor": "ZL"},
        {"id": "2", "valor": "0.5∠30°", "tipo": "gama"},
        {"id": "3", "valor": "50"},
        {"id": "4", "valor": "1k"},
        {"id": "5", "valor": "abc"},
    ]}, s)  # fmt: skip
    a, b, c, d, e = r["itens"]
    assert complex(*a["gama"]) == pytest.approx((10 - 80j) / (110 - 80j))
    assert a["z"] == pytest.approx([1.2, -1.6]) and len(a["tocos"]) == 2
    assert a["vswr"] == pytest.approx((1 + a["modulo"]) / (1 - a["modulo"]))
    assert b["vswr"] == pytest.approx(3) and b["rl_db"] == pytest.approx(6.0206, abs=1e-4)
    assert c["modulo"] == 0 and c["rl_db"] is None and c["tocos"] == []  # já casado
    assert d["zl"] == pytest.approx([1000, 0])  # prefixo SI
    assert not e["ok"] and e["erro"]
    # o círculo de VSWR constante tem |Γ| constante
    zc = np.array(a["circulo"]["re"]) + 1j * np.array(a["circulo"]["im"])
    assert np.abs((zc - 1) / (zc + 1)) == pytest.approx(a["modulo"])


def test_api_json():
    r = json.loads(api.touchstone_json(_s2p("MA"), "fet.s2p"))
    assert r["ok"] and r["portas"] == 2 and r["pontos"] == 2
    r = json.loads(api.touchstone_json("lixo", "x.s1p"))
    assert not r["ok"] and r["erro"]
    pedido = {"s11": "0.72∠-116°", "s21": "2.6∠76°", "s12": "0.03∠57°", "s22": "0.73∠-54°"}
    r = json.loads(api.amplificador_json(json.dumps(pedido)))
    assert r["ok"] and r["incondicional"]
    r = json.loads(api.amplificador_json(json.dumps({**pedido, "s21": "0"})))
    assert not r["ok"]
    r = json.loads(api.smith_json(json.dumps({"z0": "-5", "itens": []})))
    assert not r["ok"] and "Z0" in r["erro"]
