"""Converte o LaTeX do modo Textbook (editor MathLive) para a sintaxe da calculadora.

O resultado é texto comum, que depois passa pela mesma validação e pelo mesmo
motor do modo algébrico. Assim, os dois modos se comportam igual.

Regra das letras: em LaTeX, "xy" é x·y. Uma sequência de letras só vira um nome
único se for um nome conhecido (função, variável do usuário, constante).
"""

from __future__ import annotations

import re
from collections.abc import Iterable

_GREGAS = {
    "alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ", "epsilon": "ε", "varepsilon": "ε",
    "zeta": "ζ", "eta": "η", "theta": "θ", "vartheta": "θ", "iota": "ι", "kappa": "κ",
    "lambda": "λ", "mu": "μ", "nu": "ν", "xi": "ξ", "rho": "ρ", "sigma": "σ", "tau": "τ",
    "upsilon": "υ", "phi": "φ", "varphi": "φ", "chi": "χ", "psi": "ψ", "omega": "ω",
    "Gamma": "Γ", "Delta": "Δ", "Theta": "Θ", "Lambda": "Λ", "Xi": "Ξ", "Sigma": "Σ",
    "Phi": "Φ", "Psi": "Ψ", "Omega": "Ω",
}  # fmt: skip

_FUNCOES = {
    "sin", "cos", "tan", "cot", "sec", "csc", "sinh", "cosh", "tanh", "coth",
    "arcsin", "arccos", "arctan", "ln", "log", "exp", "det", "max", "min", "gcd",
}  # fmt: skip
_INVERSAS = {"sin": "asin", "cos": "acos", "tan": "atan", "cot": "acot", "sec": "asec",
             "csc": "acsc", "sinh": "asinh", "cosh": "acosh", "tanh": "atanh"}  # fmt: skip
_NOMES_FUNCAO = {"arcsin": "asin", "arccos": "acos", "arctan": "atan"}

_SIMBOLOS = {
    r"\cdot": "*", r"\times": "*", r"\div": "/", r"\le": "<=", r"\leq": "<=",
    r"\ge": ">=", r"\geq": ">=", r"\ne": "!=", r"\neq": "!=", r"\infty": "oo",
    r"\pi": "pi", r"\angle": "∠", r"\degree": "°", r"\exponentialE": "e",
    r"\imaginaryI": "i", r"\coloneq": ":=", r"\coloneqq": ":=", r"\to": "->",
    r"\rightarrow": "->", r"\%": "/100",
}  # fmt: skip
_ESPACOS = {r"\,", r"\;", r"\:", r"\!", r"\ ", r"\quad", r"\qquad", "~", r"\displaystyle"}
_DIFERENCIAIS = {r"\differentialD", r"\mathrm{d}", "d"}
_MATRIZES = {"matrix", "pmatrix", "bmatrix", "vmatrix", "Bmatrix"}

# Nas regex abaixo, "Ͱ-Ͽ" é o intervalo U+0370–U+03FF (letras gregas).
_RE_TOKEN = re.compile(r"\\[A-Za-z]+|\\.|\d+(?:\.\d+)?|\.\d+|\s+|.", re.S)
_RE_NUMERO = re.compile(r"\d+(?:\.\d+)?|\.\d+")


def _tokens(latex: str) -> list[str]:
    toks = [t for t in _RE_TOKEN.findall(latex) if not t.isspace()]
    # \mathrm{d} é um token só (diferencial)
    saida, k = [], 0
    while k < len(toks):
        if toks[k : k + 4] in ([r"\mathrm", "{", "d", "}"], [r"\operatorname", "{", "d", "}"]):
            saida.append(r"\mathrm{d}")
            k += 4
        elif toks[k] == "^" and k + 1 < len(toks) and toks[k + 1] == r"\prime":
            saida.append("'")  # y^\prime
            k += 2
        elif toks[k] == "^" and toks[k + 1 : k + 2] == ["{"] and r"\prime" in toks[k + 2 : k + 3]:
            fim = k + 2
            while fim < len(toks) and toks[fim] == r"\prime":
                fim += 1
            if fim >= len(toks) or toks[fim] != "}":
                raise ValueError("expoente com \\prime misturado")
            saida += ["'"] * (fim - k - 2)  # y^{\prime\prime}
            k = fim + 1
        else:
            saida.append("'" if toks[k] == r"\prime" else toks[k])
            k += 1
    return saida


class _Conversor:
    def __init__(self, latex: str, nomes: set[str]):
        self.t = _tokens(latex)
        self.k = 0
        self.nomes = nomes
        self.abs_aberto = 0

    # ------------------------------------------------------------ utilidades

    def _ver(self, d: int = 0) -> str | None:
        return self.t[self.k + d] if self.k + d < len(self.t) else None

    def _pegar(self) -> str:
        if self.k >= len(self.t):
            raise ValueError("expressão incompleta")
        tok = self.t[self.k]
        self.k += 1
        return tok

    def _esperar(self, tok: str) -> None:
        if self._pegar() != tok:
            raise ValueError(f"esperado '{tok}'")

    def _bruto(self) -> str:
        """Conteúdo literal de {…} ou de um token (para nomes e subscritos)."""
        if self._ver() != "{":
            return self._pegar()
        self._pegar()
        partes = []
        while self._ver() != "}":
            tok = self._pegar()
            if tok.startswith("\\"):
                if tok[1:] in _GREGAS:
                    tok = _GREGAS[tok[1:]]
                elif tok in _ESPACOS:
                    continue
                elif tok in (r"\mathrm", r"\mathit", r"\text", r"\operatorname"):
                    tok = self._bruto()
                else:
                    raise ValueError(f"comando não permitido aqui: {tok}")
            partes.append(tok)
        self._pegar()
        return "".join(partes)

    def _argumento(self) -> str:
        """Argumento de \\frac, ^, \\sqrt: {grupo} ou um único item."""
        if self._ver() == "{":
            self._pegar()
            texto = self._sequencia({"}"})
            self._esperar("}")
            return texto
        return self._item()

    # ------------------------------------------------------------ sequência

    def _sequencia(self, fim: set[str], corte_soma: bool = False) -> str:
        partes: list[str] = []
        while True:
            tok = self._ver()
            if tok is None or tok in fim:
                break
            if tok == r"\right":
                break
            if tok == "|" and self.abs_aberto and partes and not partes[-1].endswith(("(", "*")):
                break
            if corte_soma and tok in "+-" and partes:
                break
            partes.append(self._item())
        return self._juntar(partes)

    def _juntar(self, partes: list[str]) -> str:
        """Junta itens; letras soltas consecutivas viram nome conhecido ou produto."""
        saida: list[str] = []
        letras: list[str] = []

        def descarregar():
            if letras:
                saida.append(self._nomes_ou_produto("".join(letras)))
                letras.clear()

        for p in partes:
            if re.fullmatch(r"[A-Za-zͰ-Ͽ]", p) or (letras and p.isdigit()):
                letras.append(p)
            elif p.startswith("_") and letras:  # subscrito cola no nome anterior
                letras.append(p)
            else:
                descarregar()
                saida.append(p)
        descarregar()
        return " ".join(saida)

    def _nomes_ou_produto(self, run: str) -> str:
        """'normcdf' → normcdf (conhecido); 'xy' → x*y; 'R_L' → R_L; 'x2' → x*2."""
        pedacos: list[str] = []
        k = 0
        while k < len(run):
            achou = ""
            for fim in range(len(run), k, -1):
                cand = run[k:fim]
                if cand in self.nomes and (fim == len(run) or not run[fim] == "_"):
                    achou = cand
                    break
            if not achou:
                m = re.match(r"[A-Za-zͰ-Ͽ](?:_[\wͰ-Ͽ]+)?|[0-9]+", run[k:])
                achou = m.group(0)
            pedacos.append(achou)
            k += len(achou)
        return "*".join(pedacos)

    # ------------------------------------------------------------ itens

    def _item(self) -> str:  # noqa: C901  (despacho por token)
        tok = self._pegar()

        if tok == "{":
            texto = self._sequencia({"}"})
            self._esperar("}")
            return f"({texto})"
        if tok in ("(", "["):
            texto = self._sequencia({")", "]"})
            self._pegar()
            return f"({texto})"
        if tok in _ESPACOS:
            return ""
        if tok == "^":
            if self._ver() == "{" and self._ver(1) == r"\circ" and self._ver(2) == "}":
                self.k += 3
                return "°"
            if self._ver() == r"\circ":
                self._pegar()
                return "°"
            return f"^({self._argumento()})"
        if tok == "_":
            return "_" + re.sub(r"[^\wͰ-Ͽ]", "", self._bruto())
        if tok == "|":
            self.abs_aberto += 1
            texto = self._sequencia(set())
            self._esperar("|")
            self.abs_aberto -= 1
            return f"abs({texto})"
        if tok == "'":  # derivada: y', y'' (só tem sentido dentro de desolve)
            return tok
        if tok in {"+", "-", "*", "/", "=", "<", ">", "!", ",", ":"} or _RE_NUMERO.fullmatch(tok):
            return tok
        if re.fullmatch(r"[A-Za-zͰ-Ͽ]", tok):
            return tok
        if tok in _SIMBOLOS:
            return _SIMBOLOS[tok]
        if tok in (r"\{", r"\lbrace"):
            texto = self._sequencia({r"\}", r"\rbrace"})
            self._pegar()
            return "{" + texto + "}"
        if tok == r"\left":
            return self._left()
        if tok == r"\frac" or tok == r"\dfrac" or tok == r"\tfrac":
            return self._frac()
        if tok == r"\sqrt":
            indice = None
            if self._ver() == "[":
                self._pegar()
                indice = self._sequencia({"]"})
                self._esperar("]")
            arg = self._argumento()
            return f"root({arg}, {indice})" if indice else f"sqrt({arg})"
        if tok[1:] in _GREGAS:
            return _GREGAS[tok[1:]]
        if tok[1:] in _FUNCOES:
            return self._funcao(tok[1:])
        if tok in (r"\operatorname", r"\mathrm", r"\mathit", r"\text"):
            nome = self._bruto()
            return nome if nome in ("e", "i") else self._nome_explicito(nome)
        if tok in (r"\int", r"\iint"):
            return self._integral()
        if tok in (r"\sum", r"\prod"):
            return self._soma("sum" if tok == r"\sum" else "product")
        if tok == r"\lim":
            return self._limite()
        if tok == r"\begin":
            return self._ambiente()
        if tok in (r"\placeholder", r"\square"):
            raise ValueError("preencha todos os campos da expressão")
        if tok in _DIFERENCIAIS:
            return "d"
        raise ValueError(f"comando LaTeX não suportado: {tok}")

    def _nome_explicito(self, nome: str) -> str:
        if not re.fullmatch(r"[A-Za-zͰ-Ͽ][\wͰ-Ͽ]*", nome):
            raise ValueError(f"nome inválido: {nome}")
        return nome

    def _left(self) -> str:
        abre = self._pegar()
        fecha = {"(": ")", "[": "]", "|": "|", r"\{": r"\}", r"\lbrace": r"\rbrace",
                 ".": None, r"\lvert": r"\rvert"}  # fmt: skip
        if abre not in fecha:
            raise ValueError(rf"delimitador não suportado: \left{abre}")
        texto = self._sequencia({r"\right"})
        self._esperar(r"\right")
        self._pegar()  # delimitador de fechamento
        if abre in ("|", r"\lvert"):
            return f"abs({texto})"
        if abre in (r"\{", r"\lbrace"):
            return "{" + texto + "}"
        return f"({texto})"

    def _frac(self) -> str:
        inicio = self.k
        num = self._bruto_seguro()
        if num in ("d", r"\mathrm{d}") or re.fullmatch(r"d\^\{?\d+\}?", num or ""):
            # \frac{d}{dx} f  ou  \frac{d^n}{dx^n} f
            self.k = inicio
            self._argumento()
            den = self._bruto_seguro(diferencial=True)
            m = re.fullmatch(r"(?:d|\\mathrm\{d\})([A-Za-zͰ-Ͽ])(?:\^\{?(\d+)\}?)?", den)
            if m:
                ordem = m.group(2)
                corpo = self._sequencia({"}", ")"}, corte_soma=True)
                return f"diff({corpo}, {m.group(1)}{', ' + ordem if ordem else ''})"
        self.k = inicio
        num = self._argumento()
        den = self._argumento()
        return f"(({num})/({den}))"

    def _bruto_seguro(self, diferencial: bool = False) -> str:
        """Lê o texto literal de um argumento sem converter (só para detectar d/dx)."""
        if self._ver() != "{":
            return self._ver() or ""
        nivel, k, partes = 0, self.k, []
        while k < len(self.t):
            tok = self.t[k]
            if tok == "{":
                nivel += 1
                if nivel > 1:
                    partes.append(tok)
            elif tok == "}":
                nivel -= 1
                if nivel == 0:
                    break
                partes.append(tok)
            else:
                partes.append(tok)
            k += 1
        if diferencial:
            self.k = k + 1
        return "".join(partes)

    def _funcao(self, nome: str) -> str:
        nome = _NOMES_FUNCAO.get(nome, nome)
        expoente = None
        base_log = None
        if nome == "log" and self._ver() == "_":
            self._pegar()
            base_log = self._argumento()
        if self._ver() == "^":
            self._pegar()
            expoente = self._argumento()
            if expoente.replace(" ", "") in ("-1", "(-1)") and nome in _INVERSAS:
                nome, expoente = _INVERSAS[nome], None
        arg = self._item()  # (x), \left(x\right) ou um item só: \sin x
        chamada = f"log({arg}, {base_log})" if base_log else f"{nome}({arg})"
        return f"({chamada})^({expoente})" if expoente else chamada

    def _limites(self) -> tuple[str | None, str | None]:
        inferior = superior = None
        for _ in range(2):
            if self._ver() == "_":
                self._pegar()
                inferior = self._argumento()
            elif self._ver() == "^":
                self._pegar()
                superior = self._argumento()
        return inferior, superior

    def _integral(self) -> str:
        a, b = self._limites()
        partes: list[str] = []
        var = None
        while self._ver() is not None:
            tok = self._ver()
            proximo = self._ver(1)
            if tok in _DIFERENCIAIS and proximo and re.fullmatch(r"[A-Za-zͰ-Ͽ]", proximo):
                fim_aqui = self._ver(2)
                if tok != "d" or fim_aqui in (None, "}", ")", r"\right", "+", "-", "="):
                    self.k += 2
                    var = proximo
                    break
            if tok in ("}", r"\right"):
                break
            partes.append(self._item())
        if var is None:
            raise ValueError("integral sem o diferencial (dx)")
        corpo = self._juntar(partes) or "1"
        if a is None and b is None:
            return f"integrate({corpo}, {var})"
        if a is None or b is None:
            raise ValueError("integral definida precisa dos dois limites")
        return f"integrate({corpo}, {var}, {a}, {b})"

    def _soma(self, funcao: str) -> str:
        inferior, superior = self._limites()
        m = re.fullmatch(r"\s*([A-Za-zͰ-Ͽ]\w*)\s*=\s*(.+)", inferior or "")
        if not m or superior is None:
            raise ValueError(f"{funcao} precisa de índice e limites: \\sum_{{k=1}}^{{n}}")
        corpo = self._sequencia({"}", ")"}, corte_soma=True)
        return f"{funcao}({corpo}, {m.group(1)}, {m.group(2)}, {superior})"

    def _limite(self) -> str:
        if self._ver() != "_":
            raise ValueError(r"limite precisa de \lim_{x \to a}")
        self._pegar()
        sub = self._argumento()
        m = re.fullmatch(r"\s*([A-Za-zͰ-Ͽ]\w*)\s*->\s*(.+)", sub)
        if not m:
            raise ValueError(r"limite precisa de \lim_{x \to a}")
        corpo = self._sequencia({"}", ")"}, corte_soma=True)
        return f"limit({corpo}, {m.group(1)}, {m.group(2)})"

    def _ambiente(self) -> str:
        nome = self._bruto()
        if nome not in _MATRIZES:
            raise ValueError(f"ambiente não suportado: {nome}")
        linhas: list[list[str]] = [[]]
        while True:
            celula = self._sequencia({"&", r"\\", r"\end"})
            linhas[-1].append(celula)
            tok = self._pegar()
            if tok == "&":
                continue
            if tok == r"\\":
                linhas.append([])
                continue
            self._bruto()  # nome do \end
            break
        linhas = [linha for linha in linhas if any(c.strip() for c in linha)]
        matriz = "[" + ", ".join("[" + ", ".join(linha) + "]" for linha in linhas) + "]"
        return f"det({matriz})" if nome == "vmatrix" else matriz


def latex_para_texto(latex: str, nomes: Iterable[str] = ()) -> str:
    """Converte LaTeX em texto da calculadora. `nomes`: nomes de várias letras conhecidos."""
    conv = _Conversor(latex, {n for n in nomes if len(n) > 1})
    texto = conv._sequencia(set())
    if conv._ver() is not None:
        raise ValueError(f"trecho inesperado: {conv._ver()}")
    texto = re.sub(r"\s*'", "'", texto)  # y ' ' → y''
    return re.sub(r"\s+", " ", texto).strip()
