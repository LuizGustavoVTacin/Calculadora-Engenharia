"""Formatação de resultados: formatos numéricos (padrão, fixo, científico,
engenharia), forma polar de complexos e impressoras de texto e LaTeX."""

from __future__ import annotations

import re
from decimal import Decimal

import mpmath
import sympy as sp
from sympy.printing.latex import LatexPrinter
from sympy.printing.str import StrPrinter

from calceng.lista import Lista

FORMATOS = ("padrao", "fixo", "cientifico", "engenharia")


def _limpar(texto: str) -> str:
    texto = re.sub(r"\.0+(?=e|$)", "", texto)  # 2.0 → 2 ; 1.0e5 → 1e5
    texto = re.sub(r"(\.\d*?)0+(?=e)", r"\1", texto)  # 1.500e3 → 1.5e3 (só no padrão)
    return texto.replace("e+", "e").replace(".e", "e")


def formatar_real(valor, formato: str = "padrao", digitos: int = 12, casas: int = 4) -> str:
    """Formata um número real (Float do SymPy ou mpf) no formato pedido."""
    with mpmath.workdps(max(digitos, casas) + 15):
        x = mpmath.mpf(valor)
        if not mpmath.isfinite(x):
            return "oo" if x > 0 else "-oo" if x < 0 else "nan"
        if formato == "padrao":
            return _limpar(mpmath.nstr(x, digitos, strip_zeros=True))
        d = Decimal(mpmath.nstr(x, max(digitos, casas) + 10, strip_zeros=False))
    if formato == "fixo":
        texto = format(d, f".{casas}f")
        return "0" + texto[2:] if texto.startswith("-0") and not d.is_signed() else texto
    if formato == "cientifico":
        return format(d, f".{casas}e").replace("e+", "e")
    if formato == "engenharia":
        if d == 0:
            return format(Decimal(0), f".{casas}f")
        exp3 = (d.adjusted() // 3) * 3
        mantissa = format(d.scaleb(-exp3), f".{casas}f")
        if abs(Decimal(mantissa)) >= 1000:  # arredondou para 1000.0: sobe um degrau
            exp3 += 3
            mantissa = format(d.scaleb(-exp3), f".{casas}f")
        return f"{mantissa}e{exp3}" if exp3 else mantissa
    raise ValueError(f"formato desconhecido: {formato}")


def numero_para_latex(texto: str) -> str:
    if "e" in texto and texto not in ("oo", "-oo", "nan"):
        mantissa, exp = texto.split("e")
        return rf"{mantissa}\times10^{{{int(exp)}}}"
    return texto.replace("oo", r"\infty")


class ImpressoraTexto(StrPrinter):
    """Texto que o próprio motor consegue ler de volta (ex.: 2*sqrt(2), 5 + 5*i)."""

    def __init__(self, formato="padrao", digitos=12, casas=4):
        super().__init__({"full_prec": False})
        self._fmt = (formato, digitos, casas)

    def _print_Float(self, expr):
        return formatar_real(expr, *self._fmt)

    def _print_ImaginaryUnit(self, expr):
        return "i"

    def _print_Mul(self, expr):
        # 1.0*i e -1.0*i (raízes numéricas) aparecem como i e -i, não 1*i
        coef, resto = expr.as_coeff_Mul()
        if isinstance(coef, sp.Float) and abs(float(coef)) == 1.0 and resto is sp.I:
            return "i" if coef > 0 else "-i"
        return super()._print_Mul(expr)

    def _print_Exp1(self, expr):
        return "e"

    def _print_MatrixBase(self, expr):
        linhas = [
            "[" + ", ".join(self._print(a) for a in expr.row(r)) + "]" for r in range(expr.rows)
        ]
        return "[" + ", ".join(linhas) + "]"

    _print_ImmutableDenseMatrix = _print_MatrixBase
    _print_MutableDenseMatrix = _print_MatrixBase

    def _print_Equality(self, expr):
        # x = 2 (e não Eq(x, 2)): o motor lê essa forma de volta como equação
        return f"{self._print(expr.lhs)} = {self._print(expr.rhs)}"

    def _print_BooleanTrue(self, expr):
        return "true"

    def _print_BooleanFalse(self, expr):
        return "false"


class ImpressoraLatex(LatexPrinter):
    def __init__(self, formato="padrao", digitos=12, casas=4):
        super().__init__({"imaginary_unit": "i", "mat_delim": "["})
        self._fmt = (formato, digitos, casas)

    def _print_Float(self, expr):
        return numero_para_latex(formatar_real(expr, *self._fmt))


def _polar(valor, angulo: str, fmt: tuple) -> tuple[str, str] | None:
    """Se `valor` for um número complexo, devolve (texto, latex) na forma r∠θ."""
    if not (isinstance(valor, sp.Expr) and valor.is_number):
        return None
    re_, im_ = (sp.N(p, fmt[1] + 5) for p in valor.as_real_imag())
    if im_ == 0:
        return None
    r = sp.sqrt(re_**2 + im_**2)
    theta = sp.atan2(im_, re_)
    if angulo == "deg":
        theta = theta * 180 / sp.pi
    r_txt = formatar_real(sp.N(r, fmt[1] + 5), *fmt)
    t_txt = formatar_real(sp.N(theta, fmt[1] + 5), *fmt)
    return f"{r_txt}∠{t_txt}", rf"{numero_para_latex(r_txt)}\angle {numero_para_latex(t_txt)}"


def imprimir(expr, formato="padrao", digitos=12, casas=4, polar=False, angulo="rad"):
    """Devolve (texto, latex) de uma expressão, aplicando formato e forma polar."""
    fmt = (formato, digitos, casas)
    if polar:
        p = _polar(expr, angulo, fmt)
        if p:
            return p
        if isinstance(expr, Lista):
            partes = [imprimir(a, *fmt, polar=True, angulo=angulo) for a in expr.args]
            return (
                "{" + ", ".join(t for t, _ in partes) + "}",
                r"\left\{" + ", ".join(lx for _, lx in partes) + r"\right\}",
            )
    return ImpressoraTexto(*fmt).doprint(expr), ImpressoraLatex(*fmt).doprint(expr)
