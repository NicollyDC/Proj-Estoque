"""Serviços compartilhados para alterações auditáveis de produtos."""

from contextlib import contextmanager
from datetime import datetime
import math
import uuid

from dados.estoque import normalizar_destinacao


class ServicoProdutos:
    """Aplica alterações de destinação/preço e sua auditoria atomicamente.

    Cada instância fica vinculada a uma conexão, estabelecimento e sessão do
    aplicativo. O contexto SQLite é privado da instância e permanece ativo
    somente durante as gravações realizadas por estes métodos.
    """

    def __init__(self, conexao, sync_tracker, estabelecimento, sessao):
        self.conexao = conexao
        self.sync_tracker = sync_tracker
        self.estabelecimento = estabelecimento
        self.sessao = sessao
        self._auditoria_ativa = False
        conexao.create_function(
            "proj_estoque_auditoria_ativa",
            0,
            lambda: int(self._auditoria_ativa),
        )
        conexao.create_function(
            "proj_estoque_estabelecimento", 0, lambda: self.estabelecimento
        )

    @contextmanager
    def transacao(self):
        propria = not self.conexao.in_transaction
        savepoint = f"produto_{uuid.uuid4().hex}"
        if propria:
            self.conexao.execute("BEGIN IMMEDIATE")
        else:
            self.conexao.execute(f"SAVEPOINT {savepoint}")
        try:
            yield
            if propria:
                self.conexao.commit()
            else:
                self.conexao.execute(f"RELEASE SAVEPOINT {savepoint}")
        except Exception:
            if propria:
                self.conexao.rollback()
            else:
                self.conexao.execute(f"ROLLBACK TO SAVEPOINT {savepoint}")
                self.conexao.execute(f"RELEASE SAVEPOINT {savepoint}")
            raise

    @contextmanager
    def _contexto_auditoria(self):
        anterior = self._auditoria_ativa
        self._auditoria_ativa = True
        try:
            yield
        finally:
            self._auditoria_ativa = anterior

    def _executar(self, sql, parametros=()):
        cursor = self.conexao.execute(sql, parametros)
        if cursor.rowcount > 0 and self.sync_tracker is not None:
            self.sync_tracker.record_sql(sql, parametros, cursor.lastrowid)
        return cursor

    def _usuario_autorizado(self, permissao):
        usuario = self.sessao
        if not usuario or not usuario.esta_logado():
            raise ValueError("Entre novamente no sistema para realizar esta alteração.")
        if not usuario.tem_permissao(permissao):
            raise ValueError("Seu usuário não tem permissão para realizar esta alteração.")
        return usuario

    @staticmethod
    def _validar_destinacao_preco(destinacao, preco_venda):
        if destinacao not in {"Revenda", "Uso e Consumo"}:
            raise ValueError("Selecione uma destinação válida para o produto.")
        if destinacao == "Uso e Consumo":
            if preco_venda is not None:
                raise ValueError("Produtos de Uso e Consumo não podem ter preço de venda.")
            return
        try:
            preco = float(preco_venda)
        except (TypeError, ValueError):
            raise ValueError("Informe um preço de venda válido para produtos de Revenda.")
        if not math.isfinite(preco) or preco <= 0:
            raise ValueError("O preço de venda deve ser maior que zero.")

    @staticmethod
    def _normalizar_preco(valor):
        return None if valor is None else float(valor)

    @staticmethod
    def _mudou_preco(anterior, novo):
        if anterior is None or novo is None:
            return anterior is not novo
        return float(anterior) != float(novo)

    def criar_produto(
        self, *, codigo, nome, unidade, minimo, destinacao, finalidade,
        preco_venda, ativo, justificativa_inicial="Preço inicial do produto"
    ):
        self._validar_destinacao_preco(destinacao, preco_venda)
        usuario = self.sessao
        if not usuario or not usuario.esta_logado():
            raise ValueError("Entre novamente no sistema para registrar o responsável pelo produto.")
        with self.transacao(), self._contexto_auditoria():
            cursor = self._executar(
                """INSERT INTO produtos
                   (codigo,nome,unidade,minimo,destinacao,finalidade,preco_venda,ativo)
                   VALUES (?,?,?,?,?,?,?,?)""",
                (codigo, nome, unidade, minimo, destinacao, finalidade,
                 preco_venda, ativo),
            )
            produto_id = cursor.lastrowid
            if preco_venda is not None:
                self._inserir_historico_preco(
                    produto_id, None, preco_venda, destinacao,
                    justificativa_inicial, usuario,
                )
            return produto_id

    def atualizar_produto(
        self, produto_id, *, codigo, nome, unidade, minimo, destinacao,
        preco_venda, ativo, justificativa=None
    ):
        self._validar_destinacao_preco(destinacao, preco_venda)
        with self.transacao():
            atual = self.conexao.execute(
                "SELECT destinacao, preco_venda FROM produtos WHERE id=?",
                (produto_id,),
            ).fetchone()
            if atual is None:
                raise ValueError("O produto não foi encontrado.")
            destinacao_anterior = atual["destinacao"]
            preco_anterior = atual["preco_venda"]
            mudou_destinacao = normalizar_destinacao(destinacao_anterior) != destinacao
            mudou_preco = self._mudou_preco(preco_anterior, preco_venda)
            usuario_destino = None
            usuario_preco = None
            if mudou_destinacao:
                usuario_destino = self._usuario_autorizado(
                    "produtos.alterar_destinacao"
                )
            if mudou_preco:
                usuario_preco = self._usuario_autorizado(
                    "produtos.alterar_preco_venda"
                )
            if mudou_destinacao or mudou_preco:
                motivo = (justificativa or "").strip()
                if not motivo:
                    raise ValueError("Informe uma justificativa para a alteração.")
            else:
                motivo = None

            with self._contexto_auditoria():
                if mudou_destinacao:
                    self._inserir_historico_destinacao(
                        produto_id, destinacao_anterior, destinacao,
                        motivo, usuario_destino,
                    )
                if mudou_preco:
                    self._inserir_historico_preco(
                        produto_id, preco_anterior, preco_venda, destinacao,
                        motivo, usuario_preco,
                    )
                self._executar(
                    """UPDATE produtos
                       SET codigo=?, nome=?, unidade=?, minimo=?, destinacao=?,
                           preco_venda=?, ativo=? WHERE id=?""",
                    (codigo, nome, unidade, minimo, destinacao,
                     preco_venda, ativo, produto_id),
                )

    def _inserir_historico_destinacao(
        self, produto_id, anterior, nova, justificativa, usuario
    ):
        self._executar(
            """INSERT INTO historico_destinacao
               (produto_id, estabelecimento, destinacao_anterior, destinacao_nova,
                justificativa, usuario_id, usuario, responsavel, data_hora)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            (produto_id, self.estabelecimento, anterior, nova, justificativa,
             usuario.usuario_id, usuario.usuario, usuario.nome or usuario.usuario,
             datetime.now().astimezone().isoformat(timespec="seconds")),
        )

    def _inserir_historico_preco(
        self, produto_id, anterior, novo, destinacao, justificativa, usuario
    ):
        self._executar(
            """INSERT INTO historico_precos_venda
               (produto_id, estabelecimento, destinacao, preco_anterior, preco_novo,
                justificativa, usuario_id, usuario, responsavel, data_hora)
               VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (produto_id, self.estabelecimento, destinacao, anterior, novo,
             justificativa, usuario.usuario_id, usuario.usuario,
             usuario.nome or usuario.usuario,
             datetime.now().astimezone().isoformat(timespec="seconds")),
        )
