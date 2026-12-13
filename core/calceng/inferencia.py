"""Testes de hipótese e intervalos de confiança (como o app Inference da HP Prime).

Cauda da hipótese alternativa: −1 (μ < μ0), 0 (μ ≠ μ0, bilateral) ou 1 (μ > μ0).
Todas as contas em mpmath com 30 dígitos; os resultados são dicionários com mpf.
"""

from __future__ import annotations

import mpmath as mp

from calceng.distribuicoes import DPS, chi2_sf, t_cdf

CAUDAS = {-1: "<", 0: "≠", 1: ">"}


def _cauda(c) -> int:
    c = int(c)
    if c not in CAUDAS:
        raise ValueError("cauda: use −1 (<), 0 (≠, bilateral) ou 1 (>)")
    return c


def _conf(c) -> mp.mpf:
    c = mp.mpf(c)
    if c >= 1:  # aceita 95 como 95 %
        c = c / 100
    if not 0 < c < 1:
        raise ValueError("o nível de confiança deve estar entre 0 e 1 (ou entre 0 e 100 %)")
    return c


def _n(n, nome="n", minimo=1) -> int:
    n = mp.mpf(n)
    if n != int(n) or n < minimo:
        raise ValueError(f"{nome} deve ser inteiro ≥ {minimo}")
    return int(n)


def _positivo(v, nome) -> mp.mpf:
    v = mp.mpf(v)
    if v <= 0:
        raise ValueError(f"{nome} deve ser positivo")
    return v


def _p_normal(z, cauda) -> mp.mpf:
    if cauda == -1:
        return mp.ncdf(z)
    if cauda == 1:
        return mp.ncdf(-z)
    return 2 * mp.ncdf(-abs(z))


def _p_t(t, gl, cauda) -> mp.mpf:
    if cauda == -1:
        return t_cdf(t, gl)
    if cauda == 1:
        return t_cdf(-t, gl)
    return 2 * t_cdf(-abs(t), gl)


def z_critico(conf) -> mp.mpf:
    return mp.sqrt(2) * mp.erfinv(conf)


def t_critico(conf, gl) -> mp.mpf:
    from calceng.distribuicoes import CONTINUAS, inversa

    return inversa(CONTINUAS["t"], (1 + conf) / 2, gl)


def _teste(estat: str, valor, p, cauda, gl=None, **extra) -> dict:
    r = {"estatistica": estat, "valor": valor, "p": p, "cauda": cauda}
    if gl is not None:
        r["gl"] = gl
    r.update(extra)
    return r


# ---------------------------------------------------------------- uma amostra


def z1(media, mu0, sigma, n, cauda=0) -> dict:
    with mp.workdps(DPS):
        n, sigma, cauda = _n(n), _positivo(sigma, "σ"), _cauda(cauda)
        erro = sigma / mp.sqrt(n)
        z = (mp.mpf(media) - mp.mpf(mu0)) / erro
        return _teste("z", z, _p_normal(z, cauda), cauda, erro_padrao=erro)


def t1(media, mu0, s, n, cauda=0) -> dict:
    with mp.workdps(DPS):
        n, s, cauda = _n(n, minimo=2), _positivo(s, "s"), _cauda(cauda)
        erro = s / mp.sqrt(n)
        t = (mp.mpf(media) - mp.mpf(mu0)) / erro
        return _teste("t", t, _p_t(t, n - 1, cauda), cauda, gl=mp.mpf(n - 1), erro_padrao=erro)


def zint1(media, sigma, n, conf) -> dict:
    with mp.workdps(DPS):
        n, sigma, conf = _n(n), _positivo(sigma, "σ"), _conf(conf)
        zc = z_critico(conf)
        margem = zc * sigma / mp.sqrt(n)
        m = mp.mpf(media)
        return {"inf": m - margem, "sup": m + margem, "margem": margem, "critico": zc, "centro": m}


def tint1(media, s, n, conf) -> dict:
    with mp.workdps(DPS):
        n, s, conf = _n(n, minimo=2), _positivo(s, "s"), _conf(conf)
        tc = t_critico(conf, n - 1)
        margem = tc * s / mp.sqrt(n)
        m = mp.mpf(media)
        return {
            "inf": m - margem,
            "sup": m + margem,
            "margem": margem,
            "critico": tc,
            "gl": mp.mpf(n - 1),
            "centro": m,
        }


# ---------------------------------------------------------------- duas amostras


def z2(m1, m2, s1, s2, n1, n2, cauda=0) -> dict:
    with mp.workdps(DPS):
        n1, n2, cauda = _n(n1, "n1"), _n(n2, "n2"), _cauda(cauda)
        s1, s2 = _positivo(s1, "σ1"), _positivo(s2, "σ2")
        erro = mp.sqrt(s1**2 / n1 + s2**2 / n2)
        z = (mp.mpf(m1) - mp.mpf(m2)) / erro
        return _teste("z", z, _p_normal(z, cauda), cauda, erro_padrao=erro)


def _t2_partes(s1, s2, n1, n2, agrupado):
    n1, n2 = _n(n1, "n1", 2), _n(n2, "n2", 2)
    s1, s2 = _positivo(s1, "s1"), _positivo(s2, "s2")
    if agrupado:
        sp2 = ((n1 - 1) * s1**2 + (n2 - 1) * s2**2) / (n1 + n2 - 2)
        return mp.sqrt(sp2 * (mp.mpf(1) / n1 + mp.mpf(1) / n2)), mp.mpf(n1 + n2 - 2)
    a, b = s1**2 / n1, s2**2 / n2  # Welch-Satterthwaite
    gl = (a + b) ** 2 / (a**2 / (n1 - 1) + b**2 / (n2 - 1))
    return mp.sqrt(a + b), gl


def t2(m1, m2, s1, s2, n1, n2, cauda=0, agrupado=False) -> dict:
    with mp.workdps(DPS):
        cauda = _cauda(cauda)
        erro, gl = _t2_partes(s1, s2, n1, n2, agrupado)
        t = (mp.mpf(m1) - mp.mpf(m2)) / erro
        return _teste("t", t, _p_t(t, gl, cauda), cauda, gl=gl, erro_padrao=erro)


def zint2(m1, m2, s1, s2, n1, n2, conf) -> dict:
    with mp.workdps(DPS):
        conf = _conf(conf)
        erro = mp.sqrt(
            _positivo(s1, "σ1") ** 2 / _n(n1, "n1") + _positivo(s2, "σ2") ** 2 / _n(n2, "n2")
        )
        zc = z_critico(conf)
        d = mp.mpf(m1) - mp.mpf(m2)
        return {
            "inf": d - zc * erro,
            "sup": d + zc * erro,
            "margem": zc * erro,
            "critico": zc,
            "centro": d,
        }


def tint2(m1, m2, s1, s2, n1, n2, conf, agrupado=False) -> dict:
    with mp.workdps(DPS):
        conf = _conf(conf)
        erro, gl = _t2_partes(s1, s2, n1, n2, agrupado)
        tc = t_critico(conf, gl)
        d = mp.mpf(m1) - mp.mpf(m2)
        return {
            "inf": d - tc * erro,
            "sup": d + tc * erro,
            "margem": tc * erro,
            "critico": tc,
            "gl": gl,
            "centro": d,
        }


# ---------------------------------------------------------------- proporções


def _sucessos(x, n) -> tuple[mp.mpf, int]:
    n = _n(n)
    x = mp.mpf(x)
    if x != int(x) or not 0 <= x <= n:
        raise ValueError("o número de sucessos x deve ser inteiro entre 0 e n")
    return x, n


def prop1(x, n, p0, cauda=0) -> dict:
    with mp.workdps(DPS):
        x, n = _sucessos(x, n)
        p0, cauda = mp.mpf(p0), _cauda(cauda)
        if not 0 < p0 < 1:
            raise ValueError("p0 deve estar entre 0 e 1")
        phat = x / n
        erro = mp.sqrt(p0 * (1 - p0) / n)
        z = (phat - p0) / erro
        return _teste("z", z, _p_normal(z, cauda), cauda, phat=phat, erro_padrao=erro)


def prop2(x1, n1, x2, n2, cauda=0) -> dict:
    with mp.workdps(DPS):
        x1, n1 = _sucessos(x1, n1)
        x2, n2 = _sucessos(x2, n2)
        cauda = _cauda(cauda)
        p1, p2 = x1 / n1, x2 / n2
        pc = (x1 + x2) / (n1 + n2)
        if pc in (0, 1):
            raise ValueError("a proporção combinada é 0 ou 1: o teste não se aplica")
        erro = mp.sqrt(pc * (1 - pc) * (mp.mpf(1) / n1 + mp.mpf(1) / n2))
        z = (p1 - p2) / erro
        return _teste("z", z, _p_normal(z, cauda), cauda, phat1=p1, phat2=p2, erro_padrao=erro)


def propint1(x, n, conf) -> dict:
    with mp.workdps(DPS):
        x, n = _sucessos(x, n)
        conf = _conf(conf)
        phat = x / n
        zc = z_critico(conf)
        margem = zc * mp.sqrt(phat * (1 - phat) / n)
        return {
            "inf": phat - margem,
            "sup": phat + margem,
            "margem": margem,
            "critico": zc,
            "centro": phat,
        }


def propint2(x1, n1, x2, n2, conf) -> dict:
    with mp.workdps(DPS):
        x1, n1 = _sucessos(x1, n1)
        x2, n2 = _sucessos(x2, n2)
        conf = _conf(conf)
        p1, p2 = x1 / n1, x2 / n2
        zc = z_critico(conf)
        margem = zc * mp.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
        d = p1 - p2
        return {"inf": d - margem, "sup": d + margem, "margem": margem, "critico": zc, "centro": d}


# ---------------------------------------------------------------- qui-quadrado


def chi2_aderencia(observados: list, esperados: list) -> dict:
    """Aderência: esperados como contagens ou como probabilidades (somando 1)."""
    with mp.workdps(DPS):
        o = [mp.mpf(v) for v in observados]
        e = [mp.mpf(v) for v in esperados]
        if len(o) != len(e) or len(o) < 2:
            raise ValueError(
                "observados e esperados: listas do mesmo tamanho, com 2 ou mais classes"
            )
        if any(v < 0 for v in o) or any(v <= 0 for v in e):
            raise ValueError("observados ≥ 0 e esperados > 0")
        total = sum(o)
        if abs(sum(e) - 1) < mp.mpf(10) ** -12:
            e = [v * total for v in e]
        chi2 = sum((a - b) ** 2 / b for a, b in zip(o, e, strict=True))
        gl = mp.mpf(len(o) - 1)
        return _teste("χ²", chi2, chi2_sf(chi2, gl), 1, gl=gl, esperados=e)


def chi2_independencia(tabela: list[list]) -> dict:
    with mp.workdps(DPS):
        m = [[mp.mpf(v) for v in linha] for linha in tabela]
        if len(m) < 2 or len(m[0]) < 2 or any(len(linha) != len(m[0]) for linha in m):
            raise ValueError("a tabela de contingência precisa de pelo menos 2×2")
        if any(v < 0 for linha in m for v in linha):
            raise ValueError("as contagens não podem ser negativas")
        linhas = [sum(linha) for linha in m]
        colunas = [sum(c) for c in zip(*m, strict=True)]
        total = sum(linhas)
        if 0 in linhas or 0 in colunas:
            raise ValueError("há uma linha ou coluna só de zeros")
        esp = [[li * cj / total for cj in colunas] for li in linhas]
        chi2 = sum(
            (m[i][j] - esp[i][j]) ** 2 / esp[i][j] for i in range(len(m)) for j in range(len(m[0]))
        )
        gl = mp.mpf((len(m) - 1) * (len(m[0]) - 1))
        return _teste("χ²", chi2, chi2_sf(chi2, gl), 1, gl=gl, esperados=esp)


# ---------------------------------------------------------------- regressão


def _inclinacao(x: list, y: list):
    if len(x) != len(y):
        raise ValueError("X e Y devem ter o mesmo tamanho")
    n = len(x)
    if n < 3:
        raise ValueError("a inferência sobre a inclinação precisa de pelo menos 3 pontos")
    x = [mp.mpf(v) for v in x]
    y = [mp.mpf(v) for v in y]
    mx, my = sum(x) / n, sum(y) / n
    sxx = sum((a - mx) ** 2 for a in x)
    if sxx == 0:
        raise ValueError("todos os X são iguais")
    sxy = sum((a - mx) * (b - my) for a, b in zip(x, y, strict=True))
    b = sxy / sxx
    a = my - b * mx
    sse = sum((yi - a - b * xi) ** 2 for xi, yi in zip(x, y, strict=True))
    s = mp.sqrt(sse / (n - 2))
    return b, a, s / mp.sqrt(sxx), mp.mpf(n - 2), s


def inclinacao_teste(x: list, y: list, cauda=0) -> dict:
    with mp.workdps(DPS):
        cauda = _cauda(cauda)
        b, a, erro, gl, s = _inclinacao(x, y)
        if erro == 0:
            raise ValueError("os pontos estão exatamente sobre uma reta (erro padrão zero)")
        t = b / erro
        return _teste(
            "t",
            t,
            _p_t(t, gl, cauda),
            cauda,
            gl=gl,
            inclinacao=b,
            intercepto=a,
            erro_padrao=erro,
            s=s,
        )


def inclinacao_intervalo(x: list, y: list, conf) -> dict:
    with mp.workdps(DPS):
        conf = _conf(conf)
        b, a, erro, gl, _ = _inclinacao(x, y)
        tc = t_critico(conf, gl)
        return {
            "inf": b - tc * erro,
            "sup": b + tc * erro,
            "margem": tc * erro,
            "critico": tc,
            "gl": gl,
            "centro": b,
        }
