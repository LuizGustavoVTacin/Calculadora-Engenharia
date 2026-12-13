"""Micro-ondas para a interface: leitura de arquivos Touchstone, análise por frequência
(|Sij| em dB, estabilidade K/μ, ganho máximo), carta de Smith e projeto de amplificador.

As contas aqui são numéricas (NumPy, vetorizadas na frequência). As mesmas fórmulas
existem em forma simbólica em `calceng.funcoes.redes`, para uso nas expressões; os
testes conferem uma contra a outra.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass

import numpy as np
import sympy as sp

from calceng.formulas import valor_numerico
from calceng.funcoes.redes import stub_solucoes
from calceng.sessao import Sessao

MAX_TEXTO = 20_000_000
MAX_PORTAS = 32
_UNIDADES = {"hz": 1.0, "khz": 1e3, "mhz": 1e6, "ghz": 1e9, "thz": 1e12}


@dataclass
class Rede:
    f: np.ndarray  # Hz, crescente
    s: np.ndarray  # [frequência, i, j], complexo
    z0: float
    parametro: str  # parâmetro original do arquivo (S, Y ou Z)
    formato: str  # RI, MA ou DB
    versao: str  # "1" ou "2"

    @property
    def portas(self) -> int:
        return self.s.shape[1]


# ---------------------------------------------------------------- Touchstone


def _portas_do_nome(nome: str) -> int | None:
    m = re.search(r"\.s(\d+)p$", nome.strip(), re.I)
    return int(m.group(1)) if m else None


def _complexos(a: np.ndarray, b: np.ndarray, formato: str) -> np.ndarray:
    if formato == "RI":
        return a + 1j * b
    mag = a if formato == "MA" else 10 ** (a / 20)
    return mag * np.exp(1j * np.radians(b))


def ler_touchstone(texto: str, nome: str = "") -> Rede:
    """Lê um arquivo Touchstone 1.x ou 2.0 (parâmetros S, Y ou Z; formatos RI, MA, DB).

    O número de portas vem da extensão (.s2p…) ou da palavra-chave [Number of Ports].
    Dados de ruído (depois dos parâmetros do quadripolo) são ignorados.
    """
    if len(texto) > MAX_TEXTO:
        raise ValueError("arquivo grande demais (máximo 20 MB)")
    portas = _portas_do_nome(nome)
    unidade, parametro, formato, r = 1e9, "S", "MA", 50.0
    opcoes_lidas = False
    versao, ordem_21_12, referencias = "1", True, None
    numeros: list[str] = []
    lendo_ref = False

    for bruta in texto.splitlines():
        linha = bruta.split("!", 1)[0].strip()
        if not linha:
            continue
        if linha.startswith("["):
            fim = linha.find("]")
            chave = linha[1:fim].strip().lower() if fim > 0 else ""
            resto = linha[fim + 1 :].strip() if fim > 0 else ""
            lendo_ref = False
            if chave == "version":
                versao = "2"
            elif chave == "number of ports":
                portas = int(float(resto))
            elif chave == "two-port data order":
                ordem_21_12 = resto.replace(" ", "") == "21_12"
            elif chave == "reference":
                referencias = [float(x) for x in resto.split()]
                lendo_ref = True
            elif chave == "matrix format":
                if resto.lower() != "full":
                    raise ValueError(f"[Matrix Format] {resto} não é suportado (só Full)")
            elif chave in ("noise data", "end"):
                break
            continue
        if linha.startswith("#"):
            if opcoes_lidas:
                continue
            opcoes_lidas = True
            tokens = linha[1:].split()
            k = 0
            while k < len(tokens):
                t = tokens[k].lower()
                if t in _UNIDADES:
                    unidade = _UNIDADES[t]
                elif t in ("s", "y", "z", "h", "g"):
                    parametro = t.upper()
                elif t in ("db", "ma", "ri"):
                    formato = t.upper()
                elif t == "r" and k + 1 < len(tokens):
                    r = float(tokens[k + 1])
                    k += 1
                else:
                    raise ValueError(f"opção desconhecida na linha #: {tokens[k]}")
                k += 1
            continue
        if lendo_ref and referencias is not None:
            referencias += [float(x) for x in linha.split()]
            continue
        lendo_ref = False
        numeros += linha.split()

    if portas is None:
        raise ValueError(
            "não sei o número de portas: use um arquivo .s1p, .s2p, … ou Touchstone 2.0"
        )
    if not 1 <= portas <= MAX_PORTAS:
        raise ValueError(f"número de portas inválido: {portas}")
    if parametro not in ("S", "Y", "Z"):
        raise ValueError(f"parâmetros {parametro} não são suportados (use S, Y ou Z)")
    if referencias:
        if portas and len(referencias) == 1:
            referencias *= portas
        if any(abs(x - referencias[0]) > 1e-12 for x in referencias):
            raise ValueError("impedâncias de referência diferentes por porta não são suportadas")
        r = referencias[0]
    if r <= 0:
        raise ValueError("a impedância de referência deve ser positiva")

    try:
        valores = np.array([float(x) for x in numeros])
    except ValueError as exc:
        raise ValueError(f"número inválido nos dados: {exc}") from exc

    por_registro = 1 + 2 * portas * portas
    registros = []
    k, anterior = 0, -math.inf
    while k + por_registro <= len(valores):
        f = valores[k]
        if f <= anterior:  # começou o bloco de ruído do quadripolo (Touchstone 1)
            break
        registros.append(valores[k : k + por_registro])
        anterior = f
        k += por_registro
    if not registros:
        raise ValueError("nenhum dado encontrado")
    if k < len(valores) and portas != 2:
        raise ValueError("dados incompletos: o número de valores não fecha com o de portas")

    dados = np.array(registros)
    f = dados[:, 0] * unidade
    pares = dados[:, 1:].reshape(len(dados), portas * portas, 2)
    m = _complexos(pares[..., 0], pares[..., 1], formato).reshape(len(dados), portas, portas)
    if portas == 2 and ordem_21_12:
        m = m.transpose(0, 2, 1)  # arquivo: 11 21 12 22 → matriz [[11, 12], [21, 22]]

    if parametro != "S":
        if versao == "2":  # na 2.0, Y e Z vêm em ohms/siemens; na 1.x, normalizados por R
            m = m / r if parametro == "Z" else m * r
        eye = np.eye(portas)
        if parametro == "Z":
            m = (m - eye) @ np.linalg.inv(m + eye)
        else:
            m = (eye - m) @ np.linalg.inv(eye + m)
    return Rede(f, m, r, parametro, formato, versao)


# ---------------------------------------------------------------- métricas de quadripolo


def delta(s: np.ndarray) -> np.ndarray:
    return s[..., 0, 0] * s[..., 1, 1] - s[..., 0, 1] * s[..., 1, 0]


def rollett(s: np.ndarray) -> np.ndarray:
    d = np.abs(delta(s))
    with np.errstate(divide="ignore", invalid="ignore"):
        return (1 - np.abs(s[..., 0, 0]) ** 2 - np.abs(s[..., 1, 1]) ** 2 + d**2) / (
            2 * np.abs(s[..., 0, 1] * s[..., 1, 0])
        )


def mu(s: np.ndarray) -> np.ndarray:
    d = delta(s)
    with np.errstate(divide="ignore", invalid="ignore"):
        return (1 - np.abs(s[..., 0, 0]) ** 2) / (
            np.abs(s[..., 1, 1] - d * np.conj(s[..., 0, 0])) + np.abs(s[..., 0, 1] * s[..., 1, 0])
        )


def ganho_maximo(s: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(ganho em dB, True onde é MAG / False onde é MSG)."""
    k, d = rollett(s), np.abs(delta(s))
    with np.errstate(divide="ignore", invalid="ignore"):
        razao = np.abs(s[..., 1, 0] / s[..., 0, 1])
        estavel = (k > 1) & (d < 1)
        g = np.where(estavel, razao * (k - np.sqrt(np.maximum(k**2 - 1, 0))), razao)
        return 10 * np.log10(g), estavel


# ---------------------------------------------------------------- JSON


def _lista(a, digitos: int = 10) -> list:
    return [float(f"{v:.{digitos}g}") if math.isfinite(v) else None for v in np.asarray(a, float)]


def _db(x: np.ndarray) -> np.ndarray:
    with np.errstate(divide="ignore"):
        return 20 * np.log10(np.abs(x))


def analisar(rede: Rede) -> dict:
    n = rede.portas
    params = {}
    for i in range(n):
        for j in range(n):
            v = rede.s[:, i, j]
            params[f"{i + 1}{j + 1}"] = {
                "re": _lista(v.real), "im": _lista(v.imag),
                "db": _lista(_db(v), 8), "fase": _lista(np.degrees(np.angle(v)), 8),
            }  # fmt: skip
    saida = {
        "portas": n, "z0": rede.z0, "pontos": len(rede.f), "f": _lista(rede.f, 12),
        "parametro": rede.parametro, "formato": rede.formato, "versao": rede.versao, "s": params,
    }  # fmt: skip
    if n == 2:
        g, estavel = ganho_maximo(rede.s)
        saida["quadripolo"] = {
            "k": _lista(rollett(rede.s), 8),
            "mu": _lista(mu(rede.s), 8),
            "delta": _lista(np.abs(delta(rede.s)), 8),
            "gmax_db": _lista(g, 8),
            "incondicional": [bool(x) for x in estavel],
        }
    return saida


# ---------------------------------------------------------------- carta de Smith


def _complexo(texto: str, sessao: Sessao) -> complex:
    v = complex(sp.N(valor_numerico(texto, sessao)))
    if not (math.isfinite(v.real) and math.isfinite(v.imag)):
        raise ValueError("valor não finito")
    return v


def _circulo_gama(centro: complex, raio: float, pontos: int = 241) -> dict:
    """Círculo no plano Γ como impedâncias normalizadas (o que a carta de Smith desenha).

    Pontos fora da carta (|Γ| > 1) viram None.
    """
    phi = np.linspace(0, 2 * np.pi, pontos)
    g = centro + raio * np.exp(1j * phi)
    with np.errstate(divide="ignore", invalid="ignore"):
        z = (1 + g) / (1 - g)
    fora = np.abs(g) > 1 + 1e-9
    z = np.where(fora, np.nan + 0j, z)
    return {"re": _lista(z.real, 8), "im": _lista(z.imag, 8)}


def _gama_info(g: complex) -> dict:
    with np.errstate(divide="ignore"):
        z = (1 + g) / (1 - g) if g != 1 else complex(math.inf, 0)
    m = abs(g)
    return {
        "gama": [g.real, g.imag],
        "modulo": m,
        "angulo": math.degrees(math.atan2(g.imag, g.real)),
        "z": [z.real, z.imag] if math.isfinite(z.real) else None,
        "vswr": (1 + m) / (1 - m) if m < 1 else None,
        "rl_db": -20 * math.log10(m) if m > 0 else None,
    }


def smith(pedido: dict, sessao: Sessao) -> dict:
    """Pontos na carta de Smith: cada item é uma impedância (Ω) ou um Γ.

    pedido = {"z0": "50", "itens": [{"id": "1", "valor": "60 - 80i", "tipo": "z" | "gama"}]}
    """
    z0 = _complexo(str(pedido.get("z0") or "50"), sessao)
    if abs(z0.imag) > 1e-12 or z0.real <= 0:
        raise ValueError("Z0 deve ser real e positiva")
    z0 = z0.real
    saida = []
    for item in pedido.get("itens", []):
        texto = str(item.get("valor", "")).strip()
        r: dict = {"id": str(item.get("id", ""))}
        if not texto:
            saida.append({**r, "ok": False, "erro": ""})
            continue
        try:
            v = _complexo(texto, sessao)
            if item.get("tipo") == "gama":
                g = v
                zl = z0 * (1 + g) / (1 - g) if g != 1 else None
            else:
                zl = v
                g = (v - z0) / (v + z0) if v != -z0 else complex(math.inf)
            if abs(g) > 1e6:
                raise ValueError("ponto fora da carta")
            info = _gama_info(g)
            info["zl"] = [zl.real, zl.imag] if zl is not None else None
            info["circulo"] = _circulo_gama(0, min(abs(g), 1.0))
            info["tocos"] = []
            if zl is not None and zl.real > 0 and abs(g) > 1e-12:
                info["tocos"] = [
                    {"d": d, "aberto": lo, "curto": ls} for d, lo, ls in stub_solucoes(zl, z0)
                ]
            saida.append({**r, "ok": True, **info})
        except Exception as exc:  # noqa: BLE001 — o erro aparece ao lado do item
            saida.append({**r, "ok": False, "erro": str(exc)})
    return {"z0": z0, "itens": saida}


# ---------------------------------------------------------------- amplificador


def _conj_match(c: complex, b: float) -> complex:
    raiz = np.sqrt(complex(b * b - 4 * abs(c) ** 2))
    return complex((b - raiz) / (2 * c) if b > 0 else (b + raiz) / (2 * c))


def _gtu_max(s: np.ndarray) -> float | None:
    """Ganho de transdutor unilateral máximo (dB), com S12 = 0 e as duas portas casadas."""
    s11, s22 = abs(s[0, 0]), abs(s[1, 1])
    if s11 >= 1 or s22 >= 1:
        return None
    return float(10 * np.log10(abs(s[1, 0]) ** 2 / ((1 - s11**2) * (1 - s22**2))))


def amplificador(pedido: dict, sessao: Sessao) -> dict:
    """Análise de um transistor (quadripolo) numa frequência: estabilidade, ganho máximo,
    casamento conjugado e círculos de estabilidade.

    pedido = {"s11": "0.72∠-116°", "s21": …, "s12": …, "s22": …}
    """
    s = np.array(
        [[_complexo(str(pedido.get(f"s{i}{j}", "")), sessao) for j in (1, 2)] for i in (1, 2)]
    )
    if s[1, 0] == 0:
        raise ValueError("S21 = 0: não há ganho")
    d = complex(delta(s))
    k, m = float(rollett(s)), float(mu(s))
    g, estavel = ganho_maximo(s)
    incondicional = bool(estavel)
    saida: dict = {
        "delta": [d.real, d.imag], "delta_mod": abs(d), "k": k, "mu": m,
        "gmax_db": float(g), "tipo_ganho": "MAG" if incondicional else "MSG",
        "incondicional": incondicional,
        "gtu_db": _gtu_max(s),
    }  # fmt: skip

    circulos = {}
    for nome, sii, sjj in (("entrada", s[0, 0], s[1, 1]), ("saida", s[1, 1], s[0, 0])):
        den = abs(sii) ** 2 - abs(d) ** 2
        if abs(den) < 1e-15:
            continue
        centro = np.conj(sii - d * np.conj(sjj)) / den
        raio = abs(s[0, 1] * s[1, 0] / den)
        # Γ = 0 (casado) é estável se |Sjj| < 1; a região estável é a que contém (ou não) a origem
        origem_dentro = abs(centro) < raio
        origem_estavel = abs(sjj) < 1
        circulos[nome] = {
            "centro": [float(centro.real), float(centro.imag)],
            "raio": float(raio),
            "estavel_dentro": bool(origem_dentro == origem_estavel),
            "pontos": _circulo_gama(complex(centro), raio),
        }
    saida["circulos"] = circulos

    if incondicional:
        b1 = 1 + abs(s[0, 0]) ** 2 - abs(s[1, 1]) ** 2 - abs(d) ** 2
        b2 = 1 + abs(s[1, 1]) ** 2 - abs(s[0, 0]) ** 2 - abs(d) ** 2
        gs = _conj_match(s[0, 0] - d * np.conj(s[1, 1]), b1)
        gl = _conj_match(s[1, 1] - d * np.conj(s[0, 0]), b2)
        saida["gs"] = _gama_info(gs)
        saida["gl"] = _gama_info(gl)
    return saida
