"""Unidade de persistência de um estabelecimento, sem abertura implícita."""
from contextlib import contextmanager

from dados.esquema_estoque import preparar_esquema
from dados.paths import database_path
from dados.servicos_produtos import ServicoProdutos
from dados.sqlite_local import conectar, transacao
from dados.sync import SyncTracker


class BancoEstoque:
    def __init__(self, chave, nome):
        self.chave = chave
        self.nome = nome
        self._con = None
        self._escopos = 0
        self.DB = None
        self.sync_tracker = None
        self.servico_produtos = None

    @property
    def con(self):
        if self._con is None:
            raise RuntimeError(f"Banco de {self.chave} não inicializado.")
        return self._con

    def abrir(self, raiz, sessao, *, preparar=True, timeout=5.0):
        if self._con is not None:
            raise RuntimeError(f"Banco de {self.chave} já aberto.")
        if preparar:
            caminho = database_path(self.chave, "estoque.db", raiz=raiz)
        else:
            caminho = raiz / self.chave / "estoque.db"
            if not caminho.is_file():
                raise FileNotFoundError(caminho)
        con = conectar(caminho, timeout=timeout)
        try:
            if preparar:
                preparar_esquema(con)
            tracker = SyncTracker(con, initialize=preparar)
            servico = ServicoProdutos(con, tracker, self.nome, sessao)
        except BaseException:
            con.close()
            raise
        self.DB, self._con = caminho, con
        self.sync_tracker, self.servico_produtos = tracker, servico

    def fechar(self):
        if self._con is not None:
            # close descarta qualquer escrita ainda não confirmada.
            self._con.close()
            self._con = self.DB = self.sync_tracker = self.servico_produtos = None

    @contextmanager
    def conexao_independente(self, sessao, *, timeout=5.0):
        """Abrir e encerrar na própria thread. Não executar DDL nem recuperar a fila."""
        caminho = self.DB
        if caminho is None:
            raise RuntimeError("Inicialize o banco principal antes de abrir outra conexão.")
        local = BancoEstoque(self.chave, self.nome)
        local.abrir(caminho.parent.parent, sessao, preparar=False, timeout=timeout)
        try:
            yield local
        finally:
            local.fechar()

    @contextmanager
    def transacao(self):
        with transacao(self.con):
            self._escopos += 1
            try:
                yield
            finally:
                self._escopos -= 1

    def q(self, sql, parametros=()):
        return self.con.execute(sql, parametros).fetchall()

    def _gravar(self, sql, parametros):
        cur = self.con.execute(sql, parametros)
        if cur.rowcount > 0:
            self.sync_tracker.record_sql(sql, parametros, cur.lastrowid)
        return cur

    def run(self, sql, parametros=()):
        with self.transacao():
            return self._gravar(sql, parametros)

    # Compatibilidade com os lotes manuais das telas, até a extração de cada caso de uso.
    def execute(self, sql, parametros=()):
        if self._escopos:
            return self.run(sql, parametros)
        try:
            return self._gravar(sql, parametros)
        except BaseException:
            self.rollback()
            raise

    def commit(self):
        if self._escopos:
            raise RuntimeError("O escopo transacional controla a confirmação.")
        try:
            self.con.commit()
        except BaseException:
            self.rollback()
            raise

    def rollback(self):
        if self._escopos:
            raise RuntimeError("O escopo transacional controla a reversão.")
        self.con.rollback()
