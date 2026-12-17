"""Contratos de apresentação e persistência nos dois estabelecimentos."""
import unittest
from unittest.mock import patch

from apresentacao.cadastro import Produto
from apresentacao.operacoes import sinteticas
from apresentacao.janela import Janela
from apresentacao.notas import Detalhes
from dados import entradas
from sessao import Sessao
from teste_qt import app, esperar


class ProdutosQt(unittest.TestCase):
    def setUp(self):
        self.bases, _ = self.enterContext(sinteticas(0, senha="apenas-teste"))
        self.sessao = Sessao()
        self.sessao.iniciar(dict(id=1, usuario="admin", nome="Teste", perfil="admin", estabelecimento="geral"))
        self.w = Janela(self.bases, self.sessao)
        self.addCleanup(self.w.close)

    def abrir(self, chave):
        self.w.trocar(chave)
        esperar(lambda: self.w.home.tarefa is None)
        self.ctx = self.w.contexto()

    def executar(self, fn, *args):
        return self.bases.executar(self.sessao, self.w.chave, fn, *args)

    def salvar(self, row=None):
        d = Produto(self.w, self.ctx, row)
        for k,v in {"codigo":"X", "nome":"Produto visível", "unidade":"UN"}.items():
            d.campos[k].setText(v)
        if row:
            d.campos["destinacao"].setCurrentText("Revenda")
            d.campos["preco_venda"].setText("13,75")
            d.campos["motivo"].setText("Ajuste")
        else:
            d.campos["destinacao"].setCurrentText("Uso e Consumo")
            d.campos["qtd"].setText("1")
            d.campos["valor"].setText("10")
        d.enviar()
        esperar(lambda: not d.tarefa)
        self.assertTrue(d.result(), d.aviso.text())
        return self.executar(lambda db: dict(db.servico_produtos.posicao(1)))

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

    def test_estoque_produtos_dashboard_relatorio(self):
        for k in self.bases:
            self.abrir(k)
            self.w.exibir("produtos")
            pagina = self.w.cache["produtos"][1]
            esperar(lambda: not pagina.tarefa)
            self.assertEqual(self.salvar()["estoque"], 1)
            self.w.alterou()
            esperar(lambda: not pagina.tarefa)
            self.assertEqual(pagina.modelo.rows[0]["estoque"], 1)
            self.w.mostrar_inicio()
            esperar(lambda: not self.w.home.tarefa)
            self.assertEqual(self.w.home.tabela.model().rowCount(), 1)
            self.w.abrir()
            esperar(lambda: not self.w.relatorio.tarefa)
            self.assertEqual(self.w.relatorio.modelo.rows[0]["valor_estoque"], 10)

    def test_abas_e_busca(self):
        for k in self.bases:
            self.abrir(k)
            self.salvar()
            for rota in ("produtos","relatorios","gerencial","movimentos"):
                self.w.botoes[rota].click()
                area, pagina = self.w.cache[rota]
                self.assertIs(self.w.paginas.currentWidget(), area)
                esperar(lambda: not getattr(pagina, "tarefa", None))
                if rota == "produtos":
                    for texto,n in (("Produto visível",1),("inexistente",0),("",1)):
                        pagina.busca.setText(texto)
                        pagina.filtrar()
                        self.assertEqual(len(pagina.modelo.rows), n)

    def test_cadastro_edicao_auditoria(self):
        for k in self.bases:
            self.abrir(k)
            row = self.salvar()
            self.assertEqual((row["destinacao"], row["preco_venda"]), ("Uso e Consumo",None))
            atual = self.salvar(row)
            self.assertEqual((atual["destinacao"], atual["preco_venda"]), ("Revenda",13.75))
            for tabela in ("historico_destinacao","historico_precos_venda"):
                self.assertEqual(self.executar(lambda db: len(db.q(f"SELECT id FROM {tabela} WHERE produto_id=1"))),1)

    def test_criacao_rapida_nota(self):
        for k in self.bases:
            self.abrir(k)
            nid = self.executar(lambda db: db.run("INSERT INTO notas(numero,fornecedor) VALUES('X','Lab')").lastrowid)
            self.executar(entradas.salvar_item,nid,None,dict(cod_forn="A",descricao="Item",qtd="2",
                unidade="UN",fator="1",qtd_estoque="",valor_total="10"),None)
            d = Detalhes(self.w,self.ctx,nid)
            esperar(lambda: not d.tarefa)
            def preencher(form, atualizar):
                form.campos["destinacao"].setCurrentText("Revenda")
                form.campos["preco_venda"].setText("5,90")
                form.enviar()
                esperar(lambda: not form.tarefa)
                self.assertTrue(form.result(),form.aviso.text())
            with patch("apresentacao.notas.abrir", preencher):
                d.criar(dict(d.tabela.model().rows[0]))
            row = self.executar(lambda db: dict(db.servico_produtos.posicao(1)))
            item = self.executar(entradas.itens,nid)[0]
            self.assertEqual((row["destinacao"], row["preco_venda"]), ("Revenda",5.9))
            self.assertEqual((item["produto_id"], item["qtd_estoque"]), (1,2))
