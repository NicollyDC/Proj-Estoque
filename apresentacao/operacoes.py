"""Uma conexão por comando, vinculada à sessão e à raiz ativa."""
from copy import copy
from contextlib import closing, contextmanager
from dados.banco_estoque import BancoEstoque
from dados.sync import SyncTracker
from dados.usuarios import database, servico
from .cenario import laboratorio


class BasesLocais(dict):
    demonstracao = False
    ativa = False

    def executar(self, sessao, chave, funcao, *args):
        if not self.ativa or not sessao.esta_logado():
            raise PermissionError("Sessão encerrada.")
        if chave is None:
            if database.DB != self.usuarios:
                raise PermissionError("Base de usuários inválida.")
            return funcao(sessao, servico.contexto(sessao), *args)
        if chave != sessao.estabelecimento_atual or not sessao.tem_acesso_estabelecimento(chave):
            raise PermissionError("Estabelecimento indisponível.")
        if self[chave] != self.raiz / chave / "estoque.db":
            raise PermissionError("Caminho de estoque inválido.")
        db = BancoEstoque(chave, "Hotel Lorde Camburi" if chave == "hotel" else "Restaurante")
        db.abrir(self.raiz, copy(sessao), preparar=False)
        try:
            return funcao(db, *args)
        finally:
            db.fechar()


@contextmanager
def sinteticas(n=1000, *, senha):
    from dados.sqlite_local import conectar
    with laboratorio(n) as originais:
        arquivos = BasesLocais()
        arquivos.demonstracao = True
        arquivos.raiz = originais["hotel"].parent
        for chave, origem in originais.items():
            alvo = arquivos.raiz / chave / "estoque.db"
            alvo.parent.mkdir()
            origem.rename(alvo)
            arquivos[chave] = alvo
            with closing(conectar(alvo)) as con:
                SyncTracker(con)
        database.inicializar(arquivos.raiz)
        try:
            arquivos.usuarios = database.DB
            servico.criar_usuario_admin("laboratorio", "Laboratório", senha)
            arquivos.ativa = True
            yield arquivos, arquivos.usuarios
        finally:
            arquivos.ativa = False
            database.fechar()
