"""Prova de uso independente, em processo sem módulos gráficos carregados."""
import sqlite3
import sys
import unittest
from unittest.mock import patch


class SemTk(unittest.TestCase):
    def test_consulta_e_html_sem_interface(self):
        self.assertNotIn("tkinter", sys.modules)
        with patch.dict(sys.modules, dict.fromkeys(("tkinter", "ui", "PySide6", "webbrowser"))):
            from dados.esquema_estoque import preparar_esquema
            from relatorios.gerencial import obter_dados_relatorio, resumir_dados
            from relatorios.impressao import gerar_html_relatorio_gerencial
            con = sqlite3.connect(":memory:")
            self.addCleanup(con.close)
            con.row_factory = sqlite3.Row
            preparar_esquema(con)
            con.execute("PRAGMA query_only=ON")
            linhas = obter_dados_relatorio(con)
            self.assertEqual(resumir_dados(linhas)["quantidade_produtos"], 0)
            self.assertIn("Loja isolada", gerar_html_relatorio_gerencial(linhas, "Loja isolada"))

    def test_cadastro_ajuste_e_rollback(self):
        from dados.servicos_produtos import estoque_inicial, SaldoAlterado
        from dados.banco_estoque import BancoEstoque
        from __main__ import lab
        from unittest.mock import Mock
        self.assertNotIn("tkinter", sys.modules)
        for chave in ("hotel", "restaurante"):
            db = BancoEstoque(chave, chave)
            db.abrir(lab / "produtos", Mock(usuario_id=1, nome="Lab", usuario="lab"))
            self.addCleanup(db.fechar)
            svc = db.servico_produtos
            dados = dict(codigo="A", nome="A", unidade="UN", minimo=0, ativo=1,
                         destinacao="Revenda", preco_venda=12, finalidade="venda")
            inicial = estoque_inicial("2", "6", "15,00")
            self.assertEqual(inicial, (2, 6, 12, 2.5, 15))
            for fator in ("0", "-1", "inf"):
                with self.assertRaises(ValueError):
                    estoque_inicial("1", fator, "10")
            with db.transacao():
                with self.assertRaises(RuntimeError):
                    with db.transacao():
                        svc.cadastrar(dados, inicial)
                        raise RuntimeError("cancelar")
                for tabela in ("produtos", "ajustes_estoque", "historico_precos_venda"):
                    self.assertFalse(db.q("SELECT * FROM " + tabela))
                self.assertFalse(db.sync_tracker.pending_operations())
            pid = svc.cadastrar(dados, inicial)
            svc.ajustar(pid, 12, 8, "Inventário", "", "")
            with self.assertRaises(SaldoAlterado):
                svc.ajustar(pid, 12, 3, "Inventário", "", "")
            self.assertEqual(svc.posicao(pid)["estoque"], 8)
            self.assertTrue(svc.movimentado(pid))
            self.assertTrue(any(svc.referencias(pid)))
            self.assertEqual(svc.posicao(pid)["valor_unitario"], 2.5)

    def bancos(self, grupo):
        from __main__ import lab
        from dados.banco_estoque import BancoEstoque
        from unittest.mock import Mock
        for chave in ("hotel", "restaurante"):
            db = BancoEstoque(chave, chave)
            db.abrir(lab / grupo, Mock(usuario_id=1, nome="Lab", usuario="lab"))
            self.addCleanup(db.fechar)
            yield db

    def test_entradas(self):
        from dados import entradas as e
        self.assertNotIn("tkinter", sys.modules)
        for db in self.bancos("entradas"):
            dados = dict(codigo="A", nome="A", unidade="UN", minimo=0, ativo=1,
                         destinacao="Uso e Consumo", preco_venda=None, finalidade="uso e consumo")
            pid = db.servico_produtos.criar_produto(**dados)
            nid = e.salvar_nota(db, dict(numero="1", fornecedor="F", data="2026-01-01", faturada=False))
            r = dict(cod_forn="C", descricao="X", qtd="2", unidade="CX", fator="5",
                     qtd_estoque="", valor_total="20")
            iid = e.salvar_item(db, nid, None, r, pid)
            antes = db.sync_tracker.pending_operations()
            with patch.object(e, "vincular", side_effect=RuntimeError("falha")):
                with self.assertRaisesRegex(RuntimeError, "falha"):
                    e.salvar_item(db, nid, iid, dict(r, valor_total="50"), pid)
            self.assertEqual(db.sync_tracker.pending_operations(), antes)
            self.assertEqual(e.item(db, nid, iid)["valor_total"], 20)
            e.salvar_item(db, nid, iid, dict(r, valor_total="50"), pid)
            self.assertEqual(e.item(db, nid, iid)["valor_unit"], 5)
            sid = db.run("INSERT INTO saidas(data_hora) VALUES('2026-02-01')").lastrowid
            db.run("INSERT INTO itens_saida(saida_id,produto_id,qtd,valor_unit,subtotal) VALUES(?,?,7,5,35)", (sid,pid))
            antes = db.sync_tracker.pending_operations()
            for fn, args in [(e.excluir_item, (nid, iid)), (e.excluir_nota, (nid,)),
                             (e.salvar_item, (nid, iid, dict(r, qtd="1"), pid)),
                             (e.criar_produto, (nid, iid, dict(dados, codigo="B")))]:
                with self.assertRaisesRegex(ValueError, "negativo"):
                    fn(db, *args)
                self.assertEqual(db.sync_tracker.pending_operations(), antes)
                self.assertEqual(db.servico_produtos.posicao(pid)["estoque"], 3)
            e.salvar_item(db, nid, iid, dict(r, valor_total="60"), pid)
            self.assertEqual(e.item(db, nid, iid)["valor_unit"], 5)
            self.assertEqual(tuple(db.q("SELECT valor_unit,subtotal FROM itens_saida")[0]), (5,35))

    def test_consulta_simulada(self):
        from dados.entradas import consultar
        chave = "1" * 44
        xml = f'<NFe><infNFe Id="NFe{chave}"/></NFe>'.encode()
        self.assertEqual(consultar(chave, lambda _: xml)[0]["chave"], chave)
        for resposta in (b"", b"nao xml", xml.replace(b"1", b"2")):
            with self.assertRaises(RuntimeError):
                consultar(chave, lambda _: resposta)

    def test_saidas_concorrentes(self):
        import sqlite3
        from dados import saidas as s
        from unittest.mock import Mock
        self.assertNotIn("tkinter", sys.modules)
        for db in self.bancos("saidas"):
            svc = db.servico_produtos
            pid = svc.criar_produto(codigo="A", nome="A", unidade="UN", minimo=0, ativo=1,
                                    destinacao="Uso e Consumo", preco_venda=None, finalidade="uso")
            svc.ajustar(pid, 0, 10, "Inventário", "2", "")
            sid = s.salvar(db, "Lab", "venda")
            with db.conexao_independente(Mock(), timeout=.02) as outro:
                original = db.execute

                def concorrer(sql, args):
                    self.assertTrue(db.con.in_transaction)
                    with self.assertRaises(sqlite3.OperationalError) as ocupado:
                        s.adicionar(outro, sid, pid, 7, 2)
                    self.assertEqual(ocupado.exception.sqlite_errorcode, sqlite3.SQLITE_BUSY)
                    return original(sql, args)

                with patch.object(db, "execute", side_effect=concorrer) as escrita:
                    iid = s.adicionar(db, sid, pid, "6", 2)
                    escrita.assert_called_once()
                with self.assertRaises(s.SaldoInsuficiente):
                    s.adicionar(outro, sid, pid, 7, 2)
                self.assertEqual(s.custo_saldo(db, pid), (2, 4))
                self.assertEqual(s.detalhes(db, sid)[1], 12)
                with self.assertRaises(ValueError):
                    s.excluir(db, sid, apenas_vazia=True)
                s.excluir_item(db, sid, iid)
                self.assertEqual(s.custo_saldo(db, pid), (2, 10))
                outro.run("INSERT INTO notas(numero) VALUES('1')")
                outro.run("""INSERT INTO itens(nota_id,produto_id,qtd_estoque,valor_unit,valor_total)
                             VALUES(1,?,10,4,40)""", (pid,))
                antes = db.sync_tracker.pending_operations()
                with self.assertRaises(s.CustoAlterado) as erro:
                    s.adicionar(db, sid, pid, 2, 2)
                self.assertEqual(erro.exception.args, (3,))
                self.assertFalse(db.con.in_transaction)
                self.assertEqual(db.sync_tracker.pending_operations(), antes)
                with patch.object(db.sync_tracker, "record_sql", side_effect=RuntimeError("fila")):
                    with self.assertRaisesRegex(RuntimeError, "fila"):
                        s.adicionar(db, sid, pid, 2, 3)
                self.assertTrue(s.vazia(db, sid))
                s.adicionar(db, sid, pid, 2, 3)
                self.assertEqual(s.listar(db)[0]["total"], 6)
                s.excluir(db, sid)
                self.assertEqual(s.custo_saldo(db, pid), (3, 20))
                for invalida in ("0", "-1", "NaN", "inf"):
                    with self.assertRaises(ValueError):
                        s.quantidade_base(invalida)

    def test_contas_e_escopo(self):
        from dados.usuarios import database, servico as u
        from sessao import Sessao
        from __main__ import lab
        database.inicializar(lab / "contas")
        self.addCleanup(database.fechar)
        self.assertFalse(u.existem_usuarios())
        u.criar_usuario_admin(" Geral ", "Lab", "teste-lab")
        with self.assertRaises(ValueError):
            u.criar_usuario_admin("segundo", "Lab", "teste-lab")
        self.assertIsNone(u.autenticar("geral", "errada"))
        geral = Sessao()
        geral.iniciar(u.autenticar("GERAL", "teste-lab"))
        with self.assertRaises(ValueError):
            u.definir_ativo(geral, None, geral.usuario_id, False)
        adm = u.criar(geral, None, "adm", "A", "teste-lab", "admin", "hotel")
        uid = u.criar(geral, None, "oper", "B", "teste-lab", "operador", "restaurante")
        with self.assertRaises(ValueError):
            u.definir_ativo(geral, None, adm, False)
        local = Sessao()
        local.iniciar(u.autenticar("adm", "teste-lab"))
        self.assertEqual([x["id"] for x in u.listar(local, "hotel")], [adm])
        with self.assertRaises(ValueError):
            u.definir_ativo(local, "hotel", uid, False)
        with self.assertRaises(ValueError):
            u.criar(local, "hotel", "outra", "A", "teste-lab", "admin", "geral")
        u.definir_ativo(geral, None, uid, False)
        self.assertIsNone(u.autenticar("oper", "teste-lab"))
        u.definir_ativo(geral, None, uid, True)
        u.redefinir_senha(geral, None, uid, "outra-senha")
        self.assertIsNone(u.autenticar("oper", "teste-lab"))
        local.iniciar(u.autenticar("oper", "outra-senha"))
        with self.assertRaises(ValueError):
            u.listar(local, "restaurante")
        geral.encerrar()
        with self.assertRaises(ValueError):
            u.listar(geral, None)
        self.assertNotIn("tkinter", sys.modules)

    def test_coordenadores_offline(self):
        from dados.sync import get_sync_coordinator, shutdown_coordinators
        from unittest.mock import Mock
        for db in self.bancos("coordenadores"):
            agenda = Mock(spec=["call_later_ms", "cancel"])
            args = (db.sync_tracker, db.DB, db.chave)
            a = get_sync_coordinator(agenda, *args)
            self.addCleanup(shutdown_coordinators)
            self.assertIs(a, get_sync_coordinator(Mock(), *args))
            db.run("INSERT INTO notas(numero) VALUES('offline')")
            self.assertEqual(len(db.sync_tracker.pending_operations()), 1)
            agenda.call_later_ms.assert_not_called()
            shutdown_coordinators()
            self.assertEqual(len(db.sync_tracker.pending_operations()), 1)
