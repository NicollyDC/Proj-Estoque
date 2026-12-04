import sqlite3
from dados.paths import database_path


DB = database_path("usuarios", "usuarios.db")

DB.parent.mkdir(parents=True, exist_ok=True)


def conectar():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con


def q(sql, params=()):
    with conectar() as con:
        return con.execute(sql, params).fetchall()


def run(sql, params=()):
    with conectar() as con:
        con.execute(sql, params)
        con.commit()


def criar_tabelas():
    with conectar() as con:
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS usuarios(
                id INTEGER PRIMARY KEY,
                usuario TEXT UNIQUE NOT NULL,
                nome TEXT NOT NULL,
                senha_hash TEXT NOT NULL,
                salt TEXT NOT NULL,
                perfil TEXT NOT NULL DEFAULT 'operador',
                estabelecimento TEXT NOT NULL DEFAULT 'ambos',
                ativo INTEGER NOT NULL DEFAULT 1
            )
            """
        )

        colunas = {
            linha[1]
            for linha in con.execute("PRAGMA table_info(usuarios)")
        }
        if "estabelecimento" not in colunas:
            con.execute(
                "ALTER TABLE usuarios ADD COLUMN estabelecimento TEXT NOT NULL DEFAULT 'ambos'"
            )

        # Administradores existentes mantêm acesso geral após a migração.
        con.execute(
            "UPDATE usuarios SET estabelecimento='geral' "
            "WHERE perfil='admin' AND estabelecimento='ambos'"
        )

        con.commit()


criar_tabelas()
