import sqlite3
import tempfile
import unittest
from pathlib import Path

from dados.estoque import migrar_esquema_destinacao, normalizar_destinacao
from dados.servicos_produtos import ServicoProdutos
from dados.sync import SyncTracker
from sessao import Sessao
from relatorios.impressao import gerar_html_fluxo_individual, gerar_html_relatorio_gerencial
from relatorios.gerencial import (
    filtrar_detalhes_fluxo,
    obter_dados_relatorio,
    resumir_dados,
)


class RelatorioGerencialTests(unittest.TestCase):
    estabelecimento = "Hotel Lorde Camburi"
    arquivo = False

    def setUp(self):
        caminho = ":memory:"
        if self.arquivo:
            caminho = Path(self.enterContext(tempfile.TemporaryDirectory())) / "estoque.db"
        self.con = sqlite3.connect(caminho)
        self.con.row_factory = sqlite3.Row
        self.con.execute("PRAGMA foreign_keys=ON")
        self.con.executescript("""
            CREATE TABLE produtos (
                id INTEGER PRIMARY KEY, codigo TEXT UNIQUE NOT NULL, nome TEXT NOT NULL,
                unidade TEXT, minimo REAL DEFAULT 0, finalidade TEXT, ativo INTEGER DEFAULT 1
            );
            CREATE TABLE notas (
                id INTEGER PRIMARY KEY, numero TEXT NOT NULL, fornecedor TEXT,
                data TEXT, faturada INTEGER DEFAULT 0
            );
            CREATE TABLE itens (
                id INTEGER PRIMARY KEY, nota_id INTEGER REFERENCES notas(id),
                descricao TEXT, qtd REAL, qtd_estoque REAL, valor_total REAL,
                valor_unit REAL, produto_id INTEGER REFERENCES produtos(id)
            );
            CREATE TABLE vinculos (
                fornecedor TEXT, cod_forn TEXT, produto_id INTEGER REFERENCES produtos(id), fator REAL,
                PRIMARY KEY(fornecedor, cod_forn)
            );
            CREATE TABLE saidas (
                id INTEGER PRIMARY KEY, responsavel TEXT, tipo TEXT, data_hora TEXT
            );
            CREATE TABLE itens_saida (
                id INTEGER PRIMARY KEY, saida_id INTEGER REFERENCES saidas(id),
                produto_id INTEGER REFERENCES produtos(id), qtd REAL, valor_unit REAL, subtotal REAL
            );
            CREATE TABLE ajustes_estoque (
                id INTEGER PRIMARY KEY, produto_id INTEGER REFERENCES produtos(id),
                estoque_anterior REAL, estoque_novo REAL, diferenca REAL,
                valor_unit REAL, data_hora TEXT, responsavel TEXT, motivo TEXT, observacao TEXT
            );
            INSERT INTO produtos(id,codigo,nome,unidade,minimo,finalidade,ativo)
                VALUES (1,'P1','Arroz','kg',2,'venda',1),
                       (2,'P2','Café','kg',1,'uso e consumo',1),
                       (3,'P3','Sem custo','un',0,NULL,1);
            INSERT INTO notas(id,numero,fornecedor,data) VALUES
                (1,'NF-1','Fornecedor A','2026-01-01'),
                (2,'NF-2','Fornecedor B','2026-02-01');
            INSERT INTO itens(id,nota_id,descricao,qtd,qtd_estoque,valor_total,valor_unit,produto_id) VALUES
                (1,1,'Arroz',2,2,20,10,1),
                (2,2,'Arroz',3,3,36,12,1),
                (3,1,'Café',4,4,20,5,2);
            INSERT INTO vinculos(fornecedor,cod_forn,produto_id,fator)
                VALUES ('Fornecedor C','C1',1,1);
            INSERT INTO saidas(id,responsavel,tipo,data_hora) VALUES (1,'Usuário','venda','2026-02-10');
            INSERT INTO itens_saida(id,saida_id,produto_id,qtd,valor_unit,subtotal)
                VALUES (1,1,1,1,10,10);
            INSERT INTO ajustes_estoque(id,produto_id,estoque_anterior,estoque_novo,diferenca,
                valor_unit,data_hora,responsavel,motivo)
                VALUES (1,1,5,7,2,11,'2026-02-11','Usuário','Inventário');
        """)
        migrar_esquema_destinacao(self.con)
        self.sessao = Sessao()
        self.sessao.iniciar({"id": 1, "usuario": "admin", "nome": "Admin", "perfil": "admin"})
        self.servico = ServicoProdutos(
            self.con, SyncTracker(self.con), self.estabelecimento, self.sessao
        )
        self.servico.atualizar_produto(
            1, codigo="P1", nome="Arroz", unidade="kg", minimo=2,
            destinacao="Revenda", preco_venda=20, ativo=1,
            justificativa="Classificação inicial confirmada",
        )
        self.servico.atualizar_produto(
            2, codigo="P2", nome="Café", unidade="kg", minimo=1,
            destinacao="Uso e Consumo", preco_venda=None, ativo=1,
            justificativa="Classificação inicial confirmada",
        )

    def tearDown(self):
        self.con.close()

    def test_migration_is_idempotent_and_does_not_reclassify_products(self):
        con = sqlite3.connect(":memory:")
        con.execute("CREATE TABLE produtos(id INTEGER PRIMARY KEY, finalidade TEXT)")
        con.execute("INSERT INTO produtos(id, finalidade) VALUES (1, 'venda'), (2, 'uso e consumo')")
        migrar_esquema_destinacao(con)
        migrar_esquema_destinacao(con)
        cols = {row[1] for row in con.execute("PRAGMA table_info(produtos)")}
        self.assertIn("preco_venda", cols)
        self.assertIn("destinacao", cols)
        self.assertIsNone(con.execute("SELECT destinacao FROM produtos WHERE id=1").fetchone()[0])
        self.assertIsNone(con.execute("SELECT destinacao FROM produtos WHERE id=2").fetchone()[0])
        self.assertEqual(con.execute("SELECT finalidade FROM produtos WHERE id=1").fetchone()[0], "venda")
        con.close()

    def test_legacy_values_are_presented_with_consistent_labels(self):
        self.assertEqual(normalizar_destinacao("venda"), "Revenda")
        self.assertEqual(normalizar_destinacao("uso e consumo"), "Uso e Consumo")
        self.assertIsNone(normalizar_destinacao(None))

    def test_weighted_purchase_cost_last_purchase_and_official_inventory_value(self):
        rows = obter_dados_relatorio(self.con, destinacao="Revenda")
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["ultimo_preco"], 12)
        self.assertAlmostEqual(row["custo_medio"], 11.2)
        self.assertAlmostEqual(row["quantidade"], 6)
        self.assertAlmostEqual(row["valor_unitario"], 68 / 6)
        self.assertAlmostEqual(row["valor_estoque"], 68)
        self.assertAlmostEqual(row["valor_potencial"], 120)

    def test_opening_inventory_reports_reference_cost_margin_and_potential_profit(self):
        produto_id = self.servico.criar_produto(
            codigo="ABERTURA-1", nome="Produto importado", unidade="UN", minimo=0,
            destinacao="Revenda", finalidade="venda", preco_venda=4.0, ativo=1,
        )
        self.con.execute(
            """INSERT INTO ajustes_estoque
               (produto_id,estoque_anterior,estoque_novo,diferenca,valor_unit,
                data_hora,responsavel,motivo,observacao)
               VALUES (?,0,12,12,1.99,'2026-11-30T12:00:00-03:00',
                       'Teste','Estoque inicial','Importação de teste')""",
            (produto_id,),
        )
        row = obter_dados_relatorio(self.con, nome="Produto importado")[0]
        self.assertEqual(row["unidade"], "UN")
        self.assertEqual(row["valor_unitario_referencia"], 1.99)
        self.assertAlmostEqual(row["valor_potencial"], 48.0)
        self.assertAlmostEqual(row["lucro_potencial"], 24.12)
        self.assertAlmostEqual(row["margem_percentual"], 0.5025)
        html = gerar_html_relatorio_gerencial([row], "Hotel")
        self.assertIn("Lucro bruto estimado", html)
        self.assertIn("Margem bruta</th>", html)
        self.assertIn("50,25%", html)

    def test_zero_stock_uses_last_known_cost_for_margin(self):
        produto_id = self.servico.criar_produto(
            codigo="ZERADO-1", nome="Produto zerado", unidade="UN", minimo=0,
            destinacao="Revenda", finalidade="venda", preco_venda=4.0, ativo=1,
        )
        self.con.execute(
            """INSERT INTO ajustes_estoque
               (produto_id,estoque_anterior,estoque_novo,diferenca,valor_unit,
                data_hora,responsavel,motivo,observacao)
               VALUES (?,0,0,0,1.99,'2026-11-30T12:00:00-03:00',
                       'Teste','Estoque inicial','Importação de teste')""",
            (produto_id,),
        )
        row = obter_dados_relatorio(self.con, nome="Produto zerado")[0]
        self.assertEqual(row["valor_potencial"], 0)
        self.assertEqual(row["lucro_potencial"], 0)
        self.assertAlmostEqual(row["margem_percentual"], 0.5025)

    def test_margin_and_profit_are_unavailable_when_cost_is_unknown(self):
        produto_id = self.servico.criar_produto(
            codigo="SEM-CUSTO-1", nome="Revenda sem custo", unidade="UN", minimo=0,
            destinacao="Revenda", finalidade="venda", preco_venda=5.0, ativo=1,
        )
        self.con.execute(
            """INSERT INTO ajustes_estoque
               (produto_id,estoque_anterior,estoque_novo,diferenca,valor_unit,
                data_hora,responsavel,motivo,observacao)
               VALUES (?,0,3,3,0,'2026-11-30T12:00:00-03:00',
                       'Teste','Estoque inicial','Custo não informado')""",
            (produto_id,),
        )
        row = obter_dados_relatorio(self.con, nome="Revenda sem custo")[0]
        self.assertIsNone(row["valor_unitario_referencia"])
        self.assertIsNone(row["lucro_potencial"])
        self.assertIsNone(row["margem_percentual"])
        self.assertIsNone(resumir_dados([row])["lucro_potencial"])

    def test_consumption_product_never_has_sale_values(self):
        rows = obter_dados_relatorio(self.con, destinacao="Uso e Consumo")
        row = rows[0]
        self.assertIsNone(row["preco_venda_exibicao"])
        self.assertIsNone(row["valor_potencial"])
        html = gerar_html_relatorio_gerencial(rows, "Hotel")
        self.assertIn("Produtos destinados ao uso e consumo", html)
        self.assertNotIn("Preço de venda unitário", html)

    def test_print_gerencial_has_resumed_and_detailed_accessible_versions(self):
        rows = obter_dados_relatorio(self.con)
        resumido = gerar_html_relatorio_gerencial(rows, "Hotel")
        detalhado = gerar_html_relatorio_gerencial(rows, "Hotel", detalhado=True)
        self.assertIn("size: A4 landscape", resumido)
        self.assertIn("font: 12pt Arial", resumido)
        self.assertIn("margin: 9mm 10mm 12mm", resumido)
        self.assertIn("padding: 1.5pt 4pt", resumido)
        self.assertEqual(resumido.count("<table>"), 2)
        self.assertIn("Preço venda</th>", resumido)
        self.assertIn("text-align: center", resumido)
        self.assertNotIn("Estimativa de venda dos produtos para revenda", resumido)
        self.assertEqual(resumido.count("<td class='produto'>Arroz</td>"), 1)
        self.assertIn("Valor investido em estoque", resumido)
        self.assertNotIn("Custo médio ponderado</th>", resumido)
        self.assertIn("Custo médio pond.</th>", detalhado)
        self.assertIn("Últ. preço compra</th>", detalhado)
        self.assertIn("Produtos destinados à revenda", detalhado)
        self.assertIn("Produtos destinados ao uso e consumo", detalhado)

    def test_missing_purchase_history_is_unavailable_not_zero(self):
        rows = obter_dados_relatorio(self.con, nome="Sem custo")
        self.assertEqual(len(rows), 1)
        self.assertIsNone(rows[0]["ultimo_preco"])
        self.assertIsNone(rows[0]["custo_medio"])
        self.assertEqual(rows[0]["destinacao_exibicao"], "Pendente de classificação")

    def test_combined_filters_and_supplier_links(self):
        rows = obter_dados_relatorio(
            self.con,
            nome="arr",
            destinacao="Revenda",
            fornecedor="Fornecedor C",
            situacao="Com estoque",
            ordenacao="Quantidade em estoque",
        )
        self.assertEqual([row["id"] for row in rows], [1])

    def test_summary_separates_products_from_units_and_handles_unknown_cost(self):
        rows = obter_dados_relatorio(self.con)
        resumo = resumir_dados(rows)
        self.assertEqual(resumo["quantidade_produtos"], 3)
        self.assertAlmostEqual(resumo["quantidade_total"], 10)
        self.assertEqual(resumo["valor_total"], 88)
        self.assertEqual(resumo["custo_medio"], 8.8)

    def test_audit_history_is_append_only_and_protects_product_deletion(self):
        historico_id = self.con.execute(
            "SELECT id FROM historico_destinacao WHERE produto_id=1"
        ).fetchone()[0]
        with self.assertRaises(sqlite3.IntegrityError):
            self.con.execute("UPDATE historico_destinacao SET justificativa='alterada' WHERE id=?", (historico_id,))
        with self.assertRaises(sqlite3.IntegrityError):
            self.con.execute("DELETE FROM historico_destinacao WHERE id=?", (historico_id,))
        with self.assertRaises(sqlite3.IntegrityError):
            self.con.execute("DELETE FROM produtos WHERE id=1")

    def test_product_destinations_enforce_conditional_sale_price(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.con.execute("UPDATE produtos SET destinacao='Uso e Consumo', preco_venda=20 WHERE id=1")
        with self.assertRaises(sqlite3.IntegrityError):
            self.con.execute("INSERT INTO produtos(codigo,nome,destinacao,preco_venda) VALUES ('P4','Novo',NULL,NULL)")
        with self.assertRaises(sqlite3.IntegrityError):
            self.con.execute("UPDATE produtos SET destinacao='Uso e Consumo', preco_venda=NULL WHERE id=1")
        self.servico.atualizar_produto(
            1, codigo="P1", nome="Arroz", unidade="kg", minimo=2,
            destinacao="Uso e Consumo", preco_venda=None, ativo=1,
            justificativa="Produto destinado ao consumo interno",
        )
        self.assertIsNone(self.con.execute("SELECT preco_venda FROM produtos WHERE id=1").fetchone()[0])

    def test_individual_flow_print_contains_only_selected_report(self):
        periodos = [{"exibicao": "02/2026"}]
        html = gerar_html_fluxo_individual(
            "Relatório de Fluxo de Compras", "Hotel", "02/2026", periodos,
            [56.0], [], lambda valor: f"R$ {valor:.2f}", str,
        )
        self.assertIn("Relatório de Fluxo de Compras", html)
        self.assertNotIn("Relatório de Fluxo de Saídas", html)
        self.assertNotIn("Relatório Gerencial", html)

    def test_flow_details_follow_the_selected_report(self):
        detalhes = [
            ("02/2026", {"tipo": "Compra", "produto": "Arroz"}),
            ("02/2026", {"tipo": "venda", "produto": "Café"}),
            ("02/2026", {"tipo": "Ajuste de estoque", "produto": "Feijão"}),
        ]
        compras = filtrar_detalhes_fluxo(detalhes, "compras")
        saidas = filtrar_detalhes_fluxo(detalhes, "saidas")
        self.assertEqual([item[1]["produto"] for item in compras], ["Arroz"])
        self.assertEqual([item[1]["produto"] for item in saidas], ["Café"])

    def test_destinations_and_audit_survive_database_reopen(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as temp_dir:
            path = Path(temp_dir) / "estoque_temporario.db"
            persistente = sqlite3.connect(path)
            self.con.backup(persistente)
            persistente.row_factory = sqlite3.Row
            sessao_persistente = Sessao()
            sessao_persistente.iniciar({"id": 1, "usuario": "admin", "nome": "Admin", "perfil": "admin"})
            servico_persistente = ServicoProdutos(
                persistente, SyncTracker(persistente), self.estabelecimento,
                sessao_persistente,
            )
            servico_persistente.atualizar_produto(
                1, codigo="P1", nome="Arroz", unidade="kg", minimo=2,
                destinacao="Uso e Consumo", preco_venda=None, ativo=1,
                justificativa="Atualização para teste de persistência",
            )
            persistente.close()
            reaberto = sqlite3.connect(path)
            self.assertEqual(reaberto.execute("SELECT destinacao FROM produtos WHERE id=1").fetchone()[0], "Uso e Consumo")
            self.assertEqual(reaberto.execute("SELECT count(*) FROM historico_destinacao WHERE produto_id=1").fetchone()[0], 2)
            reaberto.close()


if __name__ == "__main__":
    unittest.main()
