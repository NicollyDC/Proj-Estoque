"""Prepara arquivos de um único estabelecimento para o armazenamento privado."""

from contextlib import closing
from pathlib import Path
from tempfile import NamedTemporaryFile
import json
import sqlite3


def _conectar_somente_leitura(arquivo):
    uri = Path(arquivo).resolve().as_uri() + "?mode=ro"
    return sqlite3.connect(uri, uri=True)


def resumir_notas(arquivo):
    """Exporta apenas notas que podem ser localizadas pela chave da NF-e."""
    with closing(_conectar_somente_leitura(arquivo)) as con:
        notas = con.execute("""
            SELECT trim(chave), fornecedor, data
            FROM notas
            WHERE length(trim(chave)) = 44 AND trim(chave) NOT GLOB '*[^0-9]*'
            ORDER BY data, id
        """).fetchall()
    resumo = [
        {"chave": chave, "fornecedor": fornecedor, "data": data}
        for chave, fornecedor, data in notas
    ]
    return json.dumps(resumo, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def criar_backup_estoque(arquivo, destino):
    """Grava um snapshot consistente, inclusive com alterações no WAL."""
    origem = Path(arquivo).resolve()
    destino = Path(destino).resolve()
    if origem == destino:
        raise ValueError("Escolha um destino separado do banco original.")
    if destino.exists():
        raise FileExistsError(destino)
    with NamedTemporaryFile(dir=destino.parent, suffix=".sqlite", delete=False) as temporario:
        rascunho = Path(temporario.name)
    try:
        with closing(_conectar_somente_leitura(origem)) as con, closing(sqlite3.connect(rascunho)) as copia:
            con.backup(copia)
            if copia.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
                raise sqlite3.DatabaseError("O backup não passou na verificação do SQLite.")
        # Reserva o nome sem sobrescrever um backup que já exista.
        destino.touch(exist_ok=False)
        try:
            rascunho.replace(destino)
        except OSError:
            destino.unlink()
            raise
    finally:
        rascunho.unlink(missing_ok=True)
    return destino
