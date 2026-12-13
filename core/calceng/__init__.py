"""Núcleo de cálculo da Calculadora de Engenharia.

Python puro, sem interface: roda igual no CPython (testes) e no Pyodide (app).
A interface conversa com ele só por `calceng.api`, trocando JSON.
"""

from calceng.motor import Opcoes, Resultado, avaliar

__all__ = ["Opcoes", "Resultado", "avaliar"]
__version__ = "0.1.0"
