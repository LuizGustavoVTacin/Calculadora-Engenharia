"""Estado da sessão: variáveis e funções definidas pelo usuário e o último resultado (Ans).

Para salvar a sessão guarda-se o texto de cada definição e as opções da hora em
que ela foi feita, nunca o objeto Python. Ao restaurar, as definições são
reavaliadas pelo motor, que valida a entrada como sempre.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import sympy as sp


@dataclass
class Definicao:
    nome: str
    valor: sp.Basic
    fonte: str  # texto digitado, ex.: "f(x) := x^2 + 1"
    opcoes: dict = field(default_factory=dict)
    parametros: tuple[str, ...] = ()


class Sessao:
    def __init__(self) -> None:
        self.definicoes: dict[str, Definicao] = {}
        self.ans: sp.Basic | None = None
        self.programas: dict = {}  # nome → calceng.programas.Programa

    def definir(self, d: Definicao) -> None:
        self.definicoes.pop(d.nome, None)  # redefinir move para o fim (ordem de restauração)
        self.definicoes[d.nome] = d

    def apagar(self, nome: str) -> bool:
        return self.definicoes.pop(nome, None) is not None

    def limpar(self) -> None:
        self.definicoes.clear()
        self.ans = None

    def funcoes_programas(self) -> dict:
        """Funções públicas definidas pelos programas do usuário."""
        return {n: f for p in self.programas.values() for n, f in p.funcoes.items()}

    def valores(self) -> dict[str, sp.Basic]:
        return {nome: d.valor for nome, d in self.definicoes.items()}

    def exportar(self) -> list[dict]:
        return [{"fonte": d.fonte, "opcoes": d.opcoes} for d in self.definicoes.values()]

    def exportar_programas(self) -> list[dict]:
        return [{"nome": p.nome, "codigo": p.codigo} for p in self.programas.values()]
