"""Regressão da infraestrutura no processo isolado de testes."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import importlib
import os
from pathlib import Path
import sqlite3
import tempfile
from PySide6.QtWidgets import QApplication
import unittest
from unittest.mock import patch



class Lifecycle(unittest.TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.root = self.base / "dados"
        self.enterContext(patch.dict(os.environ, PROJ_ESTOQUE_DATA_DIR=str(self.root)))

    def open(self):
        from dados.recursos import bancos_aplicacao
        return self.enterContext(bancos_aplicacao())

    def test_00_imports(self):
        with patch.object(sqlite3, "connect", side_effect=AssertionError("Abertura implícita")):
            for name in ("main", "apresentacao.acesso", "apresentacao.janela", "dados.recursos"):
                importlib.import_module(name)
        self.assertIsNone(QApplication.instance())
        self.assertFalse(self.root.exists())
        from dados.recursos import hotel, restaurante, usuarios
        for banco in (hotel, restaurante, usuarios):
            with self.assertRaises(RuntimeError):
                banco.q("SELECT 1")

    def test_reopen_and_close(self):
        from dados.recursos import bancos_aplicacao, usuarios
        with bancos_aplicacao() as banks:
            handles = [b.con for b in banks]
            with self.assertRaises(RuntimeError), bancos_aplicacao():
                self.fail("inicialização dupla")
            for db in banks:
                self.assertEqual(db.DB, self.root / db.chave / "estoque.db")
                self.assertEqual(db.q("PRAGMA foreign_keys")[0][0], 1)
                db.run("INSERT INTO notas(numero) VALUES(?)", (db.chave,))
                db.execute("INSERT INTO notas(numero) VALUES('pendente')")
            with closing(usuarios.conectar()) as c:
                self.assertEqual(c.execute("PRAGMA foreign_keys").fetchone()[0], 1)
        self.assertIsNone(usuarios.DB)
        for c in handles:
            with self.assertRaises(sqlite3.ProgrammingError):
                c.execute("SELECT 1")
        with bancos_aplicacao() as banks:
            for db in banks:
                self.assertEqual([r[0] for r in db.q("SELECT numero FROM notas")], [db.chave])
                self.assertEqual(db.sync_tracker.status().pending_count, 1)

    def test_partial_startup(self):
        from dados.recursos import bancos_aplicacao, hotel, restaurante, usuarios
        with patch.object(restaurante, "abrir", side_effect=OSError("simulação")):
            with self.assertRaises(OSError), bancos_aplicacao():
                self.fail("falha de abertura ignorada")
        self.assertIsNone(usuarios.DB)
        with self.assertRaises(RuntimeError):
            hotel.q("SELECT 1")
        self.open()

    def test_queue_failure(self):
        for db in self.open():
            with self.subTest(db=db.chave):
                record = db.sync_tracker.record_sql
                def fail(*args):
                    record(*args)
                    raise sqlite3.IntegrityError("falha após registrar")
                with patch.object(db.sync_tracker, "record_sql", side_effect=fail):
                    with self.assertRaises(sqlite3.IntegrityError):
                        db.run("INSERT INTO notas(numero) VALUES('a')")
                self.assertFalse(db.con.in_transaction)
                self.assertFalse(db.q("SELECT * FROM notas"))
                self.assertEqual(db.sync_tracker.pending_operations(), [])

    def test_nested_transactions(self):
        for db in self.open():
            with self.subTest(db=db.chave):
                with db.transacao():
                    db.run("INSERT INTO notas(numero) VALUES('a')")
                    with self.assertRaises(ValueError), db.transacao():
                        db.execute("INSERT INTO notas(numero) VALUES('b')")
                        raise ValueError("voltar ao savepoint")
                    with self.assertRaises(RuntimeError):
                        db.sync_tracker.start_sync()
                    with self.assertRaises(RuntimeError):
                        db.commit()
                    with closing(sqlite3.connect(db.DB)) as reader:
                        for table in ("notas", "sync_operations"):
                            self.assertEqual(reader.execute(f"SELECT count(*) FROM {table}").fetchone()[0], 0)
                self.assertEqual([r[0] for r in db.q("SELECT numero FROM notas")], ["a"])
                self.assertEqual(db.sync_tracker.status().pending_count, 1)
                with self.assertRaises(ValueError), db.transacao():
                    db.run("INSERT INTO notas(numero) VALUES('c')")
                    raise ValueError("desfazer lote")
                self.assertEqual(db.sync_tracker.status().pending_count, 1)
                self.assertEqual(len(db.q("SELECT * FROM notas")), 1)

    def test_busy_and_recovery(self):
        from sessao import Sessao
        for db in self.open():
            def write():
                with self.assertRaises(sqlite3.ProgrammingError):
                    db.q("SELECT 1")
                with db.conexao_independente(Sessao(), timeout=.05) as local:
                    self.assertEqual(local.q("PRAGMA busy_timeout")[0][0], 50)
                    local.run("INSERT INTO notas(numero) VALUES('worker')")
            with self.subTest(db=db.chave), ThreadPoolExecutor(max_workers=1) as pool:
                with db.transacao():
                    with self.assertRaises(sqlite3.OperationalError) as failure:
                        pool.submit(write).result(timeout=3)
                    self.assertEqual(failure.exception.sqlite_errorcode, sqlite3.SQLITE_BUSY)
                self.assertFalse(db.q("SELECT * FROM notas"))
                self.assertEqual(db.sync_tracker.status().pending_count, 0)
                pool.submit(write).result(timeout=3)
                self.assertEqual(len(db.q("SELECT * FROM notas")), 1)
                self.assertEqual(db.sync_tracker.status().pending_count, 1)

    def test_commit_busy_rolls_back_data_and_queue(self):
        from sessao import Sessao
        for db in self.open():
            with self.subTest(db=db.chave), db.conexao_independente(Sessao(), timeout=.05) as writer:
                db.con.execute("BEGIN")
                try:
                    db.q("SELECT count(*) FROM notas")
                    with self.assertRaises(sqlite3.OperationalError) as failure:
                        with writer.transacao():
                            writer.run("INSERT INTO notas(numero) VALUES('bloqueio')")
                            self.assertEqual(writer.sync_tracker.status().pending_count, 1)
                    self.assertEqual(failure.exception.sqlite_errorcode, sqlite3.SQLITE_BUSY)
                    self.assertFalse(writer.con.in_transaction)
                finally:
                    db.con.rollback()
                self.assertFalse(db.q("SELECT * FROM notas"))
                self.assertEqual(db.sync_tracker.status().pending_count, 0)

    def test_users_connections_close(self):
        from dados.usuarios import database as users
        self.open()
        captured = []
        connect = users.conectar
        def observe():
            con = connect()
            captured.append(con)
            return con
        with patch.object(users, "conectar", side_effect=observe):
            users.q("SELECT * FROM usuarios")
            users.run("UPDATE usuarios SET ativo=1")
            with self.assertRaises(sqlite3.IntegrityError):
                users.run("INSERT INTO usuarios(usuario) VALUES('incompleto')")
        self.assertEqual(len(captured), 3)
        for con in captured:
            with self.assertRaises(sqlite3.ProgrammingError):
                con.execute("SELECT 1")

    def test_worker_audit_and_sync(self):
        from sessao import Sessao
        for db in self.open():
            user = Sessao()
            user.iniciar(dict(id=1, usuario="lab", nome="Lab", perfil="admin", estabelecimento="geral"))
            db.run("INSERT INTO notas(numero) VALUES('em envio')")
            db.sync_tracker.start_sync()
            schema = [tuple(row) for row in db.q("SELECT type,name,sql FROM sqlite_master ORDER BY name")]
            with self.subTest(db=db.chave), db.conexao_independente(user) as local:
                handle = local.con
                self.assertEqual(local.sync_tracker.status().state, "syncing")
                self.assertEqual(local.q("PRAGMA foreign_keys")[0][0], 1)
                with self.assertRaises(sqlite3.IntegrityError):
                    local.run("INSERT INTO produtos(codigo,nome,destinacao) VALUES('1','Lab','Uso e Consumo')")
                local.servico_produtos.criar_produto(codigo="1", nome="Lab", unidade="UN",
                    minimo=1, destinacao="Revenda", finalidade="venda", preco_venda=9, ativo=1)
                with self.assertRaises(sqlite3.IntegrityError):
                    local.run("DELETE FROM historico_precos_venda")
            with self.assertRaises(sqlite3.ProgrammingError):
                handle.execute("SELECT 1")
            self.assertEqual(db.q("SELECT estabelecimento FROM historico_precos_venda")[0][0], db.nome)
            self.assertEqual(schema, [tuple(row) for row in db.q("SELECT type,name,sql FROM sqlite_master ORDER BY name")])
            self.assertEqual(db.sync_tracker.status().pending_count, 3)

    def test_login_and_exit(self):
        from apresentacao.__main__ import local
        from apresentacao.acesso import Acesso
        from dados.sync import _COORDINATORS
        from dados.recursos import hotel, restaurante, usuarios
        from dados.usuarios import servico
        from teste_qt import app, esperar
        with local() as bases:
            self.assertFalse(servico.existem_usuarios())
            w = Acesso(*bases, primeiro=True)
            try:
                w.show()
                w.nome.setText("Teste")
                w.usuario.setText("admin")
                w.senha.setText("apenas-laboratorio")
                w.confirmar.setText("apenas-laboratorio")
                w.enviar.click()
                esperar(lambda: w.tarefa is None)
                self.assertFalse(w.primeiro, w.erro.text())
                self.assertTrue(servico.existem_usuarios())
                w.usuario.setText("admin")
                w.senha.setText("apenas-laboratorio")
                w.enviar.click()
                esperar(lambda: w.tarefa is None)
                w.opcoes["hotel"].click()
                self.assertEqual(len(_COORDINATORS), 2)
                for k in ("restaurante", "hotel"):
                    w.janela.troca.click()
                    self.assertEqual(w.sessao.estabelecimento_atual, k)
                    self.assertTrue(w.janela.escrita)
            finally:
                w.close()
        self.assertFalse(w.sessao.esta_logado())
        self.assertFalse(_COORDINATORS)
        for db in (hotel, restaurante, usuarios):
            self.assertIsNone(db.DB)
        with local():
            self.assertTrue(servico.autenticar("admin", "apenas-laboratorio"))
