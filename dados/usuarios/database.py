"""Usuários locais. Cada operação possui uma conexão de curta duração."""
from contextlib import closing

from dados.paths import database_path
from dados.sqlite_local import conectar as abrir_sqlite, transacao

DB = None


def inicializar(raiz):
    global DB
    if DB is not None:
        raise RuntimeError("Banco de usuários já inicializado.")
    caminho = database_path("usuarios", "usuarios.db", raiz=raiz)
    with closing(abrir_sqlite(caminho)) as con:
        criar_tabelas(con)
    DB = caminho


def fechar():
    global DB
    DB = None


def conectar():
    if DB is None:
        raise RuntimeError("Banco de usuários não inicializado.")
    return abrir_sqlite(DB)


def q(sql, params=()):
    with closing(conectar()) as con:
        return con.execute(sql, params).fetchall()


def run(sql, params=()):
    with closing(conectar()) as con, transacao(con):
        con.execute(sql, params)


def criar_tabelas(con):
    with transacao(con):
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
