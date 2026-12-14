"""Cálculo além de diff, integrate e limit: Taylor, reta tangente, pontos críticos, máximos e
mínimos, comprimento de arco, áreas e volumes de revolução, integrais múltiplas, integração e
derivação numéricas, derivada implícita, derivada direcional, hessiana e série de Fourier.

A variável é sempre um nome sem valor (x, t…). As integrais tentam a forma fechada; quando o
SymPy não acha, sai o valor numérico (se os limites forem números).
"""

from __future__ import annotations

import mpmath
import sympy as sp

from calceng.lista import Lista
from calceng.registro import funcao

_s = sp.sympify


def calc(descricao: str, exemplo: str, formula: str = "", **kw):
    return funcao("Cálculo", descricao, formula, exemplo=exemplo, **kw)


def _var(v, nome: str = "a variável") -> sp.Symbol:
    if not isinstance(v, sp.Symbol):
        raise ValueError(f"{nome} deve ser um nome sem valor definido, como x")
    return v


def _real(v, nome: str):
    v = _s(v)
    if not (v.is_number and v.is_real):
        raise ValueError(f"{nome} deve ser um número real")
    return v


def _inteiro(v, nome: str, minimo: int = 1) -> int:
    v = _s(v)
    if not (v.is_number and v.is_integer and v >= minimo):
        raise ValueError(f"{nome} deve ser um inteiro ≥ {minimo}")
    return int(v)


def _vetor(v, nome: str) -> list:
    if isinstance(v, Lista):
        return list(v.args)
    if isinstance(v, sp.MatrixBase) and 1 in v.shape:
        return list(v)
    raise ValueError(f"{nome} deve ser um vetor, ex.: [x, y]")


def _variaveis(v) -> list[sp.Symbol]:
    vs = _vetor(v, "as variáveis")
    if not all(isinstance(x, sp.Symbol) for x in vs):
        raise ValueError("as variáveis devem ser nomes sem valor definido, ex.: [x, y]")
    return vs


def _integrar(f, *limites):
    """Integral definida: forma fechada se houver; senão, valor numérico."""
    r = sp.integrate(f, *limites)
    if not r.has(sp.Integral):
        return sp.simplify(r)
    if r.free_symbols:
        raise ValueError("não encontrei a integral em forma fechada")
    return sp.Integral(f, *limites).evalf(20)


def _funcao_numerica(f, x: sp.Symbol):
    f = _s(f)
    if f.free_symbols - {x}:
        nomes = ", ".join(sorted(str(s) for s in f.free_symbols - {x}))
        raise ValueError(f"variável sem valor: {nomes}")
    return sp.lambdify(x, f, modules="mpmath")


# ---------------------------------------------------------------- séries e retas


@calc(
    "Polinômio de Taylor de grau n em torno de a (sem o termo O)",
    "taylor(exp(x), x, 0, 4)",
    "Σ f⁽ᵏ⁾(a)·(x − a)ᵏ/k!, k = 0…n",
    sintaxe="taylor(f, x, [a=0], [n=5])",
)
def taylor(f, x, a=0, n=5):
    x, n = _var(x), _inteiro(n, "n", 0)
    return sp.series(_s(f), x, _s(a), n + 1).removeO()


@calc(
    "Reta tangente ao gráfico de f em x = a",
    "tangent(x^2, x, 1)",
    "y = f(a) + f′(a)·(x − a)",
)
def tangent(f, x, a):
    x, f, a = _var(x), _s(f), _s(a)
    return sp.expand(f.subs(x, a) + sp.diff(f, x).subs(x, a) * (x - a))


@calc(
    "Reta normal ao gráfico de f em x = a",
    "normalline(x^2, x, 1)",
    "y = f(a) − (x − a)/f′(a)",
)
def normalline(f, x, a):
    x, f, a = _var(x), _s(f), _s(a)
    m = sp.diff(f, x).subs(x, a)
    if m == 0:
        raise ValueError("a tangente é horizontal: a normal é a reta vertical x = a")
    return sp.expand(f.subs(x, a) - (x - a) / m)


@calc(
    "Derivada de ordem n calculada no ponto x = a",
    "diffat(x^3, x, 2)",
    "f⁽ⁿ⁾(a)",
    sintaxe="diffat(f, x, a, [n=1])",
)
def diffat(f, x, a, n=1):
    x = _var(x)
    return sp.simplify(sp.diff(_s(f), x, _inteiro(n, "n")).subs(x, _s(a)))


@calc(
    "Limite lateral pela esquerda (x → a⁻)",
    "limitl(1/x, x, 0)",
)
def limitl(f, x, a):
    return sp.limit(_s(f), _var(x), _s(a), "-")


@calc(
    "Limite lateral pela direita (x → a⁺)",
    "limitr(1/x, x, 0)",
)
def limitr(f, x, a):
    return sp.limit(_s(f), _var(x), _s(a), "+")


@calc(
    "Derivada dy/dx de uma relação implícita F(x, y) = 0 (ou equação)",
    "implicitdiff(x^2 + y^2 = 25, x, y)",
    "dy/dx = −Fx/Fy",
    sintaxe="implicitdiff(equação, x, y, [n=1])",
)
def implicitdiff(eq, x, y, n=1):
    x, y = _var(x), _var(y, "y")
    f = eq.lhs - eq.rhs if isinstance(eq, sp.Equality) else _s(eq)
    return sp.simplify(sp.idiff(f, y, x, _inteiro(n, "n")))


# ---------------------------------------------------------------- extremos


def _raizes_reais(expr, x, intervalo=sp.S.Reals) -> list:
    sol = sp.solveset(expr, x, intervalo)
    if isinstance(sol, sp.FiniteSet):
        return sorted(sol, key=lambda v: float(sp.N(v)))
    if sol is sp.S.EmptySet:
        return []
    raise ValueError("infinitos pontos (ou sem forma fechada): use fmin/fmax num intervalo")


@calc(
    "Pontos críticos de f: uma linha [x, f(x), tipo] por ponto. tipo: 1 = mínimo local, "
    "−1 = máximo local, 0 = nem um nem outro (ou inconclusivo)",
    "critpoints(x^3 - 3x, x)",
    "f′(x) = 0; o sinal de f′ antes e depois decide o tipo",
)
def critpoints(f, x):
    x, f = _var(x), _s(f)
    d1 = sp.diff(f, x)
    pontos = _raizes_reais(d1, x)
    if not pontos:
        raise ValueError("f não tem pontos críticos reais")
    linhas = []
    for k, p in enumerate(pontos):
        # o sinal de f′ a meio caminho dos pontos críticos vizinhos
        antes = (pontos[k - 1] + p) / 2 if k else p - 1
        depois = (p + pontos[k + 1]) / 2 if k + 1 < len(pontos) else p + 1
        sa, sd = sp.sign(sp.N(d1.subs(x, antes))), sp.sign(sp.N(d1.subs(x, depois)))
        tipo = 1 if (sa < 0 and sd > 0) else -1 if (sa > 0 and sd < 0) else 0
        linhas.append([p, sp.simplify(f.subs(x, p)), sp.Integer(tipo)])
    return sp.Matrix(linhas)


@calc(
    "Pontos de inflexão de f (onde f″ troca de sinal): lista dos x",
    "inflection(x^3 - 3x^2, x)",
    "f″(x) = 0 com troca de sinal",
)
def inflection(f, x):
    x = _var(x)
    d2 = sp.diff(_s(f), x, 2)
    pontos = _raizes_reais(d2, x)
    saida = []
    for k, p in enumerate(pontos):
        antes = (pontos[k - 1] + p) / 2 if k else p - 1
        depois = (p + pontos[k + 1]) / 2 if k + 1 < len(pontos) else p + 1
        if sp.sign(sp.N(d2.subs(x, antes))) * sp.sign(sp.N(d2.subs(x, depois))) < 0:
            saida.append(p)
    return Lista(*saida)


def _extremo(f, x, a, b, maior: bool) -> Lista:
    x, f = _var(x), _s(f)
    a, b = _real(a, "a"), _real(b, "b")
    if a >= b:
        raise ValueError("use a < b")
    escolher = max if maior else min
    try:
        candidatos = [a, b] + _raizes_reais(sp.diff(f, x), x, sp.Interval(a, b))
        valores = [(sp.simplify(f.subs(x, c)), c) for c in candidatos]
        reais = [(v, c) for v, c in valores if v.is_real and v.is_finite]
        if reais:
            v, c = escolher(reais, key=lambda vc: float(sp.N(vc[0])))
            return Lista(c, v)
    except (ValueError, NotImplementedError):
        pass
    # sem forma fechada: varredura e refino pela seção áurea
    g = _funcao_numerica(f, x)
    sinal = -1 if maior else 1
    with mpmath.workdps(20):
        lo, hi = mpmath.mpf(sp.N(a, 20)), mpmath.mpf(sp.N(b, 20))
        n = 2000
        xs = [lo + (hi - lo) * k / n for k in range(n + 1)]
        ys = [sinal * mpmath.re(g(v)) for v in xs]
        k = min(range(n + 1), key=ys.__getitem__)
        esq, dir_ = xs[max(k - 1, 0)], xs[min(k + 1, n)]
        fi = (mpmath.sqrt(5) - 1) / 2
        for _ in range(80):
            c, d = dir_ - fi * (dir_ - esq), esq + fi * (dir_ - esq)
            if sinal * mpmath.re(g(c)) < sinal * mpmath.re(g(d)):
                dir_ = d
            else:
                esq = c
        xm = (esq + dir_) / 2
        return Lista(sp.Float(xm, 15), sp.Float(mpmath.re(g(xm)), 15))


@calc(
    "Mínimo de f no intervalo [a, b]: {x, f(x)}",
    "fmin(x^2 - 4x, x, 0, 5)",
    "compara os extremos do intervalo e os pontos críticos",
)
def fmin(f, x, a, b):
    return _extremo(f, x, a, b, False)


@calc(
    "Máximo de f no intervalo [a, b]: {x, f(x)}",
    "fmax(x*exp(-x), x, 0, 5)",
    "compara os extremos do intervalo e os pontos críticos",
)
def fmax(f, x, a, b):
    return _extremo(f, x, a, b, True)


@calc(
    "Curvatura do gráfico de f (em x, ou no ponto a)",
    "curvature(x^2, x, 0)",
    "κ = |f″| / (1 + f′²)^(3/2)",
    sintaxe="curvature(f, x, [a])",
)
def curvature(f, x, a=None):
    x, f = _var(x), _s(f)
    k = sp.Abs(sp.diff(f, x, 2)) / (1 + sp.diff(f, x) ** 2) ** sp.Rational(3, 2)
    return sp.simplify(k if a is None else k.subs(x, _s(a)))


# ---------------------------------------------------------------- aplicações da integral


@calc(
    "Comprimento do gráfico de f de a até b",
    "arclen(x^2, x, 0, 1)",
    "L = ∫ √(1 + f′²) dx",
)
def arclen(f, x, a, b):
    x = _var(x)
    return _integrar(sp.sqrt(1 + sp.diff(_s(f), x) ** 2), (x, a, b))


@calc(
    "Valor médio de f em [a, b]",
    "avgvalue(sin(x), x, 0, pi)",
    "1/(b − a) · ∫ f dx",
)
def avgvalue(f, x, a, b):
    x, a, b = _var(x), _s(a), _s(b)
    if a == b:
        raise ValueError("use a ≠ b")
    return sp.simplify(_integrar(_s(f), (x, a, b)) / (b - a))


@calc(
    "Área entre as curvas f e g de a até b (conta como positiva dos dois lados)",
    "areabetween(x, x^2, x, 0, 2)",
    "A = ∫ |f − g| dx",
)
def areabetween(f, g, x, a, b):
    x, d = _var(x), _s(f) - _s(g)
    a, b = _real(a, "a"), _real(b, "b")
    if a > b:
        a, b = b, a
    try:
        cortes = [c for c in _raizes_reais(d, x, sp.Interval(a, b)) if a < c < b]
        pontos = [a, *cortes, b]
        partes = [sp.integrate(d, (x, p, q)) for p, q in zip(pontos, pontos[1:], strict=False)]
        if not any(p.has(sp.Integral) for p in partes):
            return sp.simplify(sp.Add(*[sp.Abs(p) for p in partes]))
    except (ValueError, NotImplementedError):
        pass
    g_num = _funcao_numerica(d, x)
    with mpmath.workdps(20):
        lo, hi = mpmath.mpf(sp.N(a, 20)), mpmath.mpf(sp.N(b, 20))
        malha = [lo + (hi - lo) * k / 64 for k in range(65)]
        return sp.Float(mpmath.quad(lambda v: abs(g_num(v)), malha), 15)


@calc(
    "Volume do sólido gerado ao girar f em torno do eixo x (discos), de a até b",
    "volrev(sqrt(x), x, 0, 4)",
    "V = π·∫ f² dx",
)
def volrev(f, x, a, b):
    x = _var(x)
    return sp.simplify(sp.pi * _integrar(_s(f) ** 2, (x, a, b)))


@calc(
    "Volume do sólido gerado ao girar f em torno do eixo y (cascas), de a até b",
    "volshell(x^2, x, 0, 2)",
    "V = 2π·∫ x·f dx",
)
def volshell(f, x, a, b):
    x = _var(x)
    return sp.simplify(2 * sp.pi * _integrar(x * _s(f), (x, a, b)))


@calc(
    "Área da superfície gerada ao girar f em torno do eixo x, de a até b",
    "surfrev(x, x, 0, 1)",
    "S = 2π·∫ f·√(1 + f′²) dx",
)
def surfrev(f, x, a, b):
    x, f = _var(x), _s(f)
    return sp.simplify(2 * sp.pi * _integrar(f * sp.sqrt(1 + sp.diff(f, x) ** 2), (x, a, b)))


@calc(
    "Integral dupla: primeiro em x (de a até b, que podem depender de y), depois em y",
    "dblint(x*y, x, 0, y, y, 0, 1)",
    "∫_c^d ∫_a^b f dx dy",
    sintaxe="dblint(f, x, a, b, y, c, d)",
)
def dblint(f, x, a, b, y, c, d):
    x, y = _var(x), _var(y, "y")
    return _integrar(_s(f), (x, a, b), (y, c, d))


@calc(
    "Integral tripla: em x, depois em y, depois em z",
    "tplint(x*y*z, x, 0, 1, y, 0, 2, z, 0, 3)",
    "∫∫∫ f dx dy dz",
    sintaxe="tplint(f, x, a, b, y, c, d, z, e, g)",
)
def tplint(f, x, a, b, y, c, d, z, e, g):
    x, y, z = _var(x), _var(y, "y"), _var(z, "z")
    return _integrar(_s(f), (x, a, b), (y, c, d), (z, e, g))


@calc(
    "Convolução causal de f e g (ambas funções de t, nulas para t < 0)",
    "convolve(exp(-t), exp(-2t), t)",
    "(f ∗ g)(t) = ∫₀ᵗ f(τ)·g(t − τ) dτ",
)
def convolve(f, g, t):
    t = _var(t, "t")
    tau = sp.Symbol("tau_", positive=True)
    tp = sp.Symbol(t.name, positive=True)
    r = sp.integrate(_s(f).subs(t, tau) * _s(g).subs(t, tp - tau), (tau, 0, tp))
    if r.has(sp.Integral):
        raise ValueError("não encontrei a convolução em forma fechada")
    return sp.simplify(r).subs(tp, t)


# ---------------------------------------------------------------- métodos numéricos


@calc(
    "Integral numérica de f de a até b (quadratura de alta precisão)",
    "nint(exp(-x^2), x, 0, 2)",
)
def nint(f, x, a, b):
    x = _var(x)
    g = _funcao_numerica(f, x)
    a, b = _s(a), _s(b)
    if not (a.is_number and b.is_number):
        raise ValueError("os limites devem ser números")
    with mpmath.workdps(25):
        r = mpmath.quad(g, [mpmath.mpmathify(sp.N(a, 25)), mpmath.mpmathify(sp.N(b, 25))])
        return sp.Float(mpmath.re(r), 15) if mpmath.im(r) == 0 else sp.N(sp.sympify(r), 15)


def _malha(f, x, a, b, n):
    x = _var(x)
    n = _inteiro(n, "n")
    if n > 100_000:
        raise ValueError("n grande demais (máximo 100000)")
    a, b = _s(a), _s(b)
    return x, _s(f), a, (b - a) / n, n


@calc(
    "Soma de Riemann com n retângulos. tipo: −1 = esquerda, 0 = ponto médio, 1 = direita",
    "riemann(x^2, x, 0, 1, 4)",
    "Σ f(xk)·Δx",
    sintaxe="riemann(f, x, a, b, n, [tipo=0])",
)
def riemann(f, x, a, b, n, tipo=0):
    x, f, a, h, n = _malha(f, x, a, b, n)
    desloc = {-1: 0, 0: sp.Rational(1, 2), 1: 1}.get(int(_s(tipo)))
    if desloc is None:
        raise ValueError("tipo: −1 (esquerda), 0 (ponto médio) ou 1 (direita)")
    return sp.simplify(h * sp.Add(*[f.subs(x, a + (k + desloc) * h) for k in range(n)]))


@calc(
    "Regra dos trapézios com n subintervalos",
    "trapz(x^2, x, 0, 1, 4)",
    "h·[f(a)/2 + f(x1) + … + f(b)/2]",
)
def trapz(f, x, a, b, n):
    x, f, a, h, n = _malha(f, x, a, b, n)
    ys = [f.subs(x, a + k * h) for k in range(n + 1)]
    return sp.simplify(h * (ys[0] / 2 + sp.Add(*ys[1:-1]) + ys[-1] / 2))


@calc(
    "Regra de Simpson 1/3 com n subintervalos (n par)",
    "simpson(x^4, x, 0, 1, 4)",
    "h/3·[f(a) + 4f(x1) + 2f(x2) + … + f(b)]",
)
def simpson(f, x, a, b, n):
    x, f, a, h, n = _malha(f, x, a, b, n)
    if n % 2:
        raise ValueError("n deve ser par na regra de Simpson")
    ys = [f.subs(x, a + k * h) for k in range(n + 1)]
    return sp.simplify(h / 3 * (ys[0] + ys[-1] + 4 * sp.Add(*ys[1:-1:2]) + 2 * sp.Add(*ys[2:-1:2])))


@calc(
    "Método de Newton: as n aproximações sucessivas da raiz de f a partir de x0",
    "newton(x^2 - 2, x, 1, 4)",
    "x_{k+1} = x_k − f(x_k)/f′(x_k)",
    sintaxe="newton(f, x, x0, [n=5])",
)
def newton(f, x, x0, n=5):
    x, f = _var(x), _s(f)
    n = _inteiro(n, "n")
    if n > 100:
        raise ValueError("n grande demais (máximo 100)")
    g = _funcao_numerica(f / sp.diff(f, x), x)
    with mpmath.workdps(30):
        v = mpmath.mpmathify(sp.N(_real(x0, "x0"), 30))
        saida = []
        for _ in range(n):
            try:
                v = v - g(v)
            except ZeroDivisionError as exc:
                raise ValueError("a derivada se anulou: tente outro x0") from exc
            saida.append(sp.Float(mpmath.re(v), 15))
        return Lista(*saida)


# ---------------------------------------------------------------- várias variáveis


def _ponto(v, n: int, nome: str = "o ponto") -> list:
    p = _vetor(v, nome)
    if len(p) != n:
        raise ValueError(f"{nome} deve ter {n} coordenadas")
    return p


@calc(
    "Derivada direcional de f no ponto P, na direção do vetor v (normalizado)",
    "dirderiv(x^2*y, [x, y], [1, 2], [3, 4])",
    "D_u f = ∇f(P)·v/|v|",
    sintaxe="dirderiv(f, [x, y], P, v)",
)
def dirderiv(f, variaveis, ponto, direcao):
    vs = _variaveis(variaveis)
    p, v = _ponto(ponto, len(vs)), _ponto(direcao, len(vs), "a direção")
    norma = sp.sqrt(sp.Add(*[c**2 for c in v]))
    if norma == 0:
        raise ValueError("a direção não pode ser o vetor nulo")
    onde = dict(zip(vs, p, strict=True))
    grad = [sp.diff(_s(f), s).subs(onde) for s in vs]
    return sp.simplify(sp.Add(*[g * c for g, c in zip(grad, v, strict=True)]) / norma)


@calc(
    "Matriz hessiana de f (segundas derivadas)",
    "hessian(x^2*y + y^3, [x, y])",
    "H[i, j] = ∂²f/∂xi∂xj",
)
def hessian(f, variaveis):
    return sp.hessian(_s(f), _variaveis(variaveis))


@calc(
    "Plano tangente à superfície z = f(x, y) no ponto (a, b): a expressão de z",
    "tangentplane(x^2 + y^2, [x, y], [1, 1])",
    "z = f(P) + fx(P)·(x − a) + fy(P)·(y − b)",
)
def tangentplane(f, variaveis, ponto):
    vs = _variaveis(variaveis)
    p = _ponto(ponto, len(vs))
    onde = dict(zip(vs, p, strict=True))
    f = _s(f)
    return sp.expand(
        f.subs(onde)
        + sp.Add(*[sp.diff(f, s).subs(onde) * (s - c) for s, c in zip(vs, p, strict=True)])
    )


@calc(
    "Pontos críticos de f(x, y): uma linha [x, y, f, tipo] por ponto. tipo: 1 = mínimo, "
    "−1 = máximo, 0 = sela, 2 = inconclusivo (teste da hessiana)",
    "critpoints2(x^3 - 3x + y^2, [x, y])",
    "∇f = 0; D = fxx·fyy − fxy²",
)
def critpoints2(f, variaveis):
    vs = _variaveis(variaveis)
    if len(vs) != 2:
        raise ValueError("use duas variáveis, ex.: [x, y]")
    f = _s(f)
    sol = sp.solve([sp.diff(f, v) for v in vs], vs, dict=True)
    linhas = []
    for s in sol:
        if len(s) != 2 or not all(v.is_real for v in s.values()):
            continue
        fxx, fyy, fxy = (sp.diff(f, a, b).subs(s) for a, b in ((vs[0],) * 2, (vs[1],) * 2, vs))
        d = sp.simplify(fxx * fyy - fxy**2)
        tipo = 0 if d < 0 else 2 if d == 0 else (1 if fxx > 0 else -1)
        linhas.append([s[vs[0]], s[vs[1]], sp.simplify(f.subs(s)), sp.Integer(tipo)])
    if not linhas:
        raise ValueError("não encontrei pontos críticos reais isolados")
    return sp.Matrix(linhas)


# ---------------------------------------------------------------- Fourier


@calc(
    "Soma parcial (n harmônicos) da série de Fourier de f no intervalo [−L, L]",
    "fourierseries(x, x, 3)",
    "a0/2 + Σ [ak·cos(kπx/L) + bk·sin(kπx/L)]",
    sintaxe="fourierseries(f, x, n, [L=π])",
)
def fourierseries(f, x, n, L=None):  # noqa: N803  (L é o nome usual do meio período)
    x, f = _var(x), _s(f)
    n = _inteiro(n, "n", 0)
    if n > 50:
        raise ValueError("n grande demais (máximo 50)")
    meio = sp.pi if L is None else _s(L)
    if not (meio.is_number and meio > 0):
        raise ValueError("L deve ser um número positivo")
    soma = sp.integrate(f, (x, -meio, meio)) / (2 * meio)
    for k in range(1, n + 1):
        w = k * sp.pi / meio
        ak = sp.integrate(f * sp.cos(w * x), (x, -meio, meio)) / meio
        bk = sp.integrate(f * sp.sin(w * x), (x, -meio, meio)) / meio
        soma += ak * sp.cos(w * x) + bk * sp.sin(w * x)
    if soma.has(sp.Integral):
        raise ValueError("não encontrei os coeficientes em forma fechada")
    return sp.simplify(soma)
