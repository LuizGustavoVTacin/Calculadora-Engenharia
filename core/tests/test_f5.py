"""F5 — Matrizes, polinômios, teoria dos números, EDOs, transformadas, cálculo vetorial
e triângulos.

As conferências usam propriedades (P·D·P⁻¹ = M, L·Lᵀ = M, substituir a solução na EDO,
ida e volta das transformadas) além de valores conhecidos.
"""

import sympy as sp

from calceng.motor import Opcoes, avaliar
from calceng.sessao import Sessao


def cas(expr: str, sessao: Sessao | None = None, angulo: str = "rad"):
    """Avalia no modo CAS e devolve o objeto SymPy (sem passar pelo texto)."""
    s = sessao if sessao is not None else Sessao()
    r = avaliar(expr, Opcoes(angulo=angulo), s)
    assert r.ok, f"{expr}: {r.erro}"
    return s.ans


def texto(expr: str, **kw) -> str:
    r = avaliar(expr, Opcoes(**kw))
    assert r.ok, f"{expr}: {r.erro}"
    return r.exato


def erro(expr: str, **kw) -> str:
    r = avaliar(expr, Opcoes(**kw))
    assert not r.ok, f"{expr} deveria falhar"
    return r.erro


def aprox(a, b, tol=1e-9) -> bool:
    return abs(complex(sp.N(a)) - complex(sp.N(b))) < tol


x, y, t, s, n, z = sp.symbols("x y t s n z")


# ---------------------------------------------------------------- matrizes


def test_escalonamento_posto_nucleo():
    assert cas("rref([[1, 2, 3], [4, 5, 6]])") == sp.Matrix([[1, 0, -1], [0, 1, 2]])
    assert cas("rank([[1, 2], [2, 4]])") == 1
    N = cas("nullspace([[1, 2], [2, 4]])")
    assert sp.Matrix([[1, 2], [2, 4]]) * N == sp.zeros(2, 1)
    assert "só tem o vetor nulo" in erro("nullspace([[1, 0], [0, 1]])")


def test_inversa_adjunta():
    assert cas("inv([[1, 2], [3, 4]])") == sp.Matrix(
        [[-2, 1], [sp.Rational(3, 2), -sp.Rational(1, 2)]]
    )
    assert cas("inv(4)") == sp.Rational(1, 4)
    M = sp.Matrix([[1, 2], [3, 4]])
    assert M * cas("adj([[1, 2], [3, 4]])") == M.det() * sp.eye(2)
    assert "singular" in erro("inv([[1, 2], [2, 4]])")


def test_autovalores_e_diagonalizacao():
    assert list(cas("eigvals([[2, 1], [1, 2]])").args) == [1, 3]
    assert list(cas("eigvals([[1, 1], [0, 1]])").args) == [1, 1]  # multiplicidade
    for m in ("[[2, 1], [1, 2]]", "[[1.0, 2], [3, 4]]", "[[4, -2], [1, 1]]"):
        P, D = cas(f"eigvects({m})").args
        M = sp.Matrix(sp.sympify(m))
        assert all(aprox(a, b) for a, b in zip(P * D * P.inv(), M, strict=True))
    assert "não é diagonalizável" in erro("eigvects([[1, 1], [0, 1]])")
    assert cas("charpoly([[1, 2], [3, 4]], x)") == x**2 - 5 * x - 2


def test_decomposicoes():
    M = sp.Matrix([[0, 1], [2, 3]])
    L, U, P = cas("lu([[0, 1], [2, 3]])").args
    assert P * M == L * U
    Q, R = cas("qr([[1, 1], [1, 0]])").args
    assert sp.simplify(Q * R - sp.Matrix([[1, 1], [1, 0]])) == sp.zeros(2)
    assert sp.simplify(Q.T * Q) == sp.eye(2)
    L = cas("chol([[4, 2], [2, 3]])")
    assert L * L.T == sp.Matrix([[4, 2], [2, 3]])
    assert "positiva definida" in erro("chol([[1, 2], [2, 1]])")
    sv = cas("svd([[3, 0], [4, 5]])").args
    assert aprox(sv[0], 3 * sp.sqrt(5)) and aprox(sv[1], sp.sqrt(5))
    assert aprox(cas("cond([[3, 0], [4, 5]])"), 3)


def test_vetores_e_produtos():
    assert cas("norm([3, 4])") == 5
    assert cas("norm([1, -2, 3], 1)") == 6
    assert cas("norm([[1, 2], [3, 4]])") == sp.sqrt(30)
    assert cas("dot([1, 2, 3], [4, 5, 6])") == 32
    assert cas("cross([1, 0, 0], [0, 1, 0])") == sp.Matrix([0, 0, 1])
    assert cas("kron([[1, 2]], [[1], [1]])") == sp.Matrix([[1, 2], [1, 2]])
    assert "3 componentes" in erro("cross([1, 0], [0, 1])")


def test_exponencial_de_matriz():
    assert cas("expm([[0, 1], [-1, 0]])") == sp.Matrix(
        [[sp.cos(1), sp.sin(1)], [-sp.sin(1), sp.cos(1)]]
    )


def test_sistemas_lineares():
    assert cas("linsys([[1, 1], [1, -1]], [3, 1])") == sp.Matrix([2, 1])
    geral = cas("linsys([[1, 1], [2, 2]], [3, 6])")
    tau = sp.Symbol("τ0")
    assert geral == sp.Matrix([3 - tau, tau])
    assert "impossível" in erro("linsys([[1, 1], [2, 2]], [3, 5])")


# ---------------------------------------------------------------- polinômios e números


def test_polinomios_por_coeficientes():
    assert [complex(r) for r in cas("proot({1, -3, 2})").args] == [1, 2]
    raizes = cas("proot({1, 0, 1})").args
    assert {complex(r) for r in raizes} == {1j, -1j}
    assert list(cas("pcoeff({1, 2})").args) == [1, -3, 2]
    assert cas("polyval({1, -3, 2}, 5)") == 12
    assert list(cas("polyval({1, -3, 2}, {1, 2, 3})").args) == [0, 0, 2]
    assert list(cas("coeffs(2x^3 - x + 5, x)").args) == [2, 0, -1, 5]
    assert cas("poly2symb({1, -3, 2}, x)") == x**2 - 3 * x + 2
    assert "não é um polinômio" in erro("coeffs(sin(x), x)")


def test_funcoes_simbolicas_de_polinomios():
    assert cas("roots(x^3 - 6x^2 + 11x - 6, x)") == sp.Matrix([[1, 1], [2, 1], [3, 1]])
    assert sp.simplify(cas("apart(1/(x^2 - 1), x)") - 1 / (x**2 - 1)) == 0
    assert len(cas("apart(1/(x^2 - 1), x)").args) == 2
    assert cas("quo(x^3 + 1, x + 1, x)") == x**2 - x + 1


def test_teoria_dos_numeros():
    assert cas("factorint(360)") == sp.Matrix([[2, 3], [3, 2], [5, 1]])
    assert cas("powmod(3, 200, 13)") == pow(3, 200, 13)
    assert (cas("iquo(-17, 5)"), cas("irem(-17, 5)")) == (-4, 3)
    g, a, b = cas("iegcd(240, 46)").args
    assert g == 2 and 240 * a + 46 * b == 2
    xr, M = cas("crt({2, 3, 2}, {3, 5, 7})").args
    assert (xr, M) == (23, 105)
    assert "sem solução" in erro("crt({1, 2}, {2, 4})") or "não têm solução" in erro(
        "crt({1, 2}, {2, 4})"
    )
    assert list(cas("todigits(255, 16)").args) == [15, 15]
    assert cas("fromdigits({1, 0, 1, 1}, 2)") == 11
    assert "inválido" in erro("fromdigits({2}, 2)")


# ---------------------------------------------------------------- EDOs


def test_edo_com_apostrofo():
    assert cas("desolve(y'' + y = 0, x, y, {1, 0})") == sp.cos(x)
    geral = cas("desolve(y'' + 4y' + 4y = 0, x, y)")
    Y = sp.Function("Y")
    assert sp.simplify(sp.diff(geral, x, 2) + 4 * sp.diff(geral, x) + 4 * geral) == 0 and geral.has(
        sp.Symbol("C2")
    )
    assert cas("desolve(y' = x*y, x, y, {1})") == sp.exp(x**2 / 2)
    assert Y  # (só para ler melhor: y vira uma função de x dentro de desolve)


def test_edo_de_circuito_rc():
    # v' + v/(R·C) = 0, v(0) = V0 → V0·e^(−t/RC)
    sol = cas("desolve(v' + v/(R*C) = 0, t, v, {V0})")
    R, C, V0 = sp.symbols("R C V0")
    assert sp.simplify(sol - V0 * sp.exp(-t / (R * C))) == 0


def test_apostrofo_fora_de_desolve():
    assert "só vale dentro de desolve" in erro("y' + 1")
    assert "não permitido" in erro("'abc'")
    assert "ordem 1" in erro("desolve(y' = y, x, y, {1, 2})")
    assert "não tem derivadas" in erro("desolve(y = x, x, y)")


def test_edo_numerica():
    assert aprox(cas("odesolve(x*y, x, y, 0, 1, 1)"), sp.exp(sp.Rational(1, 2)), 1e-10)
    assert aprox(cas("odesolve(-y, x, y, 0, 1, 2)"), sp.exp(-2), 1e-10)
    # para trás (x1 < x0) e mensagens
    assert aprox(cas("odesolve(x*y, x, y, 0, 1, -1)"), sp.exp(sp.Rational(1, 2)), 1e-10)
    assert aprox(cas("odesolve(-y, x, y, 2, 1, 0)"), sp.exp(2), 1e-9)
    assert "numéricos" in erro("odesolve(x*y, x, y, a, 1, 1)")
    assert "dimensões" in erro("identity(-1)")
    assert "indefinido" in erro("gammain([[1, 1], [2, 1]], 1)")


# ---------------------------------------------------------------- transformadas


def test_laplace_ida_e_volta():
    assert cas("laplace(t*exp(-2t), t, s)") == 1 / (s + 2) ** 2
    assert cas("laplace(sin(3t))") == 3 / (s**2 + 9)
    assert cas("ilaplace(1/(s^2 + 3s + 2), s, t)") == sp.exp(-t) - sp.exp(-2 * t)
    assert cas("ilaplace(laplace(t^2*exp(-t)))") == t**2 * sp.exp(-t)


def test_fourier_convencao_engenharia():
    w = sp.Symbol("w")
    # e^(−t²) ↔ √π·e^(−ω²/4)
    assert cas("fourier(exp(-t^2), t, w)") == sp.sqrt(sp.pi) * sp.exp(-(w**2) / 4)
    assert cas("ifourier(sqrt(pi)*exp(-w^2/4), w, t)") == sp.exp(-(t**2))
    # e^(−|t|) ↔ 2/(1 + ω²)
    assert sp.simplify(cas("fourier(exp(-abs(t)), t, w)") - 2 / (1 + w**2)) == 0


def test_transformada_z():
    a = sp.Symbol("a")
    assert sp.simplify(cas("ztrans(a^n, n, z)") - z / (z - a)) == 0
    assert cas("ztrans(n, n, z)") == z / (z - 1) ** 2
    assert sp.simplify(cas("iztrans(z/(z - 1/2), z, n)") - sp.Rational(1, 2) ** n) == 0
    assert cas("iztrans(z/((z - 1)*(z - 2)), z, n)") == 2**n - 1
    assert cas("iztrans(z/(z - 1)^2, z, n)") == n
    atrasada = cas("iztrans(1/(z - 1/2), z, n)")  # atraso de uma amostra
    assert [atrasada.subs(n, k) for k in range(4)] == [0, 1, sp.Rational(1, 2), sp.Rational(1, 4)]


def test_fft():
    assert [complex(v) for v in cas("fft({1, 0, 0, 0})").args] == [1, 1, 1, 1]
    X = [complex(v) for v in cas("fft({1, 2, 3, 4})").args]
    assert X == [10, -2 + 2j, -2, -2 - 2j]
    assert [complex(v) for v in cas("ifft(fft({1, 2, 3, 4}))").args] == [1, 2, 3, 4]
    assert "numéricos" in erro("fft({a, 1})")


# ---------------------------------------------------------------- cálculo vetorial


def test_operadores_cartesianos():
    assert cas("grad(x^2*y, [x, y, z])") == sp.Matrix([2 * x * y, x**2, 0])
    assert cas("divergence([x, y, z], [x, y, z])") == 3
    assert cas("curl([-y, x, 0], [x, y, z])") == sp.Matrix([0, 0, 2])
    assert cas("laplacian(x^2 + y^2, [x, y])") == 4
    # identidades: rot(grad f) = 0 e div(rot F) = 0
    assert cas("curl(grad(x^2*y*z, [x, y, z]), [x, y, z])") == sp.zeros(3, 1)
    assert cas("divergence(curl([x*y, y*z, z*x], [x, y, z]), [x, y, z])") == 0
    assert cas("jacobian([x*y, x + y], [x, y])") == sp.Matrix([[y, x], [1, 1]])


def test_operadores_cilindricos_e_esfericos():
    r, th, rho, ph = sp.symbols("r θ ρ φ")
    # potencial de carga pontual e de linha: laplaciano nulo fora da fonte
    assert cas("lapsph(1/r, [r, θ, φ])") == 0
    assert cas("lapcyl(ln(ρ), [ρ, φ, z])") == 0
    assert cas("gradsph(1/r, [r, θ, φ])") == sp.Matrix([-1 / r**2, 0, 0])
    assert cas("divsph([1/r^2, 0, 0], [r, θ, φ])") == 0
    assert cas("divcyl([ρ, 0, 0], [ρ, φ, z])") == 2
    assert cas("curlcyl([0, ρ, 0], [ρ, φ, z])") == sp.Matrix([0, 0, 2])
    # campo uniforme ẑ em esféricas: (cos θ, −sin θ, 0); seu rotacional é zero
    assert cas("curlsph([cos(θ), -sin(θ), 0], [r, θ, φ])") == sp.zeros(3, 1)
    assert cas("gradcyl(ρ^2*cos(φ), [ρ, φ, z])") == sp.Matrix(
        [2 * rho * sp.cos(ph), -rho * sp.sin(ph), 0]
    )
    assert th  # (θ usado acima)


def test_conversoes_de_coordenadas():
    assert cas("cart2cyl(1, 1, 2)") == sp.Matrix([sp.sqrt(2), sp.pi / 4, 2])
    assert cas("cart2cyl(1, 1, 2)", angulo="deg") == sp.Matrix([sp.sqrt(2), 45, 2])
    assert cas("cyl2cart(2, 60, 1)", angulo="deg") == sp.Matrix([1, sp.sqrt(3), 1])
    assert cas("sph2cart(1, 90, 0)", angulo="deg") == sp.Matrix([1, 0, 0])
    v = cas("cart2sph(1, 1, 1)", angulo="deg")
    assert aprox(v[1], 54.735610317245345) and v[2] == 45
    r, th, ph = cas("cart2sph(1, 2, 3)")
    volta = cas(f"sph2cart({r}, {th}, {ph})")
    assert all(aprox(a, b) for a, b in zip(volta, [1, 2, 3], strict=True))


# ---------------------------------------------------------------- triângulos


def test_triangulos_determinados():
    _, _, _, A, B, C = cas("trisss(3, 4, 5)", angulo="deg").args
    assert C == 90 and aprox(A, 36.86989764584402) and aprox(A + B, 90)
    assert cas("trisas(3, 90, 4)", angulo="deg").args[2] == 5
    a, b, c, A, B, C = cas("triasa(30, 10, 60)", angulo="deg").args
    assert (a, b, c, C) == (5, 5 * sp.sqrt(3), 10, 90)
    assert list(cas("triaas(30, 60, 5)", angulo="deg").args) == list(
        cas("triasa(30, 10, 60)", angulo="deg").args
    )
    assert cas("triarea(3, 4, 5)") == 6
    assert "desigualdade triangular" in erro("trisss(1, 2, 5)")
    assert "passa de 180°" in erro("triaas(100, 90, 5)", angulo="deg")


def test_triangulo_caso_ambiguo():
    duas = cas("trissa(6, 8, 35)", angulo="deg")
    assert duas.rows == 2
    assert aprox(duas[0, 2], 10.419046742, 1e-8) and aprox(duas[1, 2], 2.68738596662, 1e-8)
    for linha in range(2):  # a soma dos ângulos é 180° e a lei dos senos vale
        a, b, c, A, B, C = duas.row(linha)
        assert aprox(A + B + C, 180)
        assert aprox(a / sp.sin(sp.rad(A)), c / sp.sin(sp.rad(C)))
    assert cas("trissa(8, 6, 35)", angulo="deg").rows == 1
    reto = cas("trissa(4, 8, 30)", angulo="deg")  # tangente: um triângulo retângulo
    assert reto.rows == 1 and reto[0, 4] == 90
    assert "curto demais" in erro("trissa(3, 8, 30)", angulo="deg")


def test_formatacao_imaginario_unitario():
    assert texto("proot({1, 0, 1})") == "{-i, i}"
    assert texto("3 - 1.0*i") == "3 - i"


def test_derivadas_no_modo_textbook():
    from calceng.latex_entrada import latex_para_texto

    assert latex_para_texto(r"y^{\prime\prime}+4y^{\prime}+4y=0") == "y'' + 4 y' + 4 y = 0"
    assert latex_para_texto(r"y''+y=0") == "y'' + y = 0"
    entrada = latex_para_texto(
        r"\operatorname{desolve}\left(y^{\prime\prime}+y=0,x,y,\left\lbrace1,0\right\rbrace\right)",
        ["desolve"],
    )
    assert cas(entrada) == sp.cos(x)


def test_angulos_em_listas_e_vetores_seguem_o_modo():
    # só as posições que são ângulos mudam de unidade
    a, b, c, A, B, C = cas("triasa(pi/6, 10, pi/3)").args
    assert (A, B, C) == (sp.pi / 6, sp.pi / 3, sp.pi / 2) and c == 10
    _, _, c, A, B, C = cas("triasa(30, 10, 60)", angulo="deg").args
    assert (A, B, C) == (30, 60, 90) and c == 10
    linhas = cas("trissa(6, 8, 35)", angulo="deg")
    assert all(linhas[i, 3] == 35 for i in range(linhas.rows))
    assert linhas[0, 0] == 6
