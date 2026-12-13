"""Matrizes e álgebra linear: escalonamento, posto, inversa, autovalores e autovetores,
decomposições (LU, QR, Cholesky, valores singulares), normas, produtos e sistemas lineares.

Vetores são matrizes coluna ([1, 2, 3]) ou linha ([[1, 2, 3]]).
"""

from __future__ import annotations

import numpy as np
import sympy as sp

from calceng.lista import Lista
from calceng.registro import funcao

_s = sp.sympify


def matriz(descricao: str, formula: str, exemplo: str, **kw):
    return funcao("Matrizes", descricao, formula, exemplo=exemplo, **kw)


def _m(m, nome: str = "M", quadrada: bool = False) -> sp.Matrix:
    if isinstance(m, Lista):
        m = sp.Matrix(list(m.args))
    if not isinstance(m, sp.MatrixBase):
        raise ValueError(f"{nome} deve ser uma matriz, ex.: [[1, 2], [3, 4]]")
    m = sp.Matrix(m)
    if quadrada and m.rows != m.cols:
        raise ValueError(f"{nome} deve ser quadrada ({m.rows}×{m.cols})")
    return m


def _vetor(v, nome: str = "v") -> sp.Matrix:
    v = _m(v, nome)
    if 1 not in v.shape:
        raise ValueError(f"{nome} deve ser um vetor")
    return v.reshape(len(v), 1)


def _numerica(m: sp.Matrix) -> bool:
    return not m.free_symbols and m.has(sp.Float)


def _np(m: sp.Matrix) -> np.ndarray:
    return np.array(m.evalf(20).tolist(), dtype=complex)


def _sp(x: complex, digitos: int = 15):
    re_, im_ = float(np.real(x)), float(np.imag(x))
    if abs(im_) <= 1e-12 * max(1.0, abs(re_)):
        return sp.Float(re_, digitos)
    return sp.Float(re_, digitos) + sp.I * sp.Float(im_, digitos)


@matriz(
    "Forma escalonada reduzida por linhas (Gauss-Jordan)", "RREF(M)", "rref([[1, 2, 3], [4, 5, 6]])"
)
def rref(M):
    return _m(M).rref()[0]


@matriz("Posto (número de linhas linearmente independentes)", "rank(M)", "rank([[1, 2], [2, 4]])")
def rank(M):
    return sp.Integer(_m(M).rank())


@matriz("Matriz inversa (o mesmo que M^-1)", "M⁻¹", "inv([[1, 2], [3, 4]])")
def inv(M):
    if not isinstance(M, sp.MatrixBase | Lista):
        return 1 / _s(M)
    M = _m(M, quadrada=True)
    if M.det() == 0:
        raise ValueError("matriz singular (determinante zero): não tem inversa")
    return M.inv()


@matriz(
    "Matriz adjunta clássica (adjugada): M·adj(M) = det(M)·I", "adj(M)", "adj([[1, 2], [3, 4]])"
)
def adj(M):
    return _m(M, quadrada=True).adjugate()


@matriz(
    "Autovalores, repetidos conforme a multiplicidade",
    "det(M − λI) = 0",
    "eigvals([[2, 0], [0, 3]])",
)
def eigvals(M):
    M = _m(M, quadrada=True)
    if _numerica(M):
        return Lista(
            *[_sp(v) for v in sorted(np.linalg.eigvals(_np(M)), key=lambda z: (z.real, z.imag))]
        )
    valores = []
    for v, mult in sorted(M.eigenvals().items(), key=lambda kv: sp.default_sort_key(kv[0])):
        valores += [v] * mult
    return Lista(*valores)


@matriz(
    "Autovetores e autovalores: {P, D} com M = P·D·P⁻¹ (colunas de P = autovetores)",
    "M = P·D·P⁻¹",
    "eigvects([[2, 1], [1, 2]])",
)
def eigvects(M):
    M = _m(M, quadrada=True)
    if _numerica(M):
        w, v = np.linalg.eig(_np(M))
        ordem = np.lexsort((w.imag, w.real))
        P = sp.Matrix([[_sp(v[i, j]) for j in ordem] for i in range(M.rows)])
        return Lista(P, sp.diag(*[_sp(w[j]) for j in ordem]))
    if not M.is_diagonalizable():
        raise ValueError("a matriz não é diagonalizável (faltam autovetores independentes)")
    P, D = M.diagonalize(sort=True)
    return Lista(P, D)


@matriz("Polinômio característico em x", "p(x) = det(x·I − M)", "charpoly([[1, 2], [3, 4]], x)")
def charpoly(M, x=None):
    x = sp.Symbol("x") if x is None else x
    return _m(M, quadrada=True).charpoly(x).as_expr()


def _base(vetores: list, vazio: str) -> sp.Matrix:
    if not vetores:
        raise ValueError(vazio)
    return sp.Matrix.hstack(*vetores)


@matriz(
    "Base do espaço nulo (núcleo): colunas v com M·v = 0",
    "N(M) = {v : M·v = 0}",
    "nullspace([[1, 2], [2, 4]])",
)
def nullspace(M):
    return _base(_m(M).nullspace(), "o núcleo só tem o vetor nulo (colunas independentes)")


@matriz("Base do espaço coluna (imagem)", "C(M)", "colspace([[1, 2], [2, 4]])")
def colspace(M):
    return _base(_m(M).columnspace(), "a matriz é nula")


@matriz(
    "Decomposição LU com pivotamento: {L, U, P} com P·M = L·U",
    "P·M = L·U",
    "lu([[0, 1], [2, 3]])",
)
def lu(M):
    M = _m(M, quadrada=True)
    L, U, trocas = M.LUdecomposition()
    P = sp.eye(M.rows)
    for i, j in trocas:
        P.row_swap(i, j)
    return Lista(L, U, P)


@matriz("Decomposição QR: {Q, R} com M = Q·R, Q ortonormal", "M = Q·R", "qr([[1, 1], [1, 0]])")
def qr(M):
    Q, R = _m(M).QRdecomposition()
    return Lista(Q, R)


@matriz(
    "Decomposição de Cholesky: L triangular inferior com M = L·Lᴴ (M hermitiana positiva definida)",
    "M = L·Lᴴ",
    "chol([[4, 2], [2, 3]])",
)
def chol(M):
    M = _m(M, quadrada=True)
    if not M.is_hermitian:
        raise ValueError("a matriz precisa ser simétrica (hermitiana)")
    try:
        return M.cholesky(hermitian=True)
    except ValueError as exc:
        raise ValueError("a matriz não é positiva definida") from exc


@matriz(
    "Valores singulares (numéricos, em ordem decrescente)",
    "σi = √(autovalores de Mᴴ·M)",
    "svd([[3, 0], [4, 5]])",
)
def svd(M):
    M = _m(M)
    if M.free_symbols:
        raise ValueError("svd precisa de uma matriz numérica")
    return Lista(*[sp.Float(float(x), 15) for x in np.linalg.svd(_np(M), compute_uv=False)])


@matriz(
    "Número de condição na norma 2 (σmax/σmin)",
    "κ(M) = σmax/σmin",
    "cond([[1, 2], [3, 4]])",
)
def cond(M):
    M = _m(M, quadrada=True)
    if M.free_symbols:
        raise ValueError("cond precisa de uma matriz numérica")
    return sp.Float(float(np.linalg.cond(_np(M))), 15)


@matriz(
    "Norma de vetor (p = 2 padrão, 1, oo…) ou de matriz (p = 2: espectral; sem p: Frobenius)",
    "‖v‖p = (Σ|vi|^p)^(1/p)",
    "norm([3, 4])",
    sintaxe="norm(v, [p])",
)
def norm(v, p=None):
    v = _m(v, "v")
    if 1 in v.shape:
        return v.norm(2 if p is None else p)
    return v.norm() if p is None else v.norm(p)


@matriz("Produto escalar u·v", "u·v = Σ ui·vi", "dot([1, 2, 3], [4, 5, 6])")
def dot(u, v):
    u, v = _vetor(u, "u"), _vetor(v, "v")
    if len(u) != len(v):
        raise ValueError("vetores de tamanhos diferentes")
    return sp.expand(sum(a * b for a, b in zip(u, v, strict=True)))


@matriz("Produto vetorial u × v (vetores de 3 componentes)", "u × v", "cross([1, 0, 0], [0, 1, 0])")
def cross(u, v):
    u, v = _vetor(u, "u"), _vetor(v, "v")
    if len(u) != 3 or len(v) != 3:
        raise ValueError("o produto vetorial precisa de vetores de 3 componentes")
    return u.cross(v)


@matriz("Produto de Kronecker A ⊗ B", "A ⊗ B = [aij·B]", "kron([[1, 2]], [[1], [1]])")
def kron(A, B):
    A, B = _m(A, "A"), _m(B, "B")
    return sp.Matrix(sp.BlockMatrix([[A[i, j] * B for j in range(A.cols)] for i in range(A.rows)]))


@matriz("Exponencial de matriz e^M", "e^M = Σ Mⁿ/n!", "expm([[0, 1], [-1, 0]])")
def expm(M):
    M = _m(M, quadrada=True)
    return sp.simplify(M.exp()) if not _numerica(M) else M.exp().evalf(20)


@matriz(
    "Resolve o sistema linear A·x = b: solução única, ou a geral (parâmetros τ0, τ1…) "
    "se houver infinitas",
    "A·x = b",
    "linsys([[1, 1], [1, -1]], [3, 1])",
)
def linsys(A, b):
    A, b = _m(A, "A"), _vetor(b, "b")
    if A.rows != len(b):
        raise ValueError(f"A tem {A.rows} linhas e b tem {len(b)} elementos")
    try:
        x, params = A.gauss_jordan_solve(b)
    except ValueError as exc:
        raise ValueError("sistema impossível (sem solução)") from exc
    if params.shape[0]:
        nomes = {p: sp.Symbol(f"τ{k}") for k, p in enumerate(params)}
        x = x.xreplace(nomes)
    return x
