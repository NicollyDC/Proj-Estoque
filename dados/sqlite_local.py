"""Conexões pertencem à thread que as abriu. Não repetir escritas automaticamente."""
from contextlib import contextmanager
import sqlite3
import uuid


def conectar(caminho, *, timeout=5.0):
    con = sqlite3.connect(caminho, timeout=timeout)
    try:
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA foreign_keys = ON")
        if con.execute("PRAGMA foreign_keys").fetchone()[0] != 1:
            raise RuntimeError("SQLite sem integridade referencial ativa.")
        return con
    except BaseException:
        con.close()
        raise


@contextmanager
def transacao(con):
    """Reserva a escrita antes das leituras definitivas. Preserva a transação externa."""
    ponto = f"op_{uuid.uuid4().hex}" if con.in_transaction else None
    # SQLITE_BUSY aqui não adquiriu a transação. Propagar sem repetir a operação.
    con.execute(f"SAVEPOINT {ponto}" if ponto else "BEGIN IMMEDIATE")
    try:
        yield
        if ponto:
            con.execute(f"RELEASE SAVEPOINT {ponto}")
        else:
            con.commit()
    except BaseException:
        if ponto and con.in_transaction:
            con.execute(f"ROLLBACK TO SAVEPOINT {ponto}")
            con.execute(f"RELEASE SAVEPOINT {ponto}")
        else:
            con.rollback()
        raise
