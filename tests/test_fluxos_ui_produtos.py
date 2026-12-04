import importlib
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


class TestFluxosUIProdutosTemporarios(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if any(name in sys.modules for name in (
            "dados.hotel.database", "dados.restaurante.database",
            "dados.usuarios.database", "login",
            "estoque_hotel.ui.produtos", "estoque_restaurante.ui.produtos",
        )):
            raise unittest.SkipTest(
                "Módulos de banco já carregados; não é seguro redirecionar a conexão após a importação."
            )
        cls.tempdir = tempfile.TemporaryDirectory(
            prefix="proj_estoque_ui_", dir=Path(__file__).resolve().parent
        )
        raiz_temp = Path(cls.tempdir.name)
        conectar_sqlite = sqlite3.connect

        def conectar_temporario(caminho, *args, **kwargs):
            nome = Path(str(caminho)).parent.name
            if nome in {"hotel", "restaurante", "usuarios"}:
                arquivo = "usuarios.db" if nome == "usuarios" else "estoque.db"
                destino = raiz_temp / nome / arquivo
                destino.parent.mkdir(parents=True, exist_ok=True)
                caminho = str(destino)
            return conectar_sqlite(caminho, *args, **kwargs)

        with patch.object(sqlite3, "connect", side_effect=conectar_temporario):
            cls.databases = {
                "Hotel": importlib.import_module("dados.hotel.database"),
                "Restaurante": importlib.import_module("dados.restaurante.database"),
            }
            cls.telas_produtos = {
                "Hotel": importlib.import_module("estoque_hotel.ui.produtos"),
                "Restaurante": importlib.import_module("estoque_restaurante.ui.produtos"),
            }
            cls.telas_notas = {
                "Hotel": importlib.import_module("estoque_hotel.ui.notas_detalhes"),
                "Restaurante": importlib.import_module("estoque_restaurante.ui.notas_detalhes"),
            }

        from sessao import sessao
        cls.sessao = sessao
        cls.sessao.iniciar({
            "id": 9001,
            "usuario": "teste_ui",
            "nome": "Usuário de teste",
            "perfil": "admin",
        })
        try:
            import tkinter as tk
            cls.raiz = tk._default_root or tk.Tk()
            cls.raiz.withdraw()
        except Exception as erro:
            raise unittest.SkipTest(f"Tkinter indisponível neste ambiente: {erro}")

    @classmethod
    def tearDownClass(cls):
        for database in getattr(cls, "databases", {}).values():
            try:
                database.con.close()
            except Exception:
                pass
        try:
            cls.raiz.destroy()
        except Exception:
            pass
        if hasattr(cls, "tempdir"):
            cls.tempdir.cleanup()

    def _dados_formulario(self, codigo, destinacao, preco=""):
        return {
            "codigo": codigo,
            "nome": f"Produto de teste {codigo}",
            "unidade": "un",
            "minimo": "0",
            "destinacao": destinacao,
            "preco_venda": preco,
            "ativo": 1,
        }

    def test_permissoes_de_administrador_sao_limitadas_ao_estabelecimento(self):
        self.sessao.iniciar({
            "id": 9002,
            "usuario": "admin_hotel",
            "nome": "Administrador do Hotel",
            "perfil": "admin",
            "estabelecimento": "hotel",
        })
        self.assertTrue(self.sessao.tem_permissao("usuarios.visualizar"))
        self.assertTrue(self.sessao.tem_permissao("usuarios.criar"))
        self.assertTrue(self.sessao.tem_acesso_estabelecimento("hotel"))
        self.assertFalse(self.sessao.tem_acesso_estabelecimento("restaurante"))
        self.assertFalse(self.sessao.tem_permissao("produtos.alterar_preco_venda"))
        self.assertTrue(self.sessao.selecionar_estabelecimento("hotel"))
        self.assertTrue(self.sessao.tem_permissao("produtos.alterar_preco_venda"))
        self.assertFalse(self.sessao.selecionar_estabelecimento("restaurante"))
        self.sessao.iniciar({
            "id": 9001,
            "usuario": "teste_ui",
            "nome": "Usuário de teste",
            "perfil": "admin",
            "estabelecimento": "geral",
        })

    def test_estoque_cadastrado_aparece_em_produtos_dashboard_e_relatorios(self):
        from datetime import datetime

        class TabelaFalsa:
            def __init__(self):
                self.linhas = {}

            def delete(self, *_):
                self.linhas.clear()

            def get_children(self):
                return tuple(self.linhas)

            def insert(self, _parent, _posicao, iid, values):
                self.linhas[iid] = values

        for estabelecimento, database in self.databases.items():
            with self.subTest(estabelecimento=estabelecimento):
                tela = self.telas_produtos[estabelecimento]
                codigo = "ESTOQUE-" + estabelecimento.upper()
                produto_id = database.servico_produtos.criar_produto(
                    codigo=codigo,
                    nome="Produto compartilhado entre visões",
                    unidade="un",
                    minimo=0,
                    destinacao="Uso e Consumo",
                    finalidade="uso e consumo",
                    preco_venda=None,
                    ativo=1,
                )
                nota = database.execute(
                    "INSERT INTO notas (numero, fornecedor, data) VALUES (?, ?, ?)",
                    ("NF-ESTOQUE", "Fornecedor de teste", "2026-12-01"),
                )
                database.execute(
                    """INSERT INTO itens
                       (nota_id, descricao, qtd, unidade, produto_id, fator,
                        qtd_estoque, valor_total, valor_unit)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (nota.lastrowid, "Produto de teste", 7, "un", produto_id, 1, 7, 35, 5),
                )
                database.commit()

                tabela = TabelaFalsa()
                tela.pt = tabela
                tela.busca_produto = None
                tela.estado_vazio = None
                tela.prod_refresh()
                self.assertIn(str(produto_id), tabela.linhas)
                self.assertEqual(tabela.linhas[str(produto_id)][3], "7")

                saldo_dashboard = database.q(
                    tela.ESTOQUE_SQL + " WHERE p.id=?", (produto_id,)
                )[0]["estoque"]
                self.assertEqual(float(saldo_dashboard), 7)

                saida = database.execute(
                    "INSERT INTO saidas (responsavel, tipo, data_hora) VALUES (?, ?, ?)",
                    ("Pessoa de teste", "uso e consumo", "2026-12-02 12:00:00"),
                )
                database.execute(
                    """INSERT INTO itens_saida
                       (saida_id, produto_id, qtd, valor_unit, subtotal)
                       VALUES (?, ?, ?, ?, ?)""",
                    (saida.lastrowid, produto_id, 2, 5, 10),
                )
                database.commit()

                nome_modulo = estabelecimento.casefold()
                importlib.import_module(f"estoque_{nome_modulo}.ui.saidas")
                relatorios = importlib.import_module(
                    f"estoque_{nome_modulo}.ui.relatorios"
                )
                saidas_ui = importlib.import_module(
                    f"estoque_{nome_modulo}.ui.saidas"
                )
                saidas_ui.st = tabela
                saidas_ui.sai_refresh()
                self.assertEqual(len(tabela.linhas), 1)
                self.assertEqual(next(iter(tabela.linhas.values()))[3], 1)

                total_relatorio = relatorios.buscar_saidas(
                    datetime(2026, 12, 1), datetime(2026, 12, 3), None
                )
                self.assertEqual(float(total_relatorio), 10)

    def test_abas_produtos_e_relatorios_abrem_nos_dois_estabelecimentos(self):
        from tkinter import ttk
        from ui import design_system as design

        design.configure_styles()
        for estabelecimento in ("Hotel", "Restaurante"):
            with self.subTest(estabelecimento=estabelecimento):
                nome_modulo = estabelecimento.casefold()
                database = self.databases[estabelecimento]
                tela_produtos = self.telas_produtos[estabelecimento]
                tela_relatorios = importlib.import_module(
                    f"estoque_{nome_modulo}.ui.relatorios"
                )
                produto_id = database.servico_produtos.criar_produto(
                    codigo="ABAS-" + estabelecimento.upper(),
                    nome="Produto visível na aba",
                    unidade="un",
                    minimo=0,
                    destinacao="Uso e Consumo",
                    finalidade="uso e consumo",
                    preco_venda=None,
                    ativo=1,
                )
                nota = database.execute(
                    "INSERT INTO notas (numero, fornecedor, data) VALUES (?, ?, ?)",
                    ("NF-ABAS", "Fornecedor de teste", "2026-12-01"),
                )
                database.execute(
                    """INSERT INTO itens
                       (nota_id, descricao, qtd, unidade, produto_id, fator,
                        qtd_estoque, valor_total, valor_unit)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (nota.lastrowid, "Produto de teste", 3, "un", produto_id, 1, 3, 15, 5),
                )
                database.commit()

                notebook = ttk.Notebook(self.raiz)
                aba_produtos = tela_produtos.criar_aba_produtos(
                    notebook, self.raiz
                )
                paginas_relatorios = tela_relatorios.criar_aba_relatorios(
                    notebook, self.raiz
                )
                self.assertEqual(str(aba_produtos.master), str(notebook))
                self.assertEqual(
                    str(paginas_relatorios["gerencial"].master), str(notebook)
                )
                self.assertEqual(
                    str(paginas_relatorios["movimentacoes"].master), str(notebook)
                )
                self.assertEqual(len(notebook.tabs()), 4)
                self.assertIn(str(produto_id), tela_produtos.pt.get_children())
                tela_produtos.busca_produto.set("Produto visível")
                self.assertIn(str(produto_id), tela_produtos.pt.get_children())
                tela_produtos.busca_produto.set("produto inexistente")
                self.assertNotIn(str(produto_id), tela_produtos.pt.get_children())
                tela_produtos.busca_produto.set("Produto visível")
                from ui.sidebar import criar_sidebar
                area = ttk.Frame(self.raiz)
                sidebar = criar_sidebar(
                    area, notebook, estabelecimento, "Teste", "Administrador",
                    lambda: None, estilo_notebook="Teste.TNotebook",
                    paginas_relatorios=paginas_relatorios,
                )
                nav = next(
                    child for child in sidebar.winfo_children()
                    if isinstance(child, ttk.Frame) is False
                    and child.winfo_class() == "Frame"
                    and any(
                        item.winfo_class() == "Button"
                        and item.cget("text").startswith("⌂")
                        for item in child.winfo_children()
                    )
                )
                botao_relatorios = next(
                    child for child in nav.winfo_children()
                    if child.winfo_class() == "Button"
                    and child.cget("text").startswith("▥   Relatórios")
                )
                botao_relatorios.invoke()
                self.assertEqual(notebook.select(), str(paginas_relatorios["inicio"]))
                submenu = nav.winfo_children()[-1]
                botao_gerencial = next(
                    child for child in submenu.winfo_children()
                    if child.winfo_class() == "Button"
                    and child.cget("text") == "Relatório Gerencial"
                )
                botao_gerencial.invoke()
                self.assertEqual(notebook.select(), str(paginas_relatorios["gerencial"]))
                notebook.select(paginas_relatorios["movimentacoes"])
                notebook.event_generate("<<NotebookTabChanged>>")
                self.raiz.update_idletasks()
                area.destroy()
                notebook.destroy()

    def test_cadastro_edicao_e_auditoria_nos_dois_estabelecimentos(self):
        for estabelecimento, tela in self.telas_produtos.items():
            with self.subTest(estabelecimento=estabelecimento):
                database = self.databases[estabelecimento]
                codigo = "UI-" + estabelecimento.upper()
                campos = [
                    self._dados_formulario(codigo, "Uso e Consumo"),
                    self._dados_formulario(codigo, "Revenda", "12,50"),
                    self._dados_formulario(codigo, "Revenda", "13,75"),
                ]
                chamadas_form = []

                def responder_form(*args, **kwargs):
                    chamadas_form.append(kwargs)
                    return campos.pop(0)

                with (
                    patch.object(tela, "form", side_effect=responder_form),
                    patch.object(tela, "ler_estoque_inicial", return_value=(0, 1, 0, 0, 0)),
                    patch.object(tela, "prod_refresh"),
                    patch.object(tela, "simpledialog") as dialogo,
                    patch.object(tela, "sel", return_value=None),
                ):
                    tela.prod_edit.__wrapped__(self.raiz, True)
                    produto = database.q(
                        "SELECT id, destinacao, preco_venda FROM produtos WHERE codigo=?",
                        (codigo,),
                    )[0]
                    self.assertEqual(produto["destinacao"], "Uso e Consumo")
                    self.assertIsNone(produto["preco_venda"])
                    self.assertTrue(callable(chamadas_form[0]["extra_content"]))
                    self.assertEqual(
                        chamadas_form[0]["conditional_fields"],
                        {"preco_venda": ("destinacao", "Revenda")},
                    )

                    tela.sel.return_value = str(produto["id"])
                    dialogo.askstring.return_value = "Reclassificação autorizada"
                    tela.prod_edit.__wrapped__(self.raiz, False)
                    dialogo.askstring.return_value = "Atualização de preço autorizada"
                    tela.prod_edit.__wrapped__(self.raiz, False)

                atualizado = database.q(
                    "SELECT destinacao, preco_venda FROM produtos WHERE id=?",
                    (produto["id"],),
                )[0]
                self.assertEqual(atualizado["destinacao"], "Revenda")
                self.assertEqual(float(atualizado["preco_venda"]), 13.75)
                self.assertEqual(
                    database.q("SELECT COUNT(*) AS n FROM historico_destinacao WHERE produto_id=?", (produto["id"],))[0]["n"],
                    1,
                )
                self.assertEqual(
                    database.q("SELECT COUNT(*) AS n FROM historico_precos_venda WHERE produto_id=?", (produto["id"],))[0]["n"],
                    2,
                )

    def test_criacao_rapida_a_partir_da_nota_fiscal_nos_dois_modulos(self):
        import tkinter as tk

        for estabelecimento, tela in self.telas_notas.items():
            with self.subTest(estabelecimento=estabelecimento):
                database = self.databases[estabelecimento]
                cursor = database.execute(
                    "INSERT INTO notas (numero, fornecedor, data) VALUES (?, ?, ?)",
                    ("NF-TESTE", "Fornecedor de teste", "2026-11-13"),
                )
                nota_id = cursor.lastrowid
                cursor = database.execute(
                    """INSERT INTO itens
                       (nota_id,cod_forn,descricao,qtd,unidade,produto_id,fator,
                        qtd_estoque,valor_total,valor_unit)
                       VALUES (?,?,?,?,?,?,?,?,?,?)""",
                    (nota_id, "FORN-1", "Produto da nota", 2, "un", None, 1, 2, 10, 5),
                )
                item_id = cursor.lastrowid
                database.commit()

                janela = tk.Toplevel(self.raiz)
                comandos = {}
                dados = self._dados_formulario(
                    f"NF-{estabelecimento.upper()}", "Revenda", "5,90"
                )

                def capturar_botoes(_parent, items):
                    comandos.update(items)

                with (
                    patch.object(tela, "buttons", side_effect=capturar_botoes),
                    patch.object(tela, "sel", return_value=str(item_id)),
                    patch.object(tela, "form", return_value=dados) as formulario,
                    patch.object(tela.messagebox, "showerror", side_effect=AssertionError),
                ):
                    tela.nota_win(janela, nota_id)
                    comandos["Criar produto"]()

                self.assertEqual(
                    formulario.call_args.kwargs["conditional_fields"],
                    {"preco_venda": ("destinacao", "Revenda")},
                )
                produto = database.q(
                    "SELECT id, destinacao, preco_venda FROM produtos WHERE codigo=?",
                    (dados["codigo"],),
                )[0]
                item = database.q(
                    "SELECT produto_id, qtd_estoque FROM itens WHERE id=?", (item_id,)
                )[0]
                self.assertEqual(produto["destinacao"], "Revenda")
                self.assertEqual(float(produto["preco_venda"]), 5.9)
                self.assertEqual(item["produto_id"], produto["id"])
                self.assertEqual(float(item["qtd_estoque"]), 2.0)
                janela.update_idletasks()
                janela.destroy()


if __name__ == "__main__":
    unittest.main()
