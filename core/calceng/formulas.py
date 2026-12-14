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


_LIVRE = dict(positiva=False)

FORMULAS: dict[str, Formula] = {
    f.id: f
    for f in [
        Formula(
            "ohm", "Lei de Ohm", "Eletricidade",
            "V = R*I",
            r"V = R\,I",
            (Var("V", "Tensão", "V", **_LIVRE), Var("R", "Resistência", "Ω"),
             Var("I", "Corrente", "A", **_LIVRE)),
            {"R": "220", "I": "50m"},
        ),
        Formula(
            "potencia", "Potência num resistor", "Eletricidade",
            "P = V^2/R",
            r"P = \frac{V^2}{R}",
            (Var("P", "Potência", "W"), Var("V", "Tensão", "V"), Var("R", "Resistência", "Ω")),
            {"V": "12", "R": "100"},
        ),
        Formula(
            "divisor", "Divisor de tensão", "Eletricidade",
            "Vo = Vi*R2/(R1 + R2)",
            r"V_o = V_i\,\frac{R_2}{R_1 + R_2}",
            (Var("Vo", "Tensão de saída", "V", "V_o", **_LIVRE),
             Var("Vi", "Tensão de entrada", "V", "V_i", **_LIVRE),
             Var("R1", "Resistor de cima", "Ω", "R_1"), Var("R2", "Resistor de baixo", "Ω", "R_2")),
            {"Vi": "12", "R1": "10k", "R2": "4.7k"},
        ),
        Formula(
            "xc", "Reatância capacitiva", "Eletricidade",
            "Xc = 1/(2*pi*f*C)",
            r"X_C = \frac{1}{2\pi f C}",
            (Var("Xc", "Reatância", "Ω", "X_C"), Var("f", "Frequência", "Hz"),
             Var("C", "Capacitância", "F")),
            {"f": "60", "C": "10u"},
        ),
        Formula(
            "xl", "Reatância indutiva", "Eletricidade",
            "Xl = 2*pi*f*L",
            r"X_L = 2\pi f L",
            (Var("Xl", "Reatância", "Ω", "X_L"), Var("f", "Frequência", "Hz"),
             Var("L", "Indutância", "H")),
            {"f": "60", "L": "100m"},
        ),
        Formula(
            "ressonancia", "Ressonância LC", "Eletricidade",
            "f = 1/(2*pi*sqrt(L*C))",
            r"f = \frac{1}{2\pi\sqrt{L C}}",
            (Var("f", "Frequência de ressonância", "Hz"), Var("L", "Indutância", "H"),
             Var("C", "Capacitância", "F")),
            {"L": "10m", "C": "100n"},
        ),
        Formula(
            "rc", "Carga de um capacitor (RC)", "Eletricidade",
            "Vc = Vf*(1 - exp(-t/(R*C)))",
            r"V_C = V_f\left(1 - e^{-t/RC}\right)",
            (Var("Vc", "Tensão no capacitor", "V", "V_C"), Var("Vf", "Tensão da fonte", "V", "V_f"),
             Var("t", "Tempo", "s"), Var("R", "Resistência", "Ω"), Var("C", "Capacitância", "F")),
            {"Vf": "5", "t": "1m", "R": "10k", "C": "100n"},
        ),
        Formula(
            "circulo", "Área do círculo", "Geometria",
            "A = pi*r^2",
            r"A = \pi r^2",
            (Var("A", "Área", "m²"), Var("r", "Raio", "m")),
            {"r": "2"},
        ),
        Formula(
            "esfera", "Volume da esfera", "Geometria",
            "V = 4/3*pi*r^3",
            r"V = \tfrac{4}{3}\pi r^3",
            (Var("V", "Volume", "m³"), Var("r", "Raio", "m")),
            {"r": "0.5"},
        ),
        Formula(
            "cilindro", "Volume do cilindro", "Geometria",
            "V = pi*r^2*h",
            r"V = \pi r^2 h",
            (Var("V", "Volume", "m³"), Var("r", "Raio", "m"), Var("h", "Altura", "m")),
            {"r": "0.5", "h": "2"},
        ),
        Formula(
            "pitagoras", "Teorema de Pitágoras", "Geometria",
            "c = sqrt(a^2 + b^2)",
            r"c = \sqrt{a^2 + b^2}",
            (Var("c", "Hipotenusa"), Var("a", "Cateto"), Var("b", "Cateto")),
            {"a": "3", "b": "4"},
        ),
        Formula(
            "mruv", "Movimento uniformemente variado", "Física",
            "s = s0 + v0*t + a*t^2/2",
            r"s = s_0 + v_0 t + \tfrac{1}{2} a t^2",
            (Var("s", "Posição final", "m", **_LIVRE), Var("s0", "Posição inicial", "m", "s_0", **_LIVRE),
             Var("v0", "Velocidade inicial", "m/s", "v_0", **_LIVRE), Var("t", "Tempo", "s"),
             Var("a", "Aceleração", "m/s²", **_LIVRE)),
            {"s0": "0", "v0": "5", "t": "3", "a": "9.81"},
        ),
        Formula(
            "cinetica", "Energia cinética", "Física",
            "Ec = m*v^2/2",
            r"E_c = \tfrac{1}{2} m v^2",
            (Var("Ec", "Energia", "J", "E_c"), Var("m", "Massa", "kg"), Var("v", "Velocidade", "m/s")),
            {"m": "1200", "v": "20"},
        ),
        Formula(
            "gas", "Gás ideal", "Física",
            "P*V = n*8.314462618*T",
            r"P V = n R T,\quad R = 8{,}314\ \mathrm{J/(mol\,K)}",
            (Var("P", "Pressão", "Pa"), Var("V", "Volume", "m³"),
             Var("n", "Quantidade de matéria", "mol"), Var("T", "Temperatura", "K")),
            {"V": "0.0224", "n": "1", "T": "273.15"},
        ),
        Formula(
            "juros", "Juros compostos", "Finanças",
            "M = P*(1 + r/100)^n",
            r"M = P\left(1 + \frac{r}{100}\right)^{n}",
            (Var("M", "Montante"), Var("P", "Principal"), Var("r", "Taxa por período", "%"),
             Var("n", "Períodos")),
            {"P": "1000", "r": "1", "n": "12"},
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
