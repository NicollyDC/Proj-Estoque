"""Contratos congelados antes da consolidação. Dados exclusivamente sintéticos."""
import hashlib
import json
import re
import unittest

import test_relatorio_gerencial as fixture
from relatorios import gerencial
from relatorios.impressao import gerar_html_relatorio_gerencial
VERSOES = (gerencial,)


def assinatura(valor):
    data = json.dumps(valor, sort_keys=True, default=sorted, ensure_ascii=False)
    return hashlib.sha256(data.encode()).hexdigest()


class Equivalencia(unittest.TestCase):
    def banco(self):
        caso = fixture.RelatorioGerencialTests()
        caso.setUp()
        self.addCleanup(caso.tearDown)
        return caso.con

    def setUp(self):
        self.con = self.banco()
        self.con.execute("PRAGMA query_only=ON")

    def test_matriz(self):
        for mod in VERSOES:
            with self.subTest(modulo=mod.__name__):
                base = mod.obter_dados_relatorio(self.con)
                arroz = next(x for x in base if x["codigo"] == "P1")
                self.assertEqual(arroz["quantidade"], 6)
                self.assertEqual(arroz["valor_estoque"], 68)
                self.assertEqual(arroz["valor_potencial"], 120)
                self.assertAlmostEqual(arroz["lucro_potencial"], 52)
                self.assertAlmostEqual(arroz["margem_percentual"], 52/120)
                self.assertEqual(arroz["custo_medio"], 11.2)
                casos = []
                for ordem in mod.ORDENACOES:
                    for filtros in ({}, {"nome": " CAFÉ "}, {"fornecedor": "dor C"},
                                    {"situacao": "Estoque baixo ou zerado"},
                                    {"situacao": "Com estoque", "destinacao": "Revenda"},
                                    {"destinacao": "Uso e Consumo"}, {"nome": "inexistente"}):
                        rows = mod.obter_dados_relatorio(self.con, ordenacao=ordem, **filtros)
                        casos.append((ordem, filtros, rows, mod.resumir_dados(rows)))
                self.assertEqual(assinatura(casos), "0ab72a730d50840b158f34249fb47bcf5b9678992b491411ce530804bc231fce")

    def test_impressao(self):
        for mod in VERSOES:
            rows = mod.obter_dados_relatorio(self.con)
            rows[0]["nome"] = "<Item & teste>"
            for detailed in (False, True):
                page = gerar_html_relatorio_gerencial(
                    rows, "Loja <A>", "F & B", detalhado=detailed, data_referencia="01/01/2026")
                self.assertIn("&lt;Item &amp; teste&gt;", page)
                self.assertIn("Loja &lt;A&gt;", page)
                self.assertIn("A4 landscape", page)
                page = re.sub(r"\d{2}/\d{2}/\d{4} \d{2}:\d{2}", "EMISSAO", page)
                expected = ("d663ca667c6c9e9ebe16bfe2ba5de95ffe53917efe8a956918dd4dfb83285d4f"
                            if detailed else "8095320a37186d1c8638da6952b5f487f809959471b73929aabf21c20285bf3c")
                self.assertEqual(assinatura(page), expected)

    def test_bancos_independentes(self):
        outro = self.banco()
        outro.execute("INSERT INTO itens_saida(saida_id, produto_id, qtd, valor_unit, subtotal) VALUES(1,1,2,10,20)")
        outro.execute("PRAGMA query_only=ON")
        for mod, con, valor in [(gerencial, self.con, 68), (gerencial, outro, 48), (gerencial, self.con, 68)]:
            rows = mod.obter_dados_relatorio(con, nome="arroz")
            self.assertEqual(rows[0]["valor_estoque"], valor)
            self.assertEqual(len(rows), 1)

    def test_historico_extenso(self):
        con = self.banco()
        con.executemany("INSERT INTO itens(nota_id, produto_id, qtd_estoque, valor_total) VALUES(1,1,?,?)",
                        [(1, 3)] * 10000)
        con.execute("PRAGMA query_only=ON")
        for mod in VERSOES:
            row = mod.obter_dados_relatorio(con, nome="arroz")[0]
            self.assertEqual(row["ultimo_preco"], 12)
            self.assertEqual(row["quantidade"], 10006)
            self.assertAlmostEqual(row["valor_estoque"], 30068)
            self.assertAlmostEqual(row["custo_medio"], 30056/10005)


    def test_telas_operacionais(self):
        import sqlite3
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from contextlib import closing
        from teste_qt import esperar
        from apresentacao.gerencial import Gerencial
        from PySide6.QtCore import Qt
        with TemporaryDirectory() as tmp:
            for nome in ("Hotel Lorde Camburi", "Restaurante"):
                path = Path(tmp, nome+".db")
                with closing(sqlite3.connect(path)) as con:
                    self.con.backup(con)
                w = Gerencial(path, nome)
                try:
                    w.show()
                    esperar(lambda: w.tarefa is None)
                    self.assertEqual(len(w.modelo.rows), 3, w.estado.text())
                    self.assertEqual(w.modelo.headerData(4,Qt.Horizontal,Qt.TextAlignmentRole), Qt.AlignCenter)
                    w.busca.setText("Arroz")
                    esperar(lambda: len(w.modelo.rows)==1)
                    self.assertEqual(w.modelo.index(0,4).data(), "R$ 68,00")
                finally:
                    w.close()
