"""Regressões dos incidentes D01 a D04."""
from contextlib import closing
import sqlite3
from unittest.mock import patch

from flows import Fixture


class Regressions(Fixture):
    def edit(self, delete=False, fail_link=False):
        from dados import entradas
        values = dict(cod_forn="A", descricao="Item", produto=self.code + " - Item",
                      qtd="10", unidade="UN", fator="1", qtd_estoque="10", valor_total="50")
        execute = self.db.execute
        def write(sql, args=()):
            if fail_link and "INTO vinculos" in sql:
                raise sqlite3.IntegrityError("falha injetada")
            return execute(sql, args)
        with patch.object(self.db, "execute", side_effect=write):
            if delete:
                with self.assertRaisesRegex(ValueError, "negativo"):
                    entradas.excluir_item(self.db, self.nid, self.iid)
            elif fail_link:
                with self.assertRaises(sqlite3.IntegrityError):
                    entradas.salvar_item(self.db, self.nid, self.iid, values, self.pid)
            else:
                entradas.salvar_item(self.db, self.nid, self.iid, values, self.pid)

    def setUp(self):
        super().setUp()
        self.purchase()
        if self._testMethodName == "test_delete":
            self.exit_item(2)
            self.edit(delete=True)
            self.actual = self.stock()["estoque"]
        elif self._testMethodName == "test_cost":
            self.edit()
            self.assertEqual(self.db.q("SELECT valor_total FROM itens WHERE id=?", (self.iid,))[0][0], 50)
            self.actual = self.stock()["valor_unitario"]
        elif self._testMethodName == "test_partial":
            self.edit(fail_link=True)
            with closing(sqlite3.connect(self.db.DB)) as observer:
                self.actual = observer.execute("SELECT valor_total FROM itens WHERE id=?", (self.iid,)).fetchone()[0]
        else:
            def second_writer():
                with closing(sqlite3.connect(self.db.DB, timeout=.2)) as other:
                    other.execute("PRAGMA foreign_keys=ON")
                    other.execute("""INSERT INTO itens_saida(saida_id,produto_id,qtd,valor_unit,subtotal)
                        VALUES(?,?,7,2,14)""", (self.sid, self.pid))
                    other.commit()
            from dados.saidas import SaldoInsuficiente
            with self.assertRaises(SaldoInsuficiente):
                self.exit_item(6, second_writer)

            self.actual = self.stock()["estoque"]
        print(self._testMethodName, self.actual, flush=True)

    def test_delete(self):
        self.assertEqual(self.actual, 8)

    def test_cost(self):
        self.assertEqual(self.actual, 5)

    def test_partial(self):
        self.assertEqual(self.actual, 20)

    def test_concurrency(self):
        self.assertEqual(self.actual, 3)
