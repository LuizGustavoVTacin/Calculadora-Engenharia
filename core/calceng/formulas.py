"""Biblioteca de fórmulas para o Solve: preencha todas as variáveis menos uma e
resolva para a que falta, qualquer que seja ela (como o app Solve da HP Prime).

As equações usam a sintaxe da própria calculadora (log = base 10).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from functools import cache

import sympy as sp

from calceng.formatacao import imprimir
from calceng.motor import Opcoes, _interpretar, _namespace, _simplificar
from calceng.sessao import Sessao


@dataclass(frozen=True)
class Var:
    nome: str
    descricao: str
    unidade: str = ""
    latex: str = ""
    positiva: bool = True  # restringe a busca a soluções positivas


@dataclass(frozen=True)
class Formula:
    id: str
    nome: str
    categoria: str
    equacao: str
    latex: str
    variaveis: tuple[Var, ...]
    exemplo: dict[str, str] = field(default_factory=dict)  # valores de teste (todas menos a 1ª)
    referencia: str = ""


_P = dict(unidade="dBm", positiva=False)
_G = dict(unidade="dBi", positiva=False)

FORMULAS: dict[str, Formula] = {
    f.id: f
    for f in [
        Formula(
            "friis", "Equação de Friis (potência recebida)", "Enlace",
            "Pr = Pt + Gt + Gr - 20*log(4*pi*d*f/c0)",
            r"P_r = P_t + G_t + G_r - 20\log_{10}\!\left(\frac{4\pi d f}{c_0}\right)",
            (Var("Pr", "Potência recebida", latex="P_r", **_P),
             Var("Pt", "Potência transmitida", latex="P_t", **_P),
             Var("Gt", "Ganho da antena transmissora", latex="G_t", **_G),
             Var("Gr", "Ganho da antena receptora", latex="G_r", **_G),
             Var("d", "Distância", "m"),
             Var("f", "Frequência", "Hz")),
            {"Pt": "20", "Gt": "12", "Gr": "3", "d": "1k", "f": "2.4G"},
        ),
        Formula(
            "fspl", "Perda no espaço livre", "Enlace",
            "L = 20*log(4*pi*d*f/c0)",
            r"L = 20\log_{10}\!\left(\frac{4\pi d f}{c_0}\right)",
            (Var("L", "Perda", "dB", "L"), Var("d", "Distância", "m"), Var("f", "Frequência", "Hz")),
            {"d": "10k", "f": "900M"},
        ),
        Formula(
            "eirp", "EIRP", "Enlace",
            "EIRP = Pt + Gt - Lc",
            r"\mathrm{EIRP} = P_t + G_t - L_c",
            (Var("EIRP", "Potência isotrópica equivalente irradiada", latex=r"\mathrm{EIRP}", **_P),
             Var("Pt", "Potência do transmissor", latex="P_t", **_P),
             Var("Gt", "Ganho da antena", latex="G_t", **_G),
             Var("Lc", "Perdas de cabos e conectores", "dB", "L_c", positiva=False)),
            {"Pt": "30", "Gt": "15", "Lc": "2"},
        ),
        Formula(
            "fresnel", "Raio da zona de Fresnel", "Enlace",
            "r = sqrt(n*c0/f*d1*d2/(d1 + d2))",
            r"r_n = \sqrt{\frac{n\,\lambda\,d_1 d_2}{d_1 + d_2}},\quad \lambda = c_0/f",
            (Var("r", "Raio da zona", "m", "r_n"), Var("n", "Número da zona", "", "n"),
             Var("f", "Frequência", "Hz"), Var("d1", "Distância à antena 1", "m", "d_1"),
             Var("d2", "Distância à antena 2", "m", "d_2")),
            {"n": "1", "f": "5.8G", "d1": "2k", "d2": "3k"},
        ),
        Formula(
            "horizonte", "Horizonte de rádio", "Enlace",
            "d = sqrt(2*k*Rearth*h)",
            r"d = \sqrt{2 k R h}",
            (Var("d", "Distância ao horizonte", "m"), Var("k", "Fator de Terra efetiva (4/3 padrão)", "", "k"),
             Var("h", "Altura da antena", "m")),
            {"k": "4/3", "h": "30"},
        ),
        Formula(
            "lambda", "Comprimento de onda", "RF",
            "λ = c0/(f*sqrt(εr))",
            r"\lambda = \frac{c_0}{f\sqrt{\varepsilon_r}}",
            (Var("λ", "Comprimento de onda", "m", r"\lambda"), Var("f", "Frequência", "Hz"),
             Var("εr", "Permissividade relativa", "", r"\varepsilon_r")),
            {"f": "2.4G", "εr": "4.4"},
        ),
        Formula(
            "vswr", "VSWR e coeficiente de reflexão", "RF",
            "VSWR = (1 + Γ)/(1 - Γ)",
            r"\mathrm{VSWR} = \frac{1 + |\Gamma|}{1 - |\Gamma|}",
            (Var("VSWR", "Relação de onda estacionária", "", r"\mathrm{VSWR}"),
             Var("Γ", "Módulo do coeficiente de reflexão", "", r"|\Gamma|")),
            {"Γ": "0.2"},
        ),
        Formula(
            "rl", "Perda de retorno", "RF",
            "RL = -20*log(Γ)",
            r"RL = -20\log_{10}|\Gamma|",
            (Var("RL", "Perda de retorno", "dB", "RL"), Var("Γ", "Módulo do coeficiente de reflexão", "", r"|\Gamma|")),
            {"Γ": "0.1"},
        ),
        Formula(
            "pelicular", "Profundidade pelicular", "RF",
            "δ = 1/sqrt(pi*f*mu0*μr*σ)",
            r"\delta = \frac{1}{\sqrt{\pi f \mu_0 \mu_r \sigma}}",
            (Var("δ", "Profundidade pelicular", "m", r"\delta"), Var("f", "Frequência", "Hz"),
             Var("μr", "Permeabilidade relativa", "", r"\mu_r"), Var("σ", "Condutividade", "S/m", r"\sigma")),
            {"f": "1G", "μr": "1", "σ": "5.8e7"},
        ),
        Formula(
            "qwt", "Transformador de quarto de onda", "Linhas",
            "Z0 = sqrt(Zin*ZL)",
            r"Z_0 = \sqrt{Z_{in} Z_L}",
            (Var("Z0", "Impedância do transformador", "Ω", "Z_0"), Var("Zin", "Impedância de entrada", "Ω", "Z_{in}"),
             Var("ZL", "Impedância da carga", "Ω", "Z_L")),
            {"Zin": "50", "ZL": "100"},
        ),
        Formula(
            "coax", "Cabo coaxial", "Linhas",
            "Z0 = eta0/(2*pi*sqrt(εr))*ln(D/d)",
            r"Z_0 = \frac{\eta_0}{2\pi\sqrt{\varepsilon_r}}\ln\frac{D}{d}",
            (Var("Z0", "Impedância característica", "Ω", "Z_0"), Var("εr", "Permissividade do dielétrico", "", r"\varepsilon_r"),
             Var("D", "Diâmetro interno da malha", "m", "D"), Var("d", "Diâmetro do condutor central", "m", "d")),
            {"εr": "2.25", "D": "2.95m", "d": "0.9m"},
        ),
        Formula(
            "aeff", "Área efetiva e ganho", "Antenas",
            "Ae = (c0/f)^2/(4*pi)*10^(G/10)",
            r"A_e = \frac{\lambda^2}{4\pi}\,10^{G/10},\quad \lambda = c_0/f",
            (Var("Ae", "Área efetiva", "m²", "A_e"), Var("G", "Ganho", **_G), Var("f", "Frequência", "Hz")),
            {"G": "20", "f": "10G"},
            "Balanis, Antenna Theory, seç. 2.15",
        ),
        Formula(
            "parabolica", "Ganho do refletor parabólico", "Antenas",
            "G = 10*log(η*(pi*D*f/c0)^2)",
            r"G = 10\log_{10}\!\left[\eta\left(\frac{\pi D f}{c_0}\right)^2\right]",
            (Var("G", "Ganho", **_G), Var("η", "Eficiência de abertura (0 a 1)", "", r"\eta"),
             Var("D", "Diâmetro", "m"), Var("f", "Frequência", "Hz")),
            {"η": "0.55", "D": "1.2", "f": "12G"},
            "Stutzman & Thiele, Antenna Theory and Design, cap. 9",
        ),
        Formula(
            "fraunhofer", "Distância de campo distante", "Antenas",
            "R = 2*D^2*f/c0",
            r"R = \frac{2 D^2}{\lambda} = \frac{2 D^2 f}{c_0}",
            (Var("R", "Distância mínima de campo distante", "m"), Var("D", "Maior dimensão da antena", "m"),
             Var("f", "Frequência", "Hz")),
            {"D": "1.2", "f": "12G"},
            "Balanis, Antenna Theory, seç. 2.2",
        ),
        Formula(
            "kraus", "Diretividade pelas larguras de feixe", "Antenas",
            "D = 10*log(41253/(Θ1*Θ2))",
            r"D_0 \approx 10\log_{10}\frac{41253}{\Theta_1^\circ\,\Theta_2^\circ}",
            (Var("D", "Diretividade", **_G), Var("Θ1", "Largura de feixe no plano 1", "°", r"\Theta_1"),
             Var("Θ2", "Largura de feixe no plano 2", "°", r"\Theta_2")),
            {"Θ1": "30", "Θ2": "30"},
            "Balanis, Antenna Theory, seç. 2.7 (Kraus)",
        ),
        Formula(
            "ktb", "Ruído térmico", "Ruído",
            "N = 10*log(kB*T*B*1000)",
            r"N = 10\log_{10}\frac{k T B}{1\,\mathrm{mW}}",
            (Var("N", "Potência de ruído", latex="N", **_P), Var("T", "Temperatura", "K", "T"),
             Var("B", "Banda", "Hz", "B")),
            {"T": "290", "B": "1M"},
        ),
        Formula(
            "te", "Temperatura e figura de ruído", "Ruído",
            "Te = T0*(10^(NF/10) - 1)",
            r"T_e = T_0\left(10^{NF/10} - 1\right)",
            (Var("Te", "Temperatura de ruído equivalente", "K", "T_e"), Var("NF", "Figura de ruído", "dB", "NF")),
            {"NF": "3"},
        ),
        Formula(
            "sensibilidade", "Sensibilidade do receptor", "Ruído",
            "S = 10*log(kB*T0*B*1000) + NF + SNR",
            r"S = 10\log_{10}\frac{k T_0 B}{1\,\mathrm{mW}} + NF + SNR_{min}",
            (Var("S", "Sensibilidade", latex="S", **_P), Var("B", "Banda", "Hz", "B"),
             Var("NF", "Figura de ruído", "dB", "NF"), Var("SNR", "SNR mínima", "dB", "SNR_{min}", positiva=False)),
            {"B": "200k", "NF": "6", "SNR": "8"},
        ),
        Formula(
            "ebn0", "Eb/N0 e SNR", "Ruído",
            "EbN0 = SNR + 10*log(B/Rb)",
            r"\frac{E_b}{N_0} = SNR + 10\log_{10}\frac{B}{R_b}",
            (Var("EbN0", "Eb/N0", "dB", r"E_b/N_0", positiva=False), Var("SNR", "Relação sinal-ruído", "dB", "SNR", positiva=False),
             Var("B", "Banda", "Hz", "B"), Var("Rb", "Taxa de bits", "bit/s", "R_b")),
            {"SNR": "10", "B": "1M", "Rb": "2M"},
        ),
        Formula(
            "shannon", "Capacidade de Shannon", "Ruído",
            "C = B*log(1 + 10^(SNR/10), 2)",
            r"C = B\log_2\!\left(1 + 10^{SNR/10}\right)",
            (Var("C", "Capacidade", "bit/s", "C"), Var("B", "Banda", "Hz", "B"),
             Var("SNR", "Relação sinal-ruído", "dB", "SNR", positiva=False)),
            {"B": "20M", "SNR": "25"},
        ),
    ]
}  # fmt: skip

_PREFIXOS = {
    "y": -24, "z": -21, "a": -18, "f": -15, "p": -12, "n": -9, "u": -6, "µ": -6, "μ": -6,
    "m": -3, "k": 3, "K": 3, "M": 6, "G": 9, "T": 12, "P": 15, "E": 18,
}  # fmt: skip
_RE_SI = re.compile(r"^\s*([-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)\s*([yzafpnuµμmkKMGTPE])\s*$")


def valor_numerico(texto: str, sessao: Sessao | None = None) -> sp.Expr:
    """Lê um valor: número com prefixo SI opcional (2.4G, 47p, 10k) ou expressão da calculadora."""
    m = _RE_SI.match(texto)
    if m:
        return sp.Rational(m.group(1)) * sp.Integer(10) ** _PREFIXOS[m.group(2)]
    sessao = sessao if sessao is not None else Sessao()
    valor = _simplificar(_interpretar(texto, _namespace(Opcoes(modo="home"), sessao)))
    if not isinstance(valor, sp.Expr) or valor.free_symbols:
        raise ValueError(f"valor inválido: {texto!r}")
    return valor


def _equacao(f: Formula) -> sp.Eq:
    nomes = tuple(v.nome for v in f.variaveis)
    return _interpretar(f.equacao, _namespace(Opcoes(), Sessao(), nomes), nomes)


def _simbolos(f: Formula) -> dict[str, sp.Symbol]:
    return {
        v.nome: sp.Symbol(v.nome, positive=True) if v.positiva else sp.Symbol(v.nome, real=True)
        for v in f.variaveis
    }


@cache
def _solucoes_simbolicas(id_formula: str, alvo: str) -> tuple[sp.Expr, ...]:
    """Isola `alvo` simbolicamente, uma vez por fórmula e incógnita.

    Resolver com os números já substituídos pode travar o SymPy (frações enormes
    em potências de 10); com símbolos é rápido, e depois é só substituir.
    """
    f = FORMULAS[id_formula]
    sims = _simbolos(f)
    eq = _equacao(f).subs({sp.Symbol(n): s for n, s in sims.items()})
    x = sims[alvo]
    if eq.lhs == x and x not in eq.rhs.free_symbols:
        return (eq.rhs,)
    if eq.rhs == x and x not in eq.lhs.free_symbols:
        return (eq.lhs,)
    try:
        return tuple(sp.solve(eq.lhs - eq.rhs, x))
    except NotImplementedError:
        return ()


def resolver(
    id_formula: str,
    valores: dict[str, str],
    alvo: str | None = None,
    sessao: Sessao | None = None,
    chute: str | None = None,
    precisao: int = 20,
) -> list[sp.Float]:
    """Resolve a fórmula para `alvo` (ou para a única variável sem valor). Devolve as soluções."""
    f = FORMULAS.get(id_formula)
    if f is None:
        raise ValueError(f"fórmula desconhecida: {id_formula}")
    preenchidas = {n: t for n, t in valores.items() if str(t).strip() and n != alvo}
    faltando = [v for v in f.variaveis if v.nome not in preenchidas]
    if alvo is None:
        if len(faltando) != 1:
            raise ValueError("deixe exatamente uma variável em branco (ou escolha a incógnita)")
        alvo = faltando[0].nome
    elif len(faltando) != 1 or faltando[0].nome != alvo:
        vazias = [v.nome for v in faltando if v.nome != alvo]
        raise ValueError(f"preencha também: {', '.join(vazias)}")

    var = next(v for v in f.variaveis if v.nome == alvo)
    sims = _simbolos(f)
    conhecidos = {sims[n]: valor_numerico(t, sessao) for n, t in preenchidas.items()}

    solucoes: list[sp.Float] = []
    for s in _solucoes_simbolicas(id_formula, alvo):
        n = sp.N(s.subs(conhecidos), precisao + 10)
        if not n.is_number or n.has(sp.nan, sp.zoo, sp.oo, -sp.oo):
            continue
        re_, im_ = n.as_real_imag()
        if abs(im_) <= abs(re_) * sp.Float(10) ** (-precisao):
            solucoes.append(sp.Float(re_, precisao))
    if not solucoes:
        eq = _equacao(f).subs({sp.Symbol(n): s for n, s in sims.items()})
        expr = (eq.lhs - eq.rhs).subs(conhecidos)
        x0 = valor_numerico(chute, sessao) if chute else sp.Integer(1)
        try:
            solucoes = [sp.Float(sp.nsolve(expr, sims[alvo], x0, prec=precisao + 10), precisao)]
        except Exception as exc:  # noqa: BLE001
            raise ValueError("não encontrei solução (tente outro chute inicial)") from exc
    if var.positiva:
        positivas = [s for s in solucoes if s > 0]
        if not positivas:
            raise ValueError(f"não há solução positiva para {alvo} com esses valores")
        solucoes = positivas
    unicas: list[sp.Float] = []
    for s in solucoes:  # raízes repetidas (ex.: duplas) aparecem uma vez
        if all(abs(s - u) > abs(u) * sp.Float(10) ** (-precisao + 5) for u in unicas):
            unicas.append(s)
    return unicas


def resolver_resultado(
    id_formula: str, valores: dict[str, str], alvo: str | None, opcoes: Opcoes,
    sessao: Sessao | None = None, chute: str | None = None,
) -> dict:  # fmt: skip
    """Versão para a interface: devolve os textos formatados de cada solução."""
    f = FORMULAS[id_formula]
    if alvo is None:
        vazias = [v.nome for v in f.variaveis if not str(valores.get(v.nome, "")).strip()]
        alvo = vazias[0] if len(vazias) == 1 else None
    precisao = max(opcoes.digitos, opcoes.casas) + 5
    solucoes = resolver(id_formula, valores, alvo, sessao, chute, precisao)
    alvo = alvo or ""
    saidas = []
    for s in solucoes:
        texto, latex = imprimir(s, opcoes.formato, opcoes.digitos, opcoes.casas)
        saidas.append({"aproximado": texto, "latex": latex, "valor": imprimir(s, digitos=15)[0]})
    return {"alvo": alvo, "solucoes": saidas}


def lista_formulas() -> list[dict]:
    return [
        {
            "id": f.id, "nome": f.nome, "categoria": f.categoria, "equacao": f.equacao,
            "latex": f.latex, "referencia": f.referencia,
            "variaveis": [
                {"nome": v.nome, "descricao": v.descricao, "unidade": v.unidade,
                 "latex": v.latex or v.nome}
                for v in f.variaveis
            ],
        }
        for f in FORMULAS.values()
    ]  # fmt: skip
