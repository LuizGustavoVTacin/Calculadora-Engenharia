"""Listas no estilo HP: {1, 2, 3}, com aritmética elemento a elemento."""

from __future__ import annotations

import operator

import sympy as sp


class Lista(sp.Tuple):
    """Tupla do SymPy com operações elemento a elemento (lista + escalar, lista + lista)."""

    def _elemento_a_elemento(self, outro, op, invertido=False):
        if isinstance(outro, Lista):
            if len(outro) != len(self):
                raise ValueError(f"listas de tamanhos diferentes ({len(self)} e {len(outro)})")
            pares = zip(self.args, outro.args, strict=True)
        elif isinstance(outro, sp.MatrixBase):
            return NotImplemented
        else:
            outro = sp.sympify(outro)
            pares = ((a, outro) for a in self.args)
        if invertido:
            return Lista(*[op(b, a) for a, b in pares])
        return Lista(*[op(a, b) for a, b in pares])

    def __add__(self, o):
        return self._elemento_a_elemento(o, operator.add)

    def __radd__(self, o):
        return self._elemento_a_elemento(o, operator.add, invertido=True)

    def __sub__(self, o):
        return self._elemento_a_elemento(o, operator.sub)

    def __rsub__(self, o):
        return self._elemento_a_elemento(o, operator.sub, invertido=True)

    def __mul__(self, o):
        return self._elemento_a_elemento(o, operator.mul)

    def __rmul__(self, o):
        return self._elemento_a_elemento(o, operator.mul, invertido=True)

    def __truediv__(self, o):
        return self._elemento_a_elemento(o, operator.truediv)

    def __rtruediv__(self, o):
        return self._elemento_a_elemento(o, operator.truediv, invertido=True)

    def __pow__(self, o):
        return self._elemento_a_elemento(o, operator.pow)

    def __rpow__(self, o):
        return self._elemento_a_elemento(o, operator.pow, invertido=True)

    def __neg__(self):
        return Lista(*[-a for a in self.args])

    def __pos__(self):
        return self

    def _sympystr(self, printer):
        return "{" + ", ".join(printer._print(a) for a in self.args) + "}"

    def _latex(self, printer):
        return r"\left\{" + ", ".join(printer._print(a) for a in self.args) + r"\right\}"


def aplicar(fn, *args):
    """Aplica `fn` elemento a elemento se algum argumento for Lista."""
    tamanhos = {len(a) for a in args if isinstance(a, Lista)}
    if not tamanhos:
        return fn(*args)
    if len(tamanhos) > 1:
        raise ValueError("listas de tamanhos diferentes")
    n = tamanhos.pop()
    return Lista(*[fn(*[a.args[k] if isinstance(a, Lista) else a for a in args]) for k in range(n)])
