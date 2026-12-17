"""Gera uma pasta nova sem copiar bases ou configurações da máquina."""
import subprocess
import sys
from pathlib import Path

raiz = Path(__file__).resolve().parents[2]
if sys.prefix == sys.base_prefix:
    raise SystemExit("Use o Python do ambiente virtual Qt.")
destino = raiz / ".venv" / "build-oficial"
destino.mkdir(exist_ok=True)
subprocess.run([sys.executable, "-I", "-m", "PyInstaller",
                "--workpath", str(destino/"work"), "--distpath", str(destino/"dist"),
                str(raiz/"ProjEstoque.spec")], cwd=destino, check=True)
