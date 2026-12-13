"""Redes de micro-ondas: conversões S/Z/Y/ABCD/T, estabilidade e ganhos de amplificadores,
círculos de estabilidade, casamento conjugado simultâneo e casamento por toco.

As matrizes usam a sintaxe da calculadora: S := [[S11, S12], [S21, S22]], com complexos
na forma polar se quiser (0.72∠-116°). Impedância de referência Z0 real (50 Ω padrão).
Referência principal: Pozar, Microwave Engineering (cap. 4, 5 e 12).
"""

from __future__ import annotations

import sympy as sp

from calceng.lista import Lista
from calceng.registro import funcao

_s = sp.sympify
_POZAR = "Pozar, Microwave Engineering"
_Z0 = sp.Integer(50)


def _log10(x):
    return sp.log(x, 10)


def _matriz(m, nome: str = "S", dois: bool = False) -> sp.Matrix:
    """Valida a matriz. Entradas numéricas complicadas (ex.: 0.72∠-116° exato) viram decimais
    com 30 dígitos: inverter matrizes de exponenciais exatas pode levar minutos."""
    if not isinstance(m, sp.MatrixBase):
        raise ValueError(f"{nome} deve ser uma matriz, ex.: [[S11, S12], [S21, S22]]")
    if m.rows != m.cols:
        raise ValueError(f"{nome} deve ser quadrada")
    if dois and m.shape != (2, 2):
        raise ValueError(f"{nome} deve ser 2×2 (quadripolo)")
    m = sp.Matrix(m)
    if not m.free_symbols and any(sp.count_ops(x) > 4 for x in m):
        m = m.evalf(30)
    return m


def _simples(m: sp.Matrix) -> sp.Matrix:
    """simplify só em expressões pequenas (o resto já sai na forma numérica)."""
    if m.has(sp.Float):
        return m.applyfunc(lambda x: sp.expand_complex(x) if x.is_number else x)
    return sp.simplify(m) if sp.count_ops(m) <= 150 else m


def _z0(z0):
    z0 = _s(_Z0 if z0 is None else z0)
    if z0.is_number and not (z0.is_real and z0 > 0):
        raise ValueError("Z0 deve ser real e positiva")
    return z0


def _inv(m: sp.Matrix, o_que: str) -> sp.Matrix:
    if m.det() == 0:
        raise ValueError(
            f"{o_que} é singular: a conversão não existe para esta rede (ex.: linha ideal)"
        )
    return m.inv()


def _num(x) -> complex:
    v = sp.N(_s(x), 30)
    if not v.is_number:
        raise ValueError("este cálculo precisa de valores numéricos")
    return complex(v)


def _limpar(x):
    """Forma numérica compacta: sem resíduo imaginário de arredondamento."""
    x = sp.N(_s(x), 25)
    re_, im_ = x.as_real_imag()
    if abs(im_) <= 1e-20 * (1 + abs(re_)):
        return re_
    return re_ + sp.I * im_


def rede(descricao: str, formula: str, exemplo: str, referencia: str = _POZAR, **kw):
    return funcao("Redes", descricao, formula, referencia, exemplo=exemplo, **kw)


# ---------------------------------------------------------------- conversões


@rede(
    "Matriz S → matriz Z (N portas, mesma Z0 real em todas)",
    "Z = Z0·(I + S)(I − S)⁻¹",
    "s2z([[0.2, 0.5], [0.5, 0.2]])",
    f"{_POZAR}, seç. 4.3",
    sintaxe="s2z(S, [Z0=50])",
)
def s2z(S, z0=None):
    S, z0 = _matriz(S), _z0(z0)
    eye = sp.eye(S.rows)
    return _simples(z0 * (eye + S) * _inv(eye - S, "I − S"))


@rede(
    "Matriz Z → matriz S (N portas)",
    "S = (Z − Z0·I)(Z + Z0·I)⁻¹",
    "z2s([[100, 0], [0, 100]])",
    f"{_POZAR}, seç. 4.3",
    sintaxe="z2s(Z, [Z0=50])",
)
def z2s(Z, z0=None):
    Z, z0 = _matriz(Z, "Z"), _z0(z0)
    eye = sp.eye(Z.rows)
    return _simples((Z - z0 * eye) * _inv(Z + z0 * eye, "Z + Z0·I"))


@rede(
    "Matriz S → matriz Y (N portas)",
    "Y = Y0·(I − S)(I + S)⁻¹",
    "s2y([[0.2, 0.5], [0.5, 0.2]])",
    f"{_POZAR}, seç. 4.3",
    sintaxe="s2y(S, [Z0=50])",
)
def s2y(S, z0=None):
    S, z0 = _matriz(S), _z0(z0)
    eye = sp.eye(S.rows)
    return _simples((eye - S) * _inv(eye + S, "I + S") / z0)


@rede(
    "Matriz Y → matriz S (N portas)",
    "S = (I − Z0·Y)(I + Z0·Y)⁻¹",
    "y2s([[1/50, 0], [0, 1/50]])",
    f"{_POZAR}, seç. 4.3",
    sintaxe="y2s(Y, [Z0=50])",
)
def y2s(Y, z0=None):
    Y, z0 = _matriz(Y, "Y"), _z0(z0)
    eye = sp.eye(Y.rows)
    return _simples((eye - z0 * Y) * _inv(eye + z0 * Y, "I + Z0·Y"))


@rede(
    "Matriz S → ABCD (quadripolo)",
    "A = [(1+S11)(1−S22) + S12S21]/2S21; B = Z0[(1+S11)(1+S22) − S12S21]/2S21; "
    "C = [(1−S11)(1−S22) − S12S21]/(2S21·Z0); D = [(1−S11)(1+S22) + S12S21]/2S21",
    "s2abcd([[0, 1], [1, 0]])",
    f"{_POZAR}, tabela 4.2",
    sintaxe="s2abcd(S, [Z0=50])",
)
def s2abcd(S, z0=None):
    S, z0 = _matriz(S, dois=True), _z0(z0)
    s11, s12, s21, s22 = S[0, 0], S[0, 1], S[1, 0], S[1, 1]
    if s21 == 0:
        raise ValueError("S21 = 0: a rede não tem matriz ABCD")
    p = s12 * s21
    return _simples(
        sp.Matrix(
            [
                [(1 + s11) * (1 - s22) + p, z0 * ((1 + s11) * (1 + s22) - p)],
                [((1 - s11) * (1 - s22) - p) / z0, (1 - s11) * (1 + s22) + p],
            ]
        )
        / (2 * s21)
    )


@rede(
    "Matriz ABCD → S (quadripolo)",
    "S11 = (A + B/Z0 − C·Z0 − D)/Δ, S12 = 2(AD − BC)/Δ, S21 = 2/Δ, "
    "S22 = (−A + B/Z0 − C·Z0 + D)/Δ, Δ = A + B/Z0 + C·Z0 + D",
    "abcd2s([[1, 50], [0, 1]])",
    f"{_POZAR}, tabela 4.2",
    sintaxe="abcd2s(M, [Z0=50])",
)
def abcd2s(M, z0=None):
    M, z0 = _matriz(M, "ABCD", dois=True), _z0(z0)
    a, b, c, d = M[0, 0], M[0, 1], M[1, 0], M[1, 1]
    den = a + b / z0 + c * z0 + d
    return _simples(
        sp.Matrix(
            [
                [a + b / z0 - c * z0 - d, 2 * (a * d - b * c)],
                [2, -a + b / z0 - c * z0 + d],
            ]
        )
        / den
    )


@rede(
    "Matriz S → T (transferência; cascata = produto T1·T2)",
    "[a1; b1] = T·[b2; a2]: T = [[−det(S), S11], [−S22, 1]]/S21",
    "s2t([[0, 1], [1, 0]])",
    "Frickey, IEEE Trans. MTT 42(2), 1994",
)
def s2t(S):
    S = _matriz(S, dois=True)
    if S[1, 0] == 0:
        raise ValueError("S21 = 0: a rede não tem matriz T")
    return _simples(sp.Matrix([[-S.det(), S[0, 0]], [-S[1, 1], 1]]) / S[1, 0])


@rede(
    "Matriz T → S (inversa de s2t)",
    "S = [[T12, det(T)], [1, −T21]]/T22",
    "t2s([[1, 0], [0, 1]])",
    "Frickey, IEEE Trans. MTT 42(2), 1994",
)
def t2s(T):
    T = _matriz(T, "T", dois=True)
    if T[1, 1] == 0:
        raise ValueError("T22 = 0: matriz T inválida")
    return _simples(sp.Matrix([[T[0, 1], T.det()], [1, -T[1, 0]]]) / T[1, 1])


@rede(
    "ABCD de uma impedância Z em série",
    "[[1, Z], [0, 1]]",
    "abcdseries(50)",
    f"{_POZAR}, tabela 4.1",
)
def abcdseries(Z):
    return sp.Matrix([[1, _s(Z)], [0, 1]])


@rede(
    "ABCD de uma admitância Y em derivação (paralelo)",
    "[[1, 0], [Y, 1]]",
    "abcdshunt(1/50)",
    f"{_POZAR}, tabela 4.1",
)
def abcdshunt(Y):
    return sp.Matrix([[1, 0], [_s(Y), 1]])


@rede(
    "ABCD de um trecho de linha sem perdas: impedância Z0, comprimento elétrico βl (rad)",
    "[[cos βl, j·Z0·sin βl], [j·sin βl/Z0, cos βl]]",
    "abcdtl(50, pi/2)",
    f"{_POZAR}, tabela 4.1",
    angulos=(1,),
)
def abcdtl(z0, bl):
    z0, bl = _s(z0), _s(bl)
    return sp.Matrix([[sp.cos(bl), sp.I * z0 * sp.sin(bl)], [sp.I * sp.sin(bl) / z0, sp.cos(bl)]])


# ---------------------------------------------------------------- amplificadores


def _delta(S):
    return S[0, 0] * S[1, 1] - S[0, 1] * S[1, 0]


@rede(
    "Determinante Δ = S11·S22 − S12·S21 do quadripolo",
    "Δ = S11·S22 − S12·S21",
    "sdelta([[0.72∠-116°, 0.03∠57°], [2.6∠76°, 0.73∠-54°]])",
    f"{_POZAR}, seç. 12.1",
)
def sdelta(S):
    return _limpar(_delta(_matriz(S, dois=True)))


@rede(
    "Fator de estabilidade de Rollett K (estável incondicionalmente se K > 1 e |Δ| < 1)",
    "K = (1 − |S11|² − |S22|² + |Δ|²)/(2|S12·S21|)",
    "rollett([[0.72∠-116°, 0.03∠57°], [2.6∠76°, 0.73∠-54°]])",
    f"{_POZAR}, seç. 12.1",
)
def rollett(S):
    S = _matriz(S, dois=True)
    a = sp.Abs
    p = a(S[0, 1] * S[1, 0])
    if p == 0:
        raise ValueError("S12·S21 = 0: rede unilateral (K infinito)")
    return _limpar((1 - a(S[0, 0]) ** 2 - a(S[1, 1]) ** 2 + a(_delta(S)) ** 2) / (2 * p))


@rede(
    "Critério μ de Edwards-Sinsky (estável incondicionalmente se μ > 1)",
    "μ = (1 − |S11|²)/(|S22 − Δ·S11*| + |S12·S21|)",
    "stabmu([[0.72∠-116°, 0.03∠57°], [2.6∠76°, 0.73∠-54°]])",
    f"{_POZAR}, seç. 12.1",
)
def stabmu(S):
    S = _matriz(S, dois=True)
    a = sp.Abs
    num = 1 - a(S[0, 0]) ** 2
    den = a(S[1, 1] - _delta(S) * sp.conjugate(S[0, 0])) + a(S[0, 1] * S[1, 0])
    return _limpar(num / den)


@rede(
    "Coeficiente de reflexão na entrada com carga ΓL na saída",
    "Γin = S11 + S12·S21·ΓL/(1 − S22·ΓL)",
    "gammain([[0.5, 0.1], [2, 0.4]], 0.2)",
    f"{_POZAR}, seç. 12.1",
)
def gammain(S, gl):
    S, gl = _matriz(S, dois=True), _s(gl)
    return _limpar(S[0, 0] + S[0, 1] * S[1, 0] * gl / (1 - S[1, 1] * gl))


@rede(
    "Coeficiente de reflexão na saída com fonte ΓS na entrada",
    "Γout = S22 + S12·S21·ΓS/(1 − S11·ΓS)",
    "gammaout([[0.5, 0.1], [2, 0.4]], 0.2)",
    f"{_POZAR}, seç. 12.1",
)
def gammaout(S, gs):
    S, gs = _matriz(S, dois=True), _s(gs)
    return _limpar(S[1, 1] + S[0, 1] * S[1, 0] * gs / (1 - S[0, 0] * gs))


@rede(
    "Ganho de transdutor (dB) com coeficientes de reflexão ΓS (fonte) e ΓL (carga)",
    "GT = (1 − |ΓS|²)/|1 − Γin·ΓS|² · |S21|² · (1 − |ΓL|²)/|1 − S22·ΓL|²",
    "gtrans([[0.5, 0.1], [2, 0.4]], 0, 0)",
    f"{_POZAR}, seç. 12.1",
)
def gtrans(S, gs, gl):
    S, gs, gl = _matriz(S, dois=True), _s(gs), _s(gl)
    a = sp.Abs
    gin = S[0, 0] + S[0, 1] * S[1, 0] * gl / (1 - S[1, 1] * gl)
    g = (
        (1 - a(gs) ** 2) / a(1 - gin * gs) ** 2
        * a(S[1, 0]) ** 2
        * (1 - a(gl) ** 2) / a(1 - S[1, 1] * gl) ** 2
    )  # fmt: skip
    return _limpar(10 * _log10(g))


def _k_delta(S) -> tuple[float, float]:
    return _num(rollett(S)).real, abs(_num(_delta(S)))


@rede(
    "Ganho máximo (dB): MAG = |S21/S12|·(K − √(K² − 1)) se a rede for incondicionalmente "
    "estável; senão o ganho máximo estável MSG = |S21/S12|",
    "MAG = |S21/S12|(K − √(K²−1)); MSG = |S21/S12|",
    "gmax([[0.72∠-116°, 0.03∠57°], [2.6∠76°, 0.73∠-54°]])",
    f"{_POZAR}, seç. 12.3",
)
def gmax(S):
    S = _matriz(S, dois=True)
    k, d = _k_delta(S)
    razao = sp.Abs(S[1, 0] / S[0, 1])
    if k > 1 and d < 1:
        kk = _s(rollett(S))
        return _limpar(10 * _log10(razao * (kk - sp.sqrt(kk**2 - 1))))
    return _limpar(10 * _log10(razao))


def _casamento(c, b):
    raiz = sp.sqrt(b**2 - 4 * sp.Abs(c) ** 2)
    return (b - raiz) / (2 * c) if _num(b).real > 0 else (b + raiz) / (2 * c)


@rede(
    "Casamento conjugado simultâneo: {ΓS, ΓL} que dão o ganho máximo "
    "(só para redes incondicionalmente estáveis)",
    "ΓS = [B1 − √(B1² − 4|C1|²)]/2C1, B1 = 1 + |S11|² − |S22|² − |Δ|², C1 = S11 − Δ·S22*; "
    "ΓL análogo",
    "conjmatch([[0.72∠-116°, 0.03∠57°], [2.6∠76°, 0.73∠-54°]])",
    f"{_POZAR}, seç. 12.3",
)
def conjmatch(S):
    S = _matriz(S, dois=True)
    k, d = _k_delta(S)
    if not (k > 1 and d < 1):
        raise ValueError(f"rede não é incondicionalmente estável (K = {k:.4g}, |Δ| = {d:.4g})")
    a, dl = sp.Abs, _delta(S)
    s11, s22 = S[0, 0], S[1, 1]
    b1 = 1 + a(s11) ** 2 - a(s22) ** 2 - a(dl) ** 2
    b2 = 1 + a(s22) ** 2 - a(s11) ** 2 - a(dl) ** 2
    c1 = s11 - dl * sp.conjugate(s22)
    c2 = s22 - dl * sp.conjugate(s11)
    return Lista(_limpar(_casamento(c1, b1)), _limpar(_casamento(c2, b2)))


def _circulo(sii, sjj, S):
    a, dl = sp.Abs, _delta(S)
    den = a(sii) ** 2 - a(dl) ** 2
    if _num(den) == 0:
        raise ValueError("|Sii| = |Δ|: o círculo de estabilidade vira uma reta")
    centro = sp.conjugate(sii - dl * sp.conjugate(sjj)) / den
    raio = a(S[0, 1] * S[1, 0] / den)
    return Lista(_limpar(centro), _limpar(raio))


@rede(
    "Círculo de estabilidade de entrada (plano ΓS): {centro, raio}",
    "CS = (S11 − Δ·S22*)*/(|S11|² − |Δ|²), RS = |S12·S21/(|S11|² − |Δ|²)|",
    "stabcircin([[0.894∠-60.6°, 0.02∠62.4°], [3.122∠123.6°, 0.781∠-27.6°]])",
    f"{_POZAR}, seç. 12.1",
)
def stabcircin(S):
    S = _matriz(S, dois=True)
    return _circulo(S[0, 0], S[1, 1], S)


@rede(
    "Círculo de estabilidade de saída (plano ΓL): {centro, raio}",
    "CL = (S22 − Δ·S11*)*/(|S22|² − |Δ|²), RL = |S12·S21/(|S22|² − |Δ|²)|",
    "stabcircout([[0.894∠-60.6°, 0.02∠62.4°], [3.122∠123.6°, 0.781∠-27.6°]])",
    f"{_POZAR}, seç. 12.1",
)
def stabcircout(S):
    S = _matriz(S, dois=True)
    return _circulo(S[1, 1], S[0, 0], S)


# ---------------------------------------------------------------- casamento por toco


def stub_solucoes(zl: complex, z0: float) -> list[tuple[float, float, float]]:
    """Toco em paralelo (Pozar, seç. 5.2): [(d/λ, ℓ aberto/λ, ℓ curto/λ), …]."""
    import math

    rl, xl = zl.real, zl.imag
    if rl <= 0:
        raise ValueError("a carga precisa ter parte real positiva")
    if abs(rl - z0) < 1e-12 * z0:
        ts = [-xl / (2 * z0)]
    else:
        raiz = math.sqrt(rl * ((z0 - rl) ** 2 + xl**2) / z0)
        ts = [(xl + raiz) / (rl - z0), (xl - raiz) / (rl - z0)]
    y0 = 1 / z0
    saida = []
    for t in ts:
        d = math.atan(t) / (2 * math.pi)
        if d < 0:
            d += 0.5
        b = (rl**2 * t - (z0 - xl * t) * (xl + z0 * t)) / (z0 * (rl**2 + (xl + z0 * t) ** 2))
        lo = -math.atan(b / y0) / (2 * math.pi)
        lo += 0.5 if lo < 0 else 0
        if b == 0:
            ls = 0.25
        else:
            ls = math.atan(y0 / b) / (2 * math.pi)
            ls += 0.5 if ls < 0 else 0
        saida.append((d, lo, ls))
    return saida


@rede(
    "Casamento com toco em paralelo: cada linha é uma solução "
    "[d/λ da carga ao toco, comprimento do toco aberto/λ, do toco em curto/λ]",
    "t = tan βd = [XL ± √(RL((Z0−RL)² + XL²)/Z0)]/(RL − Z0); ℓ aberto = −atan(B/Y0)/2π; "
    "ℓ curto = atan(Y0/B)/2π",
    "stubmatch(60 - 80i, 50)",
    f"{_POZAR}, seç. 5.2",
    sintaxe="stubmatch(ZL, [Z0=50])",
)
def stubmatch(zl, z0=None):
    z0v = _num(_z0(z0)).real
    linhas = stub_solucoes(_num(zl), z0v)
    return sp.Matrix([[sp.Float(v, 15) for v in linha] for linha in linhas])
