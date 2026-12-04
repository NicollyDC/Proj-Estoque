import sqlite3
import tempfile
import unittest
from pathlib import Path

from dados.estoque import migrar_esquema_destinacao
from dados.servicos_produtos import ServicoProdutos
from dados.sync import SyncTracker
from sessao import Sessao


class ServicosProdutosTests(unittest.TestCase):
    def setUp(self):
        self.con = sqlite3.connect(":memory:")
        self.con.row_factory = sqlite3.Row
        self.con.execute("PRAGMA foreign_keys=ON")
        self.con.executescript("""
            CREATE TABLE produtos (
                id INTEGER PRIMARY KEY, codigo TEXT UNIQUE NOT NULL,
                nome TEXT NOT NULL, unidade TEXT, minimo REAL DEFAULT 0,
                finalidade TEXT, ativo INTEGER DEFAULT 1
            );
            CREATE TABLE itens (
                id INTEGER PRIMARY KEY, produto_id INTEGER REFERENCES produtos(id),
                qtd_estoque REAL, valor_total REAL, valor_unit REAL
            );
            INSERT INTO produtos(id,codigo,nome,unidade,minimo,finalidade,ativo)
            VALUES (1,'P1','Arroz','kg',1,'venda',1),
                   (2,'P2','Café','kg',1,'uso e consumo',1),
                   (3,'P3','Antigo','un',0,'uso e consumo',1);
        """)
        migrar_esquema_destinacao(self.con)
        self.tracker = SyncTracker(self.con)
        self.sessao = Sessao()
        self.sessao.iniciar({
            "id": 7, "usuario": "admin", "nome": "Administradora", "perfil": "admin"
        })
        self.servico = ServicoProdutos(
            self.con, self.tracker, "Hotel Lorde Camburi", self.sessao
        )
        self.servico.atualizar_produto(
            1, codigo="P1", nome="Arroz", unidade="kg", minimo=1,
            destinacao="Revenda", preco_venda=10.0, ativo=1,
            justificativa="Classificação inicial", 
        )
        self.servico.atualizar_produto(
            2, codigo="P2", nome="Café", unidade="kg", minimo=1,
            destinacao="Uso e Consumo", preco_venda=None, ativo=1,
            justificativa="Classificação inicial",
        )

    def tearDown(self):
        self.con.close()

    def _atualizar(self, product_id=1, *, destinacao="Uso e Consumo",
                   preco_venda=None, justificativa="Ajuste autorizado"):
        row = self.con.execute("SELECT * FROM produtos WHERE id=?", (product_id,)).fetchone()
        self.servico.atualizar_produto(
            product_id, codigo=row["codigo"], nome=row["nome"],
            unidade=row["unidade"], minimo=row["minimo"],
            destinacao=destinacao, preco_venda=preco_venda, ativo=row["ativo"],
            justificativa=justificativa,
        )

    def test_admin_changes_destination_with_audit(self):
        self._atualizar()
        row = self.con.execute(
            "SELECT * FROM historico_destinacao WHERE produto_id=1 ORDER BY id DESC LIMIT 1"
        ).fetchone()
        self.assertEqual(self.con.execute("SELECT destinacao FROM produtos WHERE id=1").fetchone()[0], "Uso e Consumo")
        self.assertEqual((row["destinacao_anterior"], row["destinacao_nova"]), ("Revenda", "Uso e Consumo"))
        self.assertEqual(row["estabelecimento"], "Hotel Lorde Camburi")
        self.assertEqual(row["usuario_id"], 7)
        self.assertTrue(row["data_hora"])

    def test_user_without_permission_cannot_change_destination(self):
        self.sessao.perfil = "operador"
        with self.assertRaises(ValueError):
            self._atualizar()
        self.assertEqual(self.con.execute("SELECT destinacao FROM produtos WHERE id=1").fetchone()[0], "Revenda")
        self.assertEqual(self.con.execute("SELECT count(*) FROM historico_destinacao WHERE produto_id=1").fetchone()[0], 1)

    def test_destination_change_requires_nonblank_justification(self):
        with self.assertRaisesRegex(ValueError, "justificativa"):
            self._atualizar(justificativa="  ")
        self.assertEqual(self.con.execute("SELECT destinacao FROM produtos WHERE id=1").fetchone()[0], "Revenda")

    def test_non_ui_service_path_is_the_authorized_mutation_path(self):
        self._atualizar()
        self.assertEqual(self.con.execute("SELECT count(*) FROM historico_destinacao WHERE produto_id=1").fetchone()[0], 2)

    def test_direct_destination_or_price_update_is_blocked_without_service_context(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.con.execute("UPDATE produtos SET destinacao='Uso e Consumo', preco_venda=NULL WHERE id=1")
        with self.assertRaises(sqlite3.IntegrityError):
            self.con.execute("UPDATE produtos SET preco_venda=15 WHERE id=1")
        with self.assertRaises(sqlite3.IntegrityError):
            self.con.execute("""INSERT INTO historico_destinacao
                (produto_id,estabelecimento,destinacao_anterior,destinacao_nova,
                 justificativa,usuario_id,usuario,responsavel,data_hora)
                VALUES (1,'Hotel Lorde Camburi','Revenda','Uso e Consumo','tentativa',7,'admin','Admin','agora')""")
        with self.assertRaises(sqlite3.IntegrityError):
            self.con.execute("""INSERT INTO historico_precos_venda
                (produto_id,estabelecimento,destinacao,preco_anterior,preco_novo,
                 justificativa,usuario_id,usuario,responsavel,data_hora)
                VALUES (1,'Hotel Lorde Camburi','Revenda',10,15,'tentativa',7,'admin','Admin','agora')""")

    def test_product_creation_uses_service_and_records_initial_sale_price(self):
        product_id = self.servico.criar_produto(
            codigo="P4", nome="Novo", unidade="un", minimo=0,
            destinacao="Revenda", finalidade="venda", preco_venda=6.25,
            ativo=1,
        )
        product = self.con.execute("SELECT destinacao,preco_venda FROM produtos WHERE id=?", (product_id,)).fetchone()
        history = self.con.execute("SELECT justificativa,usuario_id FROM historico_precos_venda WHERE produto_id=?", (product_id,)).fetchone()
        self.assertEqual(tuple(product), ("Revenda", 6.25))
        self.assertEqual((history["justificativa"], history["usuario_id"]), ("Preço inicial do produto", 7))

    def test_unauthenticated_session_cannot_change_product_classification(self):
        self.sessao.encerrar()
        with self.assertRaises(ValueError):
            self._atualizar()
        self.assertEqual(self.con.execute("SELECT destinacao FROM produtos WHERE id=1").fetchone()[0], "Revenda")

    def test_price_change_with_justification_records_audit(self):
        row = self.con.execute("SELECT * FROM produtos WHERE id=1").fetchone()
        self.servico.atualizar_produto(
            1, codigo=row["codigo"], nome=row["nome"], unidade=row["unidade"],
            minimo=row["minimo"], destinacao="Revenda", preco_venda=12.5,
            ativo=row["ativo"], justificativa="Revisão de preço de compra",
        )
        hist = self.con.execute("SELECT * FROM historico_precos_venda WHERE produto_id=1 ORDER BY id DESC LIMIT 1").fetchone()
        self.assertEqual((hist["preco_anterior"], hist["preco_novo"]), (10.0, 12.5))
        self.assertEqual(hist["justificativa"], "Revisão de preço de compra")

    def test_price_change_requires_justification(self):
        row = self.con.execute("SELECT * FROM produtos WHERE id=1").fetchone()
        with self.assertRaisesRegex(ValueError, "justificativa"):
            self.servico.atualizar_produto(
                1, codigo=row["codigo"], nome=row["nome"], unidade=row["unidade"],
                minimo=row["minimo"], destinacao="Revenda", preco_venda=12,
                ativo=row["ativo"], justificativa="",
            )
        self.assertEqual(self.con.execute("SELECT preco_venda FROM produtos WHERE id=1").fetchone()[0], 10.0)

    def test_price_change_requires_admin_permission(self):
        self.sessao.perfil = "operador"
        row = self.con.execute("SELECT * FROM produtos WHERE id=1").fetchone()
        with self.assertRaises(ValueError):
            self.servico.atualizar_produto(
                1, codigo=row["codigo"], nome=row["nome"], unidade=row["unidade"],
                minimo=row["minimo"], destinacao="Revenda", preco_venda=12,
                ativo=row["ativo"], justificativa="Alteração de preço",
            )
        self.assertEqual(self.con.execute("SELECT preco_venda FROM produtos WHERE id=1").fetchone()[0], 10.0)

    def test_invalid_resale_prices_are_rejected(self):
        row = self.con.execute("SELECT * FROM produtos WHERE id=1").fetchone()
        for bad_price in (0, -1, float("inf"), float("nan")):
            with self.subTest(price=bad_price), self.assertRaises(ValueError):
                self.servico.atualizar_produto(
                    1, codigo=row["codigo"], nome=row["nome"], unidade=row["unidade"],
                    minimo=row["minimo"], destinacao="Revenda", preco_venda=bad_price,
                    ativo=row["ativo"], justificativa="Preço revisado",
                )
        self.assertEqual(self.con.execute("SELECT preco_venda FROM produtos WHERE id=1").fetchone()[0], 10.0)

    def test_consumption_products_cannot_have_sale_price(self):
        with self.assertRaisesRegex(ValueError, "Uso e Consumo"):
            self._atualizar(destinacao="Uso e Consumo", preco_venda=2)

    def test_resale_to_consumption_preserves_previous_price_history(self):
        before = self.con.execute("SELECT count(*) FROM historico_precos_venda WHERE produto_id=1").fetchone()[0]
        self._atualizar()
        self.assertIsNone(self.con.execute("SELECT preco_venda FROM produtos WHERE id=1").fetchone()[0])
        after = self.con.execute("SELECT count(*) FROM historico_precos_venda WHERE produto_id=1").fetchone()[0]
        self.assertEqual(after, before + 1)
        self.assertEqual(self.con.execute("SELECT preco_novo FROM historico_precos_venda WHERE produto_id=1 ORDER BY id DESC LIMIT 1").fetchone()[0], None)

    def test_consumption_to_resale_requires_valid_price(self):
        row = self.con.execute("SELECT * FROM produtos WHERE id=2").fetchone()
        with self.assertRaises(ValueError):
            self.servico.atualizar_produto(
                2, codigo=row["codigo"], nome=row["nome"], unidade=row["unidade"],
                minimo=row["minimo"], destinacao="Revenda", preco_venda=None,
                ativo=row["ativo"], justificativa="Reclassificação",
            )
        self.servico.atualizar_produto(
            2, codigo=row["codigo"], nome=row["nome"], unidade=row["unidade"],
            minimo=row["minimo"], destinacao="Revenda", preco_venda=4.5,
            ativo=row["ativo"], justificativa="Reclassificação para revenda",
        )
        self.assertEqual(self.con.execute("SELECT preco_venda FROM produtos WHERE id=2").fetchone()[0], 4.5)

    def test_history_failure_rolls_back_product_and_queue(self):
        self.con.execute("""CREATE TRIGGER fail_price_history BEFORE INSERT ON historico_precos_venda
            BEGIN SELECT RAISE(ABORT, 'falha simulada'); END""")
        row = self.con.execute("SELECT * FROM produtos WHERE id=1").fetchone()
        pending_before = self.tracker.status().pending_count
        with self.assertRaises(sqlite3.IntegrityError):
            self.servico.atualizar_produto(
                1, codigo=row["codigo"], nome=row["nome"], unidade=row["unidade"],
                minimo=row["minimo"], destinacao="Revenda", preco_venda=13,
                ativo=row["ativo"], justificativa="Teste de rollback",
            )
        self.assertEqual(self.con.execute("SELECT preco_venda FROM produtos WHERE id=1").fetchone()[0], 10.0)
        self.assertEqual(self.tracker.status().pending_count, pending_before)

    def test_existing_movements_remain_unchanged(self):
        self.con.execute("INSERT INTO itens(id,produto_id,qtd_estoque,valor_total,valor_unit) VALUES (1,1,4,40,10)")
        before = tuple(self.con.execute("SELECT * FROM itens WHERE id=1").fetchone())
        self._atualizar()
        after = tuple(self.con.execute("SELECT * FROM itens WHERE id=1").fetchone())
        self.assertEqual(before, after)

    def test_hotel_and_restaurant_services_remain_isolated(self):
        other = sqlite3.connect(":memory:")
        other.row_factory = sqlite3.Row
        other.execute("PRAGMA foreign_keys=ON")
        other.executescript("""
            CREATE TABLE produtos(id INTEGER PRIMARY KEY,codigo TEXT UNIQUE NOT NULL,nome TEXT NOT NULL,
                unidade TEXT,minimo REAL,finalidade TEXT,ativo INTEGER);
            INSERT INTO produtos VALUES(1,'R1','Item restaurante','un',0,'uso e consumo',1);
        """)
        migrar_esquema_destinacao(other)
        tracker = SyncTracker(other)
        restaurante = ServicoProdutos(other, tracker, "Restaurante", self.sessao)
        restaurante.atualizar_produto(
            1, codigo="R1", nome="Item restaurante", unidade="un", minimo=0,
            destinacao="Revenda", preco_venda=8, ativo=1,
            justificativa="Classificação do Restaurante",
        )
        self._atualizar()
        self.assertEqual(self.con.execute("SELECT estabelecimento FROM historico_destinacao WHERE produto_id=1 ORDER BY id DESC LIMIT 1").fetchone()[0], "Hotel Lorde Camburi")
        self.assertEqual(other.execute("SELECT estabelecimento FROM historico_destinacao WHERE produto_id=1").fetchone()[0], "Restaurante")
        other.close()

    def test_update_and_history_survive_database_reopen(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as folder:
            path = Path(folder) / "produto_auditado.db"
            copy = sqlite3.connect(path)
            self.con.backup(copy)
            copy.row_factory = sqlite3.Row
            tracker = SyncTracker(copy)
            service = ServicoProdutos(copy, tracker, "Hotel Lorde Camburi", self.sessao)
            row = copy.execute("SELECT * FROM produtos WHERE id=1").fetchone()
            service.atualizar_produto(
                1, codigo=row["codigo"], nome=row["nome"], unidade=row["unidade"],
                minimo=row["minimo"], destinacao="Uso e Consumo", preco_venda=None,
                ativo=row["ativo"], justificativa="Persistência em teste",
            )
            copy.close()
            reopened = sqlite3.connect(path)
            try:
                self.assertEqual(reopened.execute("SELECT destinacao FROM produtos WHERE id=1").fetchone()[0], "Uso e Consumo")
                self.assertEqual(reopened.execute("SELECT count(*) FROM historico_destinacao WHERE produto_id=1").fetchone()[0], 2)
                self.assertEqual(reopened.execute("PRAGMA integrity_check").fetchone()[0], "ok")
            finally:
                reopened.close()

    def test_legacy_product_stays_unclassified_until_authorized_update(self):
        self.assertIsNone(self.con.execute("SELECT destinacao FROM produtos WHERE id=3").fetchone()[0])
        row = self.con.execute("SELECT * FROM produtos WHERE id=3").fetchone()
        self.sessao.perfil = "operador"
        with self.assertRaises(ValueError):
            self.servico.atualizar_produto(
                3, codigo=row["codigo"], nome=row["nome"], unidade=row["unidade"],
                minimo=row["minimo"], destinacao="Uso e Consumo", preco_venda=None,
                ativo=row["ativo"], justificativa="Classificação",
            )
        self.assertIsNone(self.con.execute("SELECT destinacao FROM produtos WHERE id=3").fetchone()[0])

    def test_related_sync_operations_share_transaction_and_stable_ids(self):
        self._atualizar()
        ops = self.con.execute(
            "SELECT operation_id,entity,payload FROM sync_operations ORDER BY rowid"
        ).fetchall()
        related = [row for row in ops if row["entity"] in {"produtos", "historico_destinacao", "historico_precos_venda"}]
        self.assertEqual({row["entity"] for row in related}, {"produtos", "historico_destinacao", "historico_precos_venda"})
        before_ids = [row["operation_id"] for row in related]
        self.tracker.mark_failed("Falha de transporte de teste", retry_after_seconds=0)
        after_ids = [row[0] for row in self.con.execute(
            "SELECT operation_id FROM sync_operations WHERE entity IN ('produtos','historico_destinacao','historico_precos_venda') ORDER BY rowid"
        )]
        self.assertEqual(before_ids, after_ids)
        self.assertEqual(self.tracker.status().pending_count, len(related))


if __name__ == "__main__":
    unittest.main()
