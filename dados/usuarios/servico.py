"""Autenticação local e administração no escopo da sessão."""
from contextlib import closing
import hashlib
import secrets
import sqlite3

from dados.sqlite_local import transacao
from dados.usuarios.database import conectar, q


ITERACOES = 600_000


# ============================================================
# FUNÇÕES DE AUTENTICAÇÃO
# ============================================================

def normalizar_usuario(usuario):
    return usuario.strip().lower()


def usuario_valido(usuario):
    if not usuario:
        return False

    if len(usuario) < 3:
        return False

    if len(usuario) > 30:
        return False

    permitido = usuario.replace("_", "").replace(".", "")

    return permitido.isalnum()


def gerar_senha(senha):
    salt = secrets.token_bytes(16)

    senha_hash = hashlib.pbkdf2_hmac(
        "sha256",
        senha.encode("utf-8"),
        salt,
        ITERACOES
    )

    return salt.hex(), senha_hash.hex()


def verificar_senha(senha, salt_hex, hash_hex):
    salt = bytes.fromhex(salt_hex)

    senha_hash = hashlib.pbkdf2_hmac(
        "sha256",
        senha.encode("utf-8"),
        salt,
        ITERACOES
    )

    return secrets.compare_digest(
        senha_hash.hex(),
        hash_hex
    )


def existem_usuarios():
    resultado = q(
        "SELECT COUNT(*) AS total FROM usuarios"
    )

    return resultado[0]["total"] > 0


def validar_cadastro(usuario, nome, senha):
    if not nome.strip() or not usuario_valido(normalizar_usuario(usuario)):
        raise ValueError("Informe nome e usuário válidos.")
    validar_senha(senha)


def validar_senha(senha):
    if len(senha) < 6:
        raise ValueError("A senha deve ter pelo menos 6 caracteres.")


def criar_usuario_admin(usuario, nome, senha):
    """Primeiro acesso local. Revalidar a base vazia sob reserva de escrita."""
    validar_cadastro(usuario, nome, senha)
    salt, digest = gerar_senha(senha)
    with closing(conectar()) as con, transacao(con):
        if con.execute("SELECT 1 FROM usuarios LIMIT 1").fetchone():
            raise ValueError("O primeiro administrador já foi cadastrado.")
        con.execute("""INSERT INTO usuarios(usuario,nome,senha_hash,salt,perfil,estabelecimento,ativo)
                       VALUES(?,?,?,?,'admin','geral',1)""",
                    (normalizar_usuario(usuario), nome.strip(), digest, salt))


def autenticar(usuario, senha, *, consultar=None):
    usuario = normalizar_usuario(usuario)

    resultado = (consultar or q)(
        """
        SELECT *
        FROM usuarios
        WHERE usuario = ?
          AND ativo = 1
        """,
        (usuario,)
    )

    if not resultado:
        return None

    usuario_db = resultado[0]

    if verificar_senha(
        senha,
        usuario_db["salt"],
        usuario_db["senha_hash"]
    ):
        return usuario_db

    return None


def contexto(sessao):
    if sessao.estabelecimento in {"hotel", "restaurante"}:
        return sessao.estabelecimento
    return sessao.estabelecimento_atual


def autorizar(sessao, operacao, escopo):
    if not sessao.tem_permissao("usuarios." + operacao) or contexto(sessao) != escopo:
        raise ValueError("Acesso não autorizado. Confira a sessão e o estabelecimento.")


def listar(sessao, escopo, *, consultar=None):
    autorizar(sessao, "visualizar", escopo)
    sql = "SELECT id, nome, usuario, perfil, estabelecimento, ativo FROM usuarios"
    if escopo in ("hotel", "restaurante"):
        return (consultar or q)(sql + " WHERE estabelecimento=? ORDER BY nome", (escopo,))
    return (consultar or q)(sql + " ORDER BY nome")


def criar(sessao, escopo, usuario, nome, senha, perfil, destino):
    autorizar(sessao, "criar", escopo)
    validar_cadastro(usuario, nome, senha)
    if perfil not in ("admin", "operador"):
        raise ValueError("Selecione um perfil válido.")
    if escopo in ("hotel", "restaurante") and destino != escopo:
        raise ValueError("Estabelecimento fora do contexto.")
    permitidos = ("hotel", "restaurante", "geral" if perfil == "admin" else "ambos")
    if destino not in permitidos or (destino == "geral" and escopo != "geral"):
        raise ValueError("Selecione o estabelecimento para este perfil.")
    salt, digest = gerar_senha(senha)
    with closing(conectar()) as con, transacao(con):
        try:
            return con.execute("""INSERT INTO usuarios
                (usuario,nome,senha_hash,salt,perfil,estabelecimento,ativo)
                VALUES(?,?,?,?,?,?,1)""",
                (normalizar_usuario(usuario), nome.strip(), digest, salt, perfil, destino)).lastrowid
        except sqlite3.IntegrityError as erro:
            if erro.sqlite_errorcode != sqlite3.SQLITE_CONSTRAINT_UNIQUE:
                raise
            raise ValueError("Este usuário já está cadastrado.") from erro


def _alvo(con, uid, escopo):
    alvo = con.execute("SELECT perfil,estabelecimento,ativo FROM usuarios WHERE id=?", (uid,)).fetchone()
    if not alvo or (escopo in ("hotel", "restaurante") and alvo["estabelecimento"] != escopo):
        raise ValueError("Usuário indisponível neste estabelecimento.")
    return alvo


def definir_ativo(sessao, escopo, uid, ativo):
    autorizar(sessao, "ativar" if ativo else "desativar", escopo)
    uid = int(uid)
    with closing(conectar()) as con, transacao(con):
        alvo = _alvo(con, uid, escopo)
        if not ativo and uid == sessao.usuario_id:
            raise ValueError("Você não pode desativar seu próprio usuário.")
        if not ativo and alvo["perfil"] == "admin":
            outro = con.execute("""SELECT 1 FROM usuarios WHERE perfil='admin'
                AND ativo=1 AND estabelecimento=? AND id<>? LIMIT 1""",
                (alvo["estabelecimento"], uid)).fetchone()
            if not outro:
                raise ValueError("Não é possível desativar o último administrador ativo deste estabelecimento.")
        con.execute("UPDATE usuarios SET ativo=? WHERE id=?", (int(bool(ativo)), uid))


def redefinir_senha(sessao, escopo, uid, senha):
    autorizar(sessao, "redefinir_senha", escopo)
    validar_senha(senha)
    salt, digest = gerar_senha(senha)
    with closing(conectar()) as con, transacao(con):
        if not _alvo(con, uid, escopo)["ativo"]:
            raise ValueError("Não é possível redefinir a senha de usuário inativo.")
        con.execute("UPDATE usuarios SET senha_hash=?, salt=? WHERE id=?", (digest, salt, uid))
