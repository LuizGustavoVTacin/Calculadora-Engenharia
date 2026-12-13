"""Empacota o núcleo (core/calceng) em web/public/py/calceng.zip para o Pyodide."""

import zipfile
from pathlib import Path

raiz = Path(__file__).resolve().parents[2]
pacote = raiz / "core" / "calceng"
saida = raiz / "web" / "public" / "py" / "calceng.zip"
saida.parent.mkdir(parents=True, exist_ok=True)

with zipfile.ZipFile(saida, "w", zipfile.ZIP_DEFLATED) as zf:
    for arquivo in sorted(pacote.rglob("*.py")):
        zf.write(arquivo, arquivo.relative_to(pacote.parent).as_posix())

print(f"Núcleo empacotado: {saida.relative_to(raiz)}")
