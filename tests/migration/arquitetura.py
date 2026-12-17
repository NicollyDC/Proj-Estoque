"""Verificações em processo novo, antes de importar a apresentação."""
import ast
import importlib
import sys
import unittest
from pathlib import Path
from unittest.mock import patch


class Arquitetura(unittest.TestCase):
    def test_servicos_sem_interface(self):
        bloqueados = ("tkinter", "PySide6", "apresentacao", "ui", "main", "login", "webbrowser",
                      "estoque_hotel", "estoque_restaurante")
        with patch.dict(sys.modules, dict.fromkeys(bloqueados)):
            for pasta in ("dados", "relatorios"):
                for arquivo in Path(pasta).rglob("*.py"):
                    modulo = ".".join(arquivo.with_suffix("").parts)
                    with self.subTest(modulo=modulo):
                        importlib.import_module(modulo)
                        for no in ast.walk(ast.parse(arquivo.read_text("utf-8-sig"))):
                            if isinstance(no, ast.ImportFrom):
                                self.assertNotIn((no.module or "").split(".")[0], bloqueados)
                            elif isinstance(no, ast.Import):
                                for nome in no.names:
                                    self.assertNotIn(nome.name.split(".")[0], bloqueados)

    def test_utilitarios(self):
        from dados import utilitarios as u
        from dados.recursos import hotel, restaurante
        from unittest.mock import Mock
        self.assertIsNot(hotel.q.__self__, restaurante.q.__self__)
        self.assertEqual(u.fmt(u.num("1,25")), "1.25")
        self.assertTrue(u.data_ok("2026-12-17"))
        self.assertFalse(u.data_ok("2026-02-30"))
        for db in (hotel, restaurante):
            q = Mock(return_value=[dict(codigo="X", nome=db.nome, id=1)])
            self.assertEqual(u.prod_map(q), {"X - " + db.nome: 1})
            q.assert_called_once()

    def test_interface_exclusiva(self):
        for arquivo in Path(".").rglob("*.py"):
            for no in ast.walk(ast.parse(arquivo.read_text("utf-8-sig"))):
                if isinstance(no, (ast.ImportFrom, ast.Import)):
                    nomes = [no.module or ""] if isinstance(no, ast.ImportFrom) else [n.name for n in no.names]
                    for nome in nomes:
                        self.assertNotIn(nome.split(".")[0], ("tkinter","_tkinter","ui","qt_lab"), str(arquivo))

    def test_configuracao_fiscal_externa(self):
        import os
        from tempfile import TemporaryDirectory
        from dados import fiscal
        with TemporaryDirectory() as tmp, patch.dict(os.environ, {}, clear=True):
            raiz = Path(tmp)
            pasta = raiz / "estoque_hotel"
            pasta.mkdir()
            with patch.object(fiscal, "__file__", str(raiz/"dados/fiscal.py")):
                self.assertEqual(fiscal.cnpj("restaurante"), "")
                (pasta/"config.py").write_text('CNPJ_ESTABELECIMENTO = "11111111111111"\nraise AssertionError()', encoding="utf8")
                self.assertEqual(fiscal.cnpj("hotel"), "1"*14)
                os.environ["PROJ_ESTOQUE_CNPJ_HOTEL"] = "2"*14
                self.assertEqual(fiscal.cnpj("hotel"), "2"*14)
                os.environ["PROJ_ESTOQUE_CNPJ_HOTEL"] = "inválido"
                with self.assertRaises(ValueError):
                    fiscal.cnpj("hotel")
