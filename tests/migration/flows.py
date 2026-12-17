"""Cenários exercitados exclusivamente pelo executor de migração."""
import importlib
from contextlib import closing
from pathlib import Path
import socket
import sqlite3
from dados import entradas, saidas, xml_import
import unittest
from unittest.mock import patch

from __main__ import lab, base, guard
from dados.estoque import ESTOQUE_SQL
from dados.supabase.arquivos import criar_backup_estoque
from sessao import sessao


class Fixture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from dados.recursos import bancos_aplicacao
        bancos = cls.enterClassContext(bancos_aplicacao())
        cls.dbs = {db.chave: db for db in bancos}
        for name, db in cls.dbs.items():
            assert db.DB.resolve() == lab / name / "estoque.db"

    def setUp(self):
        sessao.iniciar(dict(id=1, nome="Lab", usuario="lab", perfil="admin", estabelecimento="geral"))
        self.db = self.dbs["hotel"]
        self.code = self._testMethodName
        self.pid = self.create(self.db)

    def tearDown(self):
        sessao.encerrar()


    def create(self, db):
        return db.servico_produtos.criar_produto(
            codigo=self.code, nome="Item", unidade="UN", minimo=0,
            destinacao="Uso e Consumo", finalidade="uso e consumo", preco_venda=None, ativo=1)

    def stock(self):
        return self.db.q(ESTOQUE_SQL + " WHERE p.id=?", (self.pid,))[0]

    def purchase(self):
        self.nid = self.db.run("INSERT INTO notas(numero,fornecedor) VALUES('10','Lab')").lastrowid
        self.iid = self.db.run("""INSERT INTO itens(nota_id,produto_id,cod_forn,descricao,
            qtd,unidade,fator,qtd_estoque,valor_total,valor_unit) VALUES(?,?,'A','Item',10,'UN',1,10,20,2)""",
            (self.nid, self.pid)).lastrowid
        self.sid = self.db.run("""INSERT INTO saidas(responsavel,tipo,data_hora)
            VALUES('Lab','venda','2026-01-01')""").lastrowid

    def exit_item(self, quantity, interleave=None):
        custo, _ = saidas.custo_saldo(self.db, self.pid)
        if interleave:
            interleave()
        try:
            saidas.adicionar(self.db, self.sid, self.pid, quantity, custo)
        except saidas.CustoAlterado as erro:
            if self.confirmar():
                saidas.adicionar(self.db, self.sid, self.pid, quantity, erro.args[0])

    def confirmar(self):
        raise AssertionError("Mudança inesperada de custo")


class Flows(Fixture):
    def test_edit_scope_and_rollback(self):
        service = self.db.servico_produtos
        values = dict(codigo=self.code, nome="Atualizado", unidade="UN", minimo=2,
                      destinacao="Revenda", preco_venda=12, ativo=1, justificativa="Teste")
        before = self.db.sync_tracker.pending_operations()
        with self.assertRaisesRegex(RuntimeError, "interrupção"):
            with service.transacao():
                service.atualizar_produto(self.pid, **values)
                self.assertEqual(self.stock()["nome"], "Atualizado")
                raise RuntimeError("interrupção")
        self.assertEqual(self.stock()["nome"], "Item")
        self.assertEqual(self.db.sync_tracker.pending_operations(), before)
        service.atualizar_produto(self.pid, **values)
        self.assertEqual(self.stock()["preco_venda"], 12)
        for table in ("historico_destinacao", "historico_precos_venda"):
            self.assertEqual(len(self.db.q(f"SELECT id FROM {table} WHERE produto_id=?", (self.pid,))), 1)

    def test_remove_unused_entry(self):
        self.purchase()
        entradas.excluir_item(self.db, self.nid, self.iid)
        self.assertEqual(self.stock()["estoque"], 0)
        self.assertFalse(self.db.q("SELECT id FROM itens WHERE id=?", (self.iid,)))
        self.assertEqual(self.db.sync_tracker.pending_operations()[-1].action, "DELETE")

    def test_isolation(self):
        self.create(self.dbs["restaurante"])
        self.purchase()
        self.assertEqual(self.stock()["estoque"], 10)
        other = self.dbs["restaurante"].q(ESTOQUE_SQL + " WHERE p.codigo=?", (self.code,))
        self.assertEqual(other[0]["estoque"], 0)
        with self.assertRaises(PermissionError):
            sqlite3.connect(base.parent / "proibido.db")
        with self.assertRaises(PermissionError):
            socket.getaddrinfo("offline.invalid", 443)

    def test_adjustment(self):
        from dados.servicos_produtos import estoque_inicial
        self.assertEqual(estoque_inicial("2", "6", "15,00"), (2, 6, 12, 2.5, 15))
        for target in (12, 7):
            self.db.servico_produtos.ajustar(self.pid, self.stock()["estoque"], target,
                                             "Inventário", "2,50", "")
            self.assertEqual(self.stock()["estoque"], target)
            self.assertEqual(self.stock()["valor_unitario"], 2.5)


    def test_reconfirmar_custo(self):
        self.purchase()

        def alterar():
            self.db.run("UPDATE itens SET valor_unit=3, valor_total=30 WHERE id=?", (self.iid,))

        def confirmar(*args, **kwargs):
            self.assertFalse(self.db.con.in_transaction)
            return True

        with patch.object(self, "confirmar", side_effect=confirmar) as pergunta:
            self.exit_item(2, alterar)
            pergunta.assert_called_once()
        row = self.db.q("SELECT valor_unit, subtotal FROM itens_saida WHERE saida_id=?", (self.sid,))[0]
        self.assertEqual(tuple(row), (3, 6))

    def test_recusar_custo(self):
        self.purchase()

        def alterar():
            self.db.run("UPDATE itens SET valor_unit=3, valor_total=30 WHERE id=?", (self.iid,))

        with patch.object(self, "confirmar", return_value=False) as pergunta:
            self.exit_item(2, alterar)
            pergunta.assert_called_once()
        self.assertEqual(self.stock()["estoque"], 10)
        self.assertFalse(self.db.con.in_transaction)
        self.assertFalse(self.db.q("SELECT id FROM itens_saida WHERE saida_id=?", (self.sid,)))

    def test_atalhos_saidas(self):
        for nome, db in self.dbs.items():
            from teste_qt import app, esperar
            from apresentacao.saidas import Controle
            from apresentacao.operacoes import BasesLocais
            bases = BasesLocais((k, d.DB) for k, d in self.dbs.items())
            bases.raiz, bases.ativa = lab, True
            sessao.selecionar_estabelecimento(nome)
            chamadas = []
            with patch.object(Controle, "relatorio", lambda pagina: chamadas.append(pagina.contexto[2])):
                tela = Controle((bases, sessao, nome), lambda: None)
                esperar(lambda: tela.tarefa is None)
                self.assertEqual(tela.contexto[0][nome], db.DB)
                tela.barra.itemAt(4).widget().click()
                self.assertEqual(chamadas, [nome])
                tela.deleteLater()

    def test_exit(self):
        self.purchase()
        self.exit_item(3)
        self.assertEqual(self.stock()["estoque"], 7)
        self.assertEqual(self.db.q("SELECT subtotal FROM itens_saida WHERE saida_id=?", (self.sid,))[0][0], 6)

    def test_insufficient(self):
        self.purchase()
        with self.assertRaises(saidas.SaldoInsuficiente):
            self.exit_item(11)

        self.assertEqual(self.stock()["estoque"], 10)

    def test_nfe(self):
        for name, db in self.dbs.items():
            with self.subTest(tenant=name):
                pid = self.pid if name == "hotel" else self.create(db)
                data = f"""<NFe xmlns="urn:lab"><infNFe Id="NFe{'1'*44}">
                  <ide><nNF>11</nNF></ide><emit><xNome>Lab</xNome></emit>
                  <dest><CNPJ>00000000000000</CNPJ></dest>
                  <det><prod><cProd>B</cProd><qCom>2</qCom><vProd>30</vProd>
                  <uCom>CX</uCom></prod></det></infNFe></NFe>"""
                note, items = xml_import.ler_xml_nfe_bytes(data.encode())
                entradas.validar_destinatario(note, "00000000000000", name)
                with self.assertRaises(RuntimeError):
                    entradas.validar_destinatario(dict(note, destinatario_cnpj="11111111111111"), "00000000000000", name)
                db.run("INSERT INTO vinculos VALUES('Lab','B',?,6)", (pid,))
                before = db.sync_tracker.pending_operations()
                with self.assertRaises(KeyError):
                    entradas.importar(db, note, items + [{}], "00000000000000")
                self.assertEqual(db.sync_tracker.pending_operations(), before)
                self.assertFalse(db.q("SELECT id FROM notas WHERE chave=?", (note["chave"],)))
                self.assertEqual(entradas.importar(db, note, items, "00000000000000")[1:], (1, 1))
                with self.assertRaises(RuntimeError):
                    entradas.importar(db, note, items, "00000000000000")
                row = db.q(ESTOQUE_SQL + " WHERE p.id=?", (pid,))[0]
                self.assertEqual((row["estoque"], row["valor_unitario"]), (12, 2.5))
                self.assertEqual(len(db.sync_tracker.pending_operations()) - len(before), 2)

    def test_permissions(self):
        sessao.iniciar(dict(id=2, nome="Lab", usuario="op", perfil="operador", estabelecimento="hotel"))
        self.assertFalse(sessao.selecionar_estabelecimento("restaurante"))
        self.assertTrue(sessao.selecionar_estabelecimento("hotel"))
        self.assertFalse(sessao.tem_permissao("usuarios.criar"))
        self.assertFalse(sessao.tem_permissao("produtos.alterar_preco_venda"))
        sessao.encerrar()
        self.assertFalse(sessao.tem_acesso_estabelecimento("hotel"))

    def test_backup_restore(self):
        from dados.usuarios import database as users
        from dados.usuarios.servico import criar_usuario_admin
        criar_usuario_admin("teste", "Lab", "sintetico")
        self.create(self.dbs["restaurante"])
        self.purchase()
        for name, db in {**self.dbs, "usuarios": users}.items():
            with self.subTest(tenant=name):
                self.assertTrue(db.DB.resolve().is_relative_to(lab))
                backup = lab / f"{name}.sqlite"
                restored = lab / f"{name}-restaurado.sqlite"
                criar_backup_estoque(db.DB, backup)
                with self.assertRaises(FileExistsError):
                    criar_backup_estoque(db.DB, backup)
                with closing(sqlite3.connect(db.DB)) as original:
                    snapshot = list(original.iterdump())
                with closing(sqlite3.connect(backup)) as source, closing(sqlite3.connect(restored)) as dest:
                    source.backup(dest)
                for path in (backup, restored):
                    with closing(sqlite3.connect(path)) as con:
                        self.assertEqual(con.execute("PRAGMA integrity_check").fetchall(), [("ok",)])
                        self.assertEqual(con.execute("PRAGMA foreign_key_check").fetchall(), [])
                        self.assertTrue(snapshot == list(con.iterdump()), "Divergência na cópia")
                        if name == "usuarios":
                            self.assertEqual(con.execute("SELECT count(*) FROM usuarios").fetchone()[0], 1)
                        else:
                            self.assertGreater(con.execute(
                                "SELECT count(*) FROM sync_operations WHERE status='pending'").fetchone()[0], 0)
