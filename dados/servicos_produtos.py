"""Serviços compartilhados para alterações auditáveis de produtos."""

from contextlib import contextmanager
from datetime import datetime
import math
from dados.sqlite_local import transacao

from dados.estoque import (normalizar_destinacao, ESTOQUE_SQL, numero_brasileiro,
                           calcular_quantidade_estoque, calcular_valor_unitario_estoque)


def listar_produtos(consultar):
    return consultar(ESTOQUE_SQL + " ORDER BY p.nome")


def fatores(consultar):
    por_produto = {}
    for r in consultar("SELECT produto_id, fornecedor, cod_forn, fator FROM vinculos ORDER BY fornecedor, cod_forn"):
        por_produto.setdefault(r["produto_id"], []).append((r["fornecedor"], r["cod_forn"], r["fator"]))
    return por_produto


def estoque_inicial(quantidade, fator, valor):
    try:
        q = numero_brasileiro(quantidade, 0)
        f = numero_brasileiro(fator, 1)
        v = numero_brasileiro(valor, 0)
    except (TypeError, ValueError):
        raise ValueError("Confira a quantidade, o fator e o valor unitário informados.")
    if not all(map(math.isfinite, (q, f, v))) or q < 0 or f <= 0 or v < 0:
        raise ValueError("Informe quantidade e custo não negativos e fator positivo.")
    base = calcular_quantidade_estoque(q, f)
    if not math.isfinite(base) or not math.isfinite(q * v):
        raise ValueError("A quantidade convertida está fora do limite permitido.")
    custo = calcular_valor_unitario_estoque(q * v, base)
    if not math.isfinite(custo):
        raise ValueError("Custo fora do limite permitido.")
    return q, f, base, custo, v


def previa_ajuste(referencia, novo, motivo):
    try:
        novo = float(str(novo).strip().replace(",", "."))
    except ValueError:
        raise ValueError("Informe um novo estoque usando apenas números.")
    if not math.isfinite(novo) or novo < 0:
        raise ValueError("O estoque informado deve ser um número igual ou maior que zero.")
    if not motivo.strip():
        raise ValueError("Selecione o motivo do ajuste.")
    return novo, novo - referencia


class SaldoAlterado(ValueError):
    pass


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

    def transacao(self):
        return transacao(self.conexao)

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

    @classmethod
    def exige_justificativa(cls, atual, destino, preco):
        anterior = atual.get("preco_venda")
        return (normalizar_destinacao(atual.get("destinacao")) != destino
                or cls._mudou_preco(None if anterior == "" else anterior, preco))

    def criar_produto(
        self, *, codigo, nome, unidade, minimo, destinacao, finalidade,
        preco_venda, ativo, justificativa_inicial="Preço inicial do produto"
    ):
        if not codigo.strip() or not nome.strip():
            raise ValueError("Informe código e nome do produto.")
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
        if not codigo.strip() or not nome.strip():
            raise ValueError("Informe código e nome do produto.")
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

    def listar(self):
        return listar_produtos(lambda sql: self.conexao.execute(sql).fetchall())

    def obter(self, pid):
        return self.conexao.execute("SELECT * FROM produtos WHERE id=?", (pid,)).fetchone()

    def posicao(self, pid):
        row = self.conexao.execute(ESTOQUE_SQL + " WHERE p.id=?", (pid,)).fetchone()
        if row is None:
            raise ValueError("Este produto não está mais disponível.")
        return row

    def movimentado(self, pid):
        return self.conexao.execute("""SELECT EXISTS(SELECT 1 FROM itens WHERE produto_id=? AND COALESCE(qtd_estoque,0)<>0)
        OR EXISTS(SELECT 1 FROM itens_saida WHERE produto_id=? AND COALESCE(qtd,0)<>0)
        OR EXISTS(SELECT 1 FROM ajustes_estoque WHERE produto_id=?) AS existe""", (pid, pid, pid)).fetchone()["existe"]

    def referencias(self, pid):
        def q(sql, params):
            return self.conexao.execute(sql, params).fetchall()
        nota = q("""
            SELECT n.numero, n.fornecedor
            FROM itens i
            JOIN notas n ON n.id = i.nota_id
            WHERE i.produto_id = ?
            LIMIT 1
        """, (pid,))

        # Procura uma saída que utiliza este produto
        saida = q("""
            SELECT s.data_hora
            FROM itens_saida isd
            JOIN saidas s ON s.id = isd.saida_id
            WHERE isd.produto_id = ?
            LIMIT 1
        """, (pid,))

        ajuste = q(
            "SELECT data_hora, motivo FROM ajustes_estoque WHERE produto_id=? LIMIT 1",
            (pid,)
        )
        historico_destinacao = q("SELECT 1 FROM historico_destinacao WHERE produto_id=? LIMIT 1", (pid,))
        historico_preco = q("SELECT 1 FROM historico_precos_venda WHERE produto_id=? LIMIT 1", (pid,))
        return nota, saida, ajuste, historico_destinacao, historico_preco

    def remover(self, pid, *, inativar=False):
        with self.transacao():
            if inativar:
                self._executar("UPDATE produtos SET ativo = 0 WHERE id = ?", (pid,))
            elif any(self.referencias(pid)):
                raise ValueError("Produto com histórico. Atualize a lista.")
            else:
                self._executar("DELETE FROM produtos WHERE id = ?", (pid,))

    def cadastrar(self, dados, inicial):
        q, fator, quantidade, custo, valor = inicial
        if (not all(map(math.isfinite, inicial)) or min(q, valor) < 0 or fator <= 0
                or quantidade != calcular_quantidade_estoque(q, fator)
                or custo != calcular_valor_unitario_estoque(q * valor, quantidade)):
            raise ValueError("Estoque inicial inválido.")
        with self.transacao():
            pid = self.criar_produto(**dados)
            if quantidade:
                moeda = f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
                obs = ("Saldo informado manualmente durante o cadastro do produto. "
                       f"Quantidade informada: {q:g}; fator de conversão: {fator:g}; "
                       f"custo por unidade informada: R$ {moeda}.")
                self._ajuste(pid, 0, quantidade, custo, "Estoque inicial", obs)
            return pid

    def _ajuste(self, pid, saldo, novo, custo, motivo, obs):
        self._executar(
            """INSERT INTO ajustes_estoque
               (produto_id, estoque_anterior, estoque_novo, diferenca,
                valor_unit, data_hora, responsavel, motivo, observacao)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (pid, saldo, novo, novo - saldo, custo, datetime.now().strftime("%Y-%m-%d %H:%M"),
             self.sessao.nome or self.sessao.usuario or "Cadastro de produto", motivo, obs))

    def ajustar(self, pid, referencia, novo, motivo, custo, obs):
        if not self.sessao.esta_logado():
            raise ValueError("Entre novamente no sistema para registrar o responsável pelo ajuste.")
        novo, delta = previa_ajuste(referencia, novo, motivo)
        with self.transacao():
            atual = self.posicao(pid)
            saldo = float(atual["estoque"] or 0)
            if abs(saldo - referencia) >= 1e-7:
                raise SaldoAlterado(saldo)
            if abs(delta) < 1e-7:
                return
            if saldo > 0:
                custo = max(0.0, float(atual["valor_unitario"] or 0))
            else:
                try:
                    custo = float(str(custo).strip().replace(",", ".") or 0)
                except ValueError:
                    raise ValueError("Confira o valor unitário inicial informado.")
            if not math.isfinite(custo) or custo < 0:
                raise ValueError("O valor unitário deve ser um número igual ou maior que zero.")
            self._ajuste(pid, saldo, novo, custo, motivo.strip(), obs.strip() or None)
            return custo


def preco_formulario(destinacao, texto):
    if destinacao not in ("Revenda", "Uso e Consumo"):
        raise ValueError("Destinação obrigatória", "Selecione se o produto é para Revenda ou Uso e Consumo.")
    if destinacao == "Uso e Consumo":
        return None
    try:
        preco = numero_brasileiro(texto, None)
    except (TypeError, ValueError):
        preco = None
    if preco is None or not math.isfinite(preco) or preco <= 0:
        raise ValueError("Preço de venda inválido", "Informe um preço de venda maior que zero para produtos de Revenda.")
    return preco

def dados_produto(campos, preco):
    minimo = str(campos["minimo"]).strip().replace(",", ".")
    return dict(codigo=campos["codigo"].strip(), nome=campos["nome"].strip(),
                unidade=campos["unidade"].strip(), minimo=float(minimo or 0),
                destinacao=campos["destinacao"], preco_venda=preco, ativo=int(campos["ativo"]))


def finalidade(destinacao):
    return "venda" if destinacao == "Revenda" else "uso e consumo"
