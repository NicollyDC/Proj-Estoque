"""Identificação local por estabelecimento. Não executa código de configuração."""
import ast
import os
from pathlib import Path
import re
import sys


def cnpj(chave):
    if chave not in ("hotel", "restaurante"):
        raise ValueError("Estabelecimento inválido")
    valor = os.environ.get("PROJ_ESTOQUE_CNPJ_" + chave.upper())
    if valor is None:
        raiz = Path(__file__).resolve().parents[1]
        if getattr(sys, "frozen", False):
            raiz = Path(sys.executable).resolve().parent
            if raiz.parent.name.casefold() == "dist":
                raiz = raiz.parent.parent
        arquivo = raiz / ("estoque_" + chave) / "config.py"
        if not arquivo.is_file():
            return ""
        for no in ast.parse(arquivo.read_text("utf-8-sig")).body:
            if isinstance(no, ast.Assign) and any(isinstance(t, ast.Name) and
                    t.id == "CNPJ_ESTABELECIMENTO" for t in no.targets):
                valor = ast.literal_eval(no.value)
    if not isinstance(valor, str) or not re.fullmatch("[0-9]{14}", valor):
        raise ValueError("Confira o CNPJ configurado para " + chave)
    return valor
