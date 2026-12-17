"""Localização dos dados persistentes do Proj-Estoque."""

import os
from pathlib import Path
import sys


def data_root():
    """Retorna a raiz dos dados de acordo com o modo de execução."""
    configurada = os.environ.get("PROJ_ESTOQUE_DATA_DIR")
    if configurada:
        return Path(configurada).expanduser()

    if getattr(sys, "frozen", False):
        local_app_data = os.environ.get("LOCALAPPDATA")
        if local_app_data:
            base = Path(local_app_data)
        else:
            base = Path.home() / "AppData" / "Local"
        return base / "Proj-Estoque" / "dados"

    return Path(__file__).resolve().parent


def database_path(*parts, raiz=None):
    """Retorna o caminho de um banco e cria sua pasta, se necessário."""
    caminho = (data_root() if raiz is None else raiz).joinpath(*parts)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    return caminho
