import os
import unittest
from contextlib import closing
from time import monotonic, sleep

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from apresentacao.cenario import laboratorio, leitura
from apresentacao.gerencial import Gerencial
from relatorios.gerencial import obter_dados_relatorio, primeira_pagina, ORDENACOES
from relatorios.impressao import valores_tabela, gerar_html_relatorio_gerencial


def esperar(condicao):
    limite = monotonic() + 10
    while not condicao():
        if monotonic() >= limite:
            raise AssertionError("Tempo excedido")
        app.processEvents()
        sleep(.002)


from apresentacao.tema import aplicar
from apresentacao.janela import Janela
from apresentacao.tarefas import AgendaQt
from sessao import Sessao

app = QApplication.instance() or QApplication([])
aplicar(app)


class TesteQt(unittest.TestCase):
    def setUp(self):
        self.db = self.enterContext(laboratorio(100))

    def janela(self, chave):
        w = Gerencial(self.db[chave], chave)
        self.addCleanup(w.close)
        w.show()
        esperar(lambda: w.tarefa is None)
        return w

    def conferir_alinhamento(self, tabela):
        modelo = tabela.model()
        centro = Qt.AlignmentFlag.AlignCenter
        papel = Qt.ItemDataRole.TextAlignmentRole
        self.assertEqual(tabela.horizontalHeader().defaultAlignment(), centro)
        self.assertGreater(modelo.rowCount(), 0)
        for j in range(modelo.columnCount()):
            self.assertEqual(modelo.headerData(j, Qt.Horizontal, papel), centro)
            idx = modelo.index(0, j)
            self.assertEqual(idx.data(papel), centro)
            self.assertEqual(idx.data(), idx.data(Qt.AccessibleTextRole))

    def conferir_a4(self, documento):
        self.assertRegex(documento, r"@page\s*\{\s*size:\s*A4 landscape;\s*margin:\s*(14mm|9mm 10mm 12mm);")
        self.assertIn("counter(page)", documento)
        self.assertIn("counter(pages)", documento)

    def test_alinhamento(self):
        for chave in self.db:
            w = self.janela(chave)
            self.conferir_alinhamento(w.tabela)
            w.barra.proxima.click()
            w.resize(960, 600)
            self.conferir_alinhamento(w.tabela)
            w.busca.setText("Arroz")
            w.filtrar()
            w.ordem.setCurrentIndex(1)
            self.conferir_alinhamento(w.tabela)
            w.carregar()
            esperar(lambda: w.tarefa is None)
            self.conferir_alinhamento(w.tabela)
            self.assertEqual(w.tabela.model().index(0,0).data(),
                             valores_tabela(w.modelo.rows[0])[w.modelo.colunas[0][0]])

    def test_alinhamento_paginas(self):
        bases, s = self.laboratorio_escrita()
        w = Janela(bases, s)
        self.addCleanup(w.close)
        for chave in bases:
            w.trocar(chave)
            for rota in ("inicio", "notas", "produtos", "saidas"):
                w.exibir(rota)
                tela = w.cache[rota][1]
                esperar(lambda: tela.tarefa is None)
                self.conferir_alinhamento(tela.tabela)
                if rota == "produtos":
                    tela.ordenar(0)
                    self.conferir_alinhamento(tela.tabela)

    def test_dados(self):
        for chave, caminho in self.db.items():
            w = self.janela(chave)
            self.assertTrue(w.completo, w.estado.text())
            with closing(leitura(caminho)) as con:
                esperado = obter_dados_relatorio(con)
                self.assertEqual(primeira_pagina(con), esperado[:40])
                self.assertEqual(w.modelo.rows, esperado)
                self.assertEqual(w.barra.pagina.rows, esperado[:20])
                w.barra.proxima.click()
                self.assertEqual(w.barra.pagina.rows, esperado[20:40])
                for ordem in ORDENACOES:
                    w.ordem.setCurrentText(ordem)
                    self.assertEqual(w.modelo.rows, obter_dados_relatorio(con, ordenacao=ordem))
                w.destino.setCurrentText("Revenda")
                w.fornecedor.setCurrentText("Fornecedor 2")
                w.situacao.setCurrentText("Com estoque")
                w.busca.setText("café")
                w.filtrar()
                self.assertEqual(w.modelo.rows, obter_dados_relatorio(con, *w.filtros()))
                w.busca.clear()
                w.filtrar()
                self.assertGreater(w.modelo.rowCount(), 0)
                linha = w.modelo.rows[0]
                self.assertEqual(w.modelo.index(0,4).data(), valores_tabela(linha)["investimento"])
                for detalhado in (0, 1):
                    w.versao.setCurrentIndex(detalhado)
                    texto = (f"Busca: todas; destinação: Revenda; fornecedor: Fornecedor 2; "
                             f"estoque: Com estoque; ordenação: {ordem}")
                    self.conferir_a4(w.html())
                    self.assertEqual(w.html(), gerar_html_relatorio_gerencial(
                        w.modelo.rows, chave, texto, detalhado=bool(detalhado)))
            w.close()

    def test_acessibilidade(self):
        w = self.janela("hotel")
        w.activateWindow()
        esperar(w.isActiveWindow)
        self.assertAlmostEqual(w.devicePixelRatioF(), float(os.environ["QT_SCALE_FACTOR"]), delta=.1)
        for largura in (850, 1200, 960):
            w.resize(largura, 620)
            QTest.qWait(30)
            self.assertGreater(w.tabela.viewport().height(), 90)
            self.assertTrue(w.rect().contains(w.imprimir.geometry()))
        QTest.keyClick(w, Qt.Key_F, Qt.ControlModifier)
        esperar(w.busca.hasFocus)
        QTest.keyClick(w.busca, Qt.Key_Tab)
        self.assertTrue(w.fornecedor.hasFocus())
        self.assertTrue(w.tabela.accessibleName())
        w.tecnico.setChecked(True)
        self.assertFalse(w.tabela.isColumnHidden(8))
        w.busca.setText("inexistente")
        esperar(lambda: w.modelo.rowCount() == 0)
        self.assertFalse(w.imprimir.isEnabled())
        w.busca.clear()
        esperar(lambda: w.modelo.rowCount() == 100)
        w.atualizar.click()
        w.close()
        self.assertTrue(w.tarefa is None or not w.tarefa.isRunning())

    def test_erro(self):
        w = Gerencial(self.db["hotel"].with_name("ausente.db"), "Teste")
        self.addCleanup(w.close)
        esperar(lambda: w.tarefa is None)
        self.assertFalse(w.completo)
        self.assertIn("Falha", w.estado.text())
        self.assertFalse(w.imprimir.isEnabled())
        self.assertTrue(w.atualizar.isEnabled())

    def test_produtos(self):
        from apresentacao.produtos import Produtos, dados
        import sqlite3
        for chave, caminho in self.db.items():
            with closing(sqlite3.connect(caminho)) as con, con:
                con.execute("INSERT INTO vinculos VALUES ('Teste','A',1,12)")
            w = Produtos(caminho, chave.capitalize())
            self.addCleanup(w.encerrar)
            esperar(lambda: w.tarefa is None)
            self.assertEqual(len(w.base), 100, w.estado.text())
            w.barra.proxima.click()
            self.assertEqual(w.barra.pagina.rows, w.base[20:40])
            w.busca.setText(" p00001 ")
            w.filtrar()
            self.assertEqual(w.modelo.rowCount(), 1)
            self.assertEqual(w.modelo.index(0, 6).data(), "R$ 240,00")
            w.tabela.selectRow(0)
            self.assertIn("× 12", w.detalhe.text())
            self.assertIn("UN", w.detalhe.text())
            w.busca.clear()
            w.ordenar(5)
            self.assertEqual(w.modelo.rows[0]["valor_unitario"], 2)
            w.ordenar(5)
            self.assertEqual(w.modelo.rows[0]["valor_unitario"], 5)
            with closing(leitura(caminho)) as con:
                with self.assertRaises(sqlite3.OperationalError):
                    con.execute("UPDATE produtos SET minimo=0")
                html = dados(lambda sql: con.execute(sql).fetchall(), chave.capitalize(), True)
                self.conferir_a4(html)
                self.assertIn("28.000,00", html)
                self.assertIn(chave.capitalize(), html)
                self.assertNotIn(("Hotel" if chave=="restaurante" else "Restaurante") + " ·", html)

    def test_relatorios(self):
        from datetime import date
        from unittest.mock import patch
        self.enterContext(patch("relatorios.movimentos.hoje", return_value=date(2026, 12, 17)))
        from apresentacao.relatorios import Movimentos, Saidas, saidas
        from relatorios.movimentos import consultar
        for k, caminho in self.db.items():
            w = Movimentos(caminho, k.capitalize())
            self.addCleanup(w.encerrar)
            esperar(lambda: w.tarefa is None)
            self.assertEqual(w.tabela.model().rowCount(), 1, w.estado.text())
            self.conferir_alinhamento(w.tabela)
            self.assertEqual(w.valores[2].text(), "R$ 28.000,00")
            w.vazios.click()
            esperar(lambda: w.tarefa is None)
            self.assertEqual(w.tabela.model().rowCount(), 24)
            w.modo.setCurrentText("Ano")
            esperar(lambda: w.tarefa is None)
            self.assertEqual(w.tabela.model().rowCount(), 10)
            with closing(leitura(caminho)) as con:
                def q(sql, p=()):
                    return con.execute(sql, p).fetchall()
                args = (q, k.capitalize(), "Dia", "2026-01-01", "2026-01-02", "venda", True, True)
                self.assertEqual(consultar(*args)[1], (7000, 1400, 5600))
                for escopo in ("compras", "saidas", "resumo"):
                    doc = consultar(*args, escopo)
                    self.assertIn(k.capitalize(), doc)
                    self.assertIn("00001", doc)
                    self.conferir_a4(doc)
                    self.assertNotIn("{html.", doc)
                s = Saidas(caminho, k.capitalize())
                self.addCleanup(s.encerrar)
                esperar(lambda: s.tarefa is None)
                self.conferir_alinhamento(s.tabela)
                self.assertEqual(s.tabela.model().rowCount(), 1000)
                filtros = {key: "" for key in s.filtros}
                filtros["produto"] = "00001"
                rows, resumo, doc = saidas(q, filtros, k.capitalize(), True)
                self.conferir_a4(doc)
                self.assertEqual(resumo, (10,20,60))
                self.assertIn(k.capitalize(), doc)

    def test_local_operador(self):
        from unittest.mock import patch
        from datetime import date
        self.enterContext(patch("relatorios.movimentos.hoje", return_value=date(2026, 12, 17)))
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from hashlib import sha256
        from capturas import bases
        from apresentacao.acesso import Acesso
        from apresentacao.operacoes import sinteticas
        from dados.usuarios import database, servico

        raiz = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(bases(raiz))
        self.enterContext(patch.dict(os.environ, PROJ_ESTOQUE_DATA_DIR=str(raiz)))
        arquivos = {k: raiz/k/"estoque.db" for k in ("hotel", "restaurante")}
        usuarios = raiz/"usuarios/usuarios.db"
        database.inicializar(raiz)
        try:
            admin = Sessao()
            admin.iniciar(servico.autenticar("laboratorio", "somente-teste"))
            escopo = servico.contexto(admin)
            for login in ("operador", "inativo"):
                uid = servico.criar(admin, escopo, login, "Teste", "apenas-local", "operador", "hotel")
            servico.definir_ativo(admin, escopo, uid, False)
        finally:
            database.fechar()

        def resumo():
            return [sha256(f.read_bytes()).digest() for f in (usuarios, *arquivos.values())]

        antes = resumo()
        w = Acesso(arquivos, usuarios)
        self.addCleanup(w.close)
        w.show()
        for login, valido in (("inativo",False), ("operador",True)):
            w.usuario.setText(login)
            w.senha.setText("apenas-local")
            w.entrar()
            esperar(lambda: w.tarefa is None)
            self.assertEqual(w.sessao.esta_logado(), valido)
        self.assertFalse(w.sessao.tem_permissao("usuarios.visualizar"))
        self.assertEqual(list(w.opcoes), ["hotel"])
        w.abrir("restaurante")
        self.assertIsNone(w.janela)
        w.abrir("hotel")
        janela = w.janela
        for pagina in ("inicio", "produtos", "movimentos", "saidas", "gerencial"):
            janela.exibir(pagina)
            tela = janela.cache[pagina][1]
            esperar(lambda: tela.tarefa is None)
            self.assertGreater(tela.tabela.model().rowCount(), 0)
            for largura in (820, 1366):
                janela.showNormal()
                janela.resize(largura, 650)
                app.processEvents()
                self.assertGreater(tela.tabela.viewport().height(), 70)
        with patch("apresentacao.consulta.previa") as previa:
            tela.imprimir.click()
            esperar(lambda: tela.impressao is None)
            previa.assert_called_once()
            self.assertIn("Hotel Lorde Camburi", previa.call_args.args[1])
        w.close()
        self.assertEqual(antes, resumo())

    def laboratorio_escrita(self):
        from apresentacao.operacoes import sinteticas
        arquivos, _ = self.enterContext(sinteticas(10, senha="somente-teste"))
        sessao = Sessao()
        sessao.iniciar(dict(id=1, usuario="laboratorio", nome="Lab", perfil="admin", estabelecimento="geral"))
        return arquivos, sessao

    def test_cadastro(self):
        from apresentacao.cadastro import Produto, Ajuste
        from unittest.mock import patch
        bases, s = self.laboratorio_escrita()
        for k in bases:
            s.selecionar_estabelecimento(k)
            ctx = bases, s, k
            d = Produto(None, ctx)
            d.enviar()
            self.assertIn("Selecione", d.aviso.text())
            self.assertIsNone(d.tarefa)
            d.campos["destinacao"].setCurrentText("Uso e Consumo")
            for campo, v in dict(codigo="X", nome=k, unidade="UN", qtd="2", fator="12", valor="36").items():
                d.campos[campo].setText(v)
            d.enviar()
            d.enviar()
            esperar(lambda: d.tarefa is None)
            self.assertTrue(d.result(), d.aviso.text())
            def obter(db):
                return dict(db.servico_produtos.posicao(11))
            r = bases.executar(s, k, obter)
            self.assertEqual((r["estoque"],r["valor_unitario"],r["nome"]), (24,3,k))
            a = Ajuste(None, ctx, r)
            a.campos["novo"].setText("22")
            with patch("apresentacao.cadastro.confirmar", return_value=True):
                a.enviar()
            esperar(lambda: a.tarefa is None)
            self.assertEqual(bases.executar(s,k,obter)["estoque"], 22)
            self.assertGreater(bases.executar(s,k,lambda db: db.sync_tracker.status().pending_count),0)
            d.deleteLater()
            a.deleteLater()
            from PySide6.QtCore import QEvent
            app.sendPostedEvents(None, QEvent.DeferredDelete)

    def test_entrada_qt(self):
        from apresentacao.notas import Nota, Item, Importar, Detalhes, CNPJ
        from dados import entradas
        from unittest.mock import patch
        from PySide6.QtWidgets import QWidget
        bases, s = self.laboratorio_escrita()
        pai = QWidget()
        self.addCleanup(pai.deleteLater)
        for k in bases:
            s.selecionar_estabelecimento(k)
            ctx = bases, s, k
            d = Nota(pai, ctx)
            d.campos["numero"].setText("100")
            d.enviar()
            esperar(lambda: d.tarefa is None)
            self.assertTrue(d.result(), d.aviso.text())
            ficha = Detalhes(pai, ctx, d.nid)
            esperar(lambda: ficha.tarefa is None)
            it = Item(pai,ctx,d.nid,ficha.produtos)
            for key,val in dict(qtd="2",fator="3",valor_total="18",cod_forn="TESTE").items():
                it.campos[key].setText(val)
            it.campos["produto_id"].setCurrentIndex(1)
            it.enviar()
            esperar(lambda: it.tarefa is None)
            self.assertTrue(it.result(),it.aviso.text())
            self.assertEqual(bases.executar(s,k,entradas.itens,d.nid)[0]["qtd_estoque"],6)
            chave = "1"*44
            xml = f'<NFe><infNFe Id="NFe{chave}"><ide><nNF>101</nNF></ide><dest><CNPJ>{CNPJ[k.capitalize()]}</CNPJ></dest><det><prod><cProd>A</cProd><qCom>2</qCom><vProd>15</vProd></prod></det></infNFe></NFe>'
            for duplicada in (False, True):
                imp = Importar(pai,ctx,None,lambda _: xml.encode())
                imp.campos["chave"].setText(chave)
                with patch("apresentacao.notas.confirmar",return_value=True):
                    imp.enviar()
                    esperar(lambda: imp.tarefa is None)
                self.assertEqual(bool(imp.result()),not duplicada,imp.aviso.text())
                if duplicada:
                    self.assertIn("importada",imp.aviso.text())
            self.assertEqual(len(bases.executar(s,k,entradas.existente,chave)),1)

    def test_saida_qt(self):
        from apresentacao.saidas import Cabecalho, Retirada
        from dados import saidas
        from unittest.mock import patch
        from PySide6.QtWidgets import QWidget
        bases,s = self.laboratorio_escrita()
        pai = QWidget()
        self.addCleanup(pai.deleteLater)
        for k in bases:
            s.selecionar_estabelecimento(k)
            ctx = bases,s,k
            d = Cabecalho(pai,ctx)
            self.assertEqual(d.valores()["tipo"], "uso e consumo")
            d.campos["responsavel"].setText("Lab")
            d.enviar()
            esperar(lambda: d.tarefa is None)
            self.assertTrue(d.result(),d.aviso.text())
            it = Retirada(pai,ctx,d.sid)
            esperar(lambda: it.tarefa is None)
            it.grade.selectRow(0)
            it.campos["qtd"].setText("81")
            it.enviar()
            esperar(lambda: it.tarefa is None)
            self.assertIn("insuficiente",it.aviso.text())
            it.qtd = 2
            with patch("apresentacao.saidas.confirmar",return_value=False) as recusar:
                it.gravar(999)
                esperar(lambda: it.tarefa is None)
                recusar.assert_called_once()
                self.assertTrue(bases.executar(s,k,saidas.vazia,d.sid))
            with patch("apresentacao.saidas.confirmar",return_value=True) as confirmar:
                it.gravar(999)
                esperar(lambda: it.tarefa is None)
                confirmar.assert_called_once()
            self.assertTrue(it.result(),it.aviso.text())
            rows,total = bases.executar(s,k,saidas.detalhes,d.sid)
            self.assertEqual(len(rows),1)
            self.assertEqual(total,2*it.custo)
            bases.executar(s,k,saidas.excluir_item,d.sid,rows[0]["id"])
            self.assertTrue(bases.executar(s,k,saidas.vazia,d.sid))
            bases.executar(s,k,saidas.excluir,d.sid)

    def test_usuarios_qt(self):
        from apresentacao.usuarios import Usuarios, Credenciais
        from dados.usuarios import servico
        bases,s = self.laboratorio_escrita()
        ctx = bases,s,None
        u = Usuarios(None,ctx)
        self.addCleanup(u.deleteLater)
        esperar(lambda: u.tarefa is None)
        self.assertEqual(u.tabela.model().rowCount(),1)
        with self.assertRaises(ValueError):
            bases.executar(s,None,servico.definir_ativo,1,False)
        for k in bases:
            s.selecionar_estabelecimento(k)
            d = Credenciais(u,ctx)
            self.assertEqual(d.campos["destino"].count(),1)
            for key, v in dict(nome="Teste",usuario=k,senha="senhateste",senha2="senhateste").items():
                d.campos[key].setText(v)
            d.enviar()
            esperar(lambda: d.tarefa is None)
            self.assertTrue(d.result(),d.aviso.text())
            rows = bases.executar(s,None,servico.listar)
            self.assertEqual(len(rows),1)
            self.assertEqual(rows[0]["estabelecimento"],k)
            uid = rows[0]["id"]
            bases.executar(s,None,servico.redefinir_senha,uid,"novasenha")
            self.assertIsNone(servico.autenticar(k,"senhateste"))
            self.assertIsNotNone(servico.autenticar(k,"novasenha"))
            bases.executar(s,None,servico.definir_ativo,uid,False)
            self.assertIsNone(servico.autenticar(k,"novasenha"))
            bases.executar(s,None,servico.definir_ativo,uid,True)

    def test_indicador(self):
        from dados import saidas
        from apresentacao.fila import consultar, descricao
        bases,s = self.laboratorio_escrita()
        s.selecionar_estabelecimento("hotel")
        w = Janela(bases,s)
        self.addCleanup(w.close)
        esperar(lambda: w.fila.tarefa is None)
        bases.executar(s,"hotel",saidas.salvar,"Teste","venda")
        w.alterou()
        esperar(lambda: w.fila.tarefa is None)
        self.assertIn("pendente",w.fila.text())
        def falhar(db):
            db.sync_tracker.mark_failed("Offline",60)
        bases.executar(s,"hotel",falhar)
        w.fila.atualizar(bases["hotel"])
        w.trocar("restaurante")
        esperar(lambda: w.fila.tarefa is None)
        self.assertIn("local",w.fila.text())
        w.trocar("hotel")
        esperar(lambda: w.fila.tarefa is None)
        self.assertIn("Falha",w.fila.text())
        st, conflitos = consultar(None,None,bases["hotel"],True)
        self.assertEqual((st.pending_count, st.retry_count),(1,1))
        self.assertIn("Offline",descricao(st,conflitos))
        self.assertIsNotNone(st.next_retry_at)

    def test_cache_escrita(self):
        from dados import saidas
        bases, s = self.laboratorio_escrita()
        s.selecionar_estabelecimento("hotel")
        w = Janela(bases, s)
        self.addCleanup(w.close)
        w.exibir("saidas")
        lista = w.cache["saidas"][1]
        esperar(lambda: not lista.tarefa and not w.home.tarefa)
        n = len(lista.modelo.rows)
        w.exibir("produtos")
        produtos = w.cache["produtos"][1]
        esperar(lambda: not produtos.tarefa)
        produtos.busca.setText("teste")
        w.exibir("notas")
        esperar(lambda: not w.cache["notas"][1].tarefa)
        bases.executar(s, "hotel", saidas.salvar, "Teste", "venda")
        w.alterou()
        self.assertFalse(lista.modelo.rows)
        w.exibir("saidas")
        esperar(lambda: not lista.tarefa)
        self.assertEqual(len(lista.modelo.rows), n+1)
        w.exibir("produtos")
        esperar(lambda: not produtos.tarefa)
        self.assertEqual(produtos.busca.text(), "teste")
        self.assertIs(produtos, w.cache["produtos"][1])
        w.trocar("restaurante")
        self.assertFalse(w.invalidas)
        self.assertIsNot(produtos, w.cache["produtos"][1])

    def test_local_persistencia_e_demonstracao(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from unittest.mock import patch
        from hashlib import sha256
        from apresentacao.__main__ import local
        from apresentacao.operacoes import sinteticas
        from apresentacao.cadastro import Produto
        from dados.usuarios import servico

        raiz = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, PROJ_ESTOQUE_DATA_DIR=str(raiz)))
        with local() as (bases, usuarios):
            self.assertFalse(servico.existem_usuarios())
            servico.criar_usuario_admin("admin", "Teste", "apenas-local")
            s = Sessao()
            s.iniciar(servico.autenticar("admin", "apenas-local"))
            pai = Janela(bases, s)
            try:
                for k in bases:
                    pai.trocar(k)
                    d = Produto(pai, pai.contexto())
                    for chave, v in dict(codigo="A",nome=k,unidade="UN",qtd="2",valor="10").items():
                        d.campos[chave].setText(v)
                    d.campos["destinacao"].setCurrentText("Uso e Consumo")
                    d.enviar()
                    esperar(lambda: not d.tarefa)
                    self.assertTrue(d.result(), d.aviso.text())
                    d.deleteLater()
            finally:
                pai.close()
        self.assertFalse(bases.ativa)
        def hashes():
            return [sha256(f.read_bytes()).digest() for f in (usuarios, *bases.values())]
        antes = hashes()
        with sinteticas(5, senha="teste-demo") as (demo, outros):
            self.assertNotEqual(outros, usuarios)
            self.assertIsNone(servico.autenticar("admin","apenas-local"))
            self.assertTrue(all(not p.is_relative_to(raiz) for p in demo.values()))
        self.assertEqual(hashes(), antes)
        with local() as (reabertas, _):
            self.assertIsNone(servico.autenticar("laboratorio", "teste-demo"))
            s.iniciar(servico.autenticar("admin", "apenas-local"))
            for k in reabertas:
                s.selecionar_estabelecimento(k)
                registro = reabertas.executar(s, k, lambda db: dict(db.servico_produtos.posicao(1)))
                self.assertEqual((registro["nome"],registro["estoque"]),(k,2))
                self.assertGreater(reabertas.executar(s,k,lambda db: db.sync_tracker.status().pending_count),0)

    def test_login(self):
        from apresentacao.acesso import Acesso
        from apresentacao.operacoes import sinteticas
        w = Acesso(*self.enterContext(sinteticas(senha="somente-teste")))
        self.addCleanup(w.close)
        w.show()
        w.usuario.setText("laboratorio")
        for senha, valido in (("errada", False), ("somente-teste", True)):
            w.senha.setText(senha)
            w.enviar.click()
            esperar(lambda: w.tarefa is None)
            self.assertEqual(w.sessao.esta_logado(), valido)
        self.assertEqual(set(w.opcoes), set(self.db))
        w.opcoes["restaurante"].click()
        self.assertEqual(w.sessao.estabelecimento_atual, "restaurante")
        w.janela.close()
        self.assertIsNone(w.sessao.estabelecimento_atual)
        w.sair.click()
        self.assertFalse(w.sessao.esta_logado())
        w.abrir("hotel")
        self.assertIsNone(w.janela)

    def test_fundacao(self):
        s = Sessao()
        s.iniciar(dict(id=1, nome="Lab", usuario="lab", perfil="operador", estabelecimento="ambos"))
        w = Janela(self.db, s)
        self.addCleanup(w.close)
        w.show()
        w.activateWindow()
        self.assertTrue(QTest.qWaitForWindowExposed(w))
        esperar(lambda: w.isActiveWindow() and w.focusWidget() is not None)
        app.processEvents()
        esperar(lambda: w.home.tarefa is None)
        self.assertEqual(w.home.valores[0].text(), "100")
        self.assertEqual(w.home.valores[1].text(), "20")
        self.assertEqual(w.home.tabela.model().rowCount(), 10)
        self.assertIsNone(w.relatorio)
        QTest.keyClick(w.focusWidget(), Qt.Key_2, Qt.ControlModifier)
        self.assertIsNotNone(w.relatorio)
        esperar(lambda: w.relatorio and w.relatorio.completo)
        inicial = w.relatorio
        self.assertEqual(w.paginas.currentIndex(), 1)
        for largura in (740, 1200, 900):
            w.resize(largura, 600)
            app.processEvents()
            self.assertTrue(w.troca.isVisible())
            self.assertTrue(w.gerencial.isVisible())
            self.assertGreater(w.relatorio.tabela.viewport().height(), 60)
        for _ in range(10):
            w.inicio.click()
            self.assertEqual(w.paginas.currentIndex(), 0)
            w.gerencial.click()
            self.assertIs(inicial, w.relatorio)
        w.troca.click()
        esperar(lambda: w.relatorio.completo)
        self.assertTrue(all(r["nome"].startswith("Restaurante") for r in w.relatorio.modelo.rows))
        self.assertEqual(w.sessao.estabelecimento_atual, "restaurante")
        for i in range(6):
            w.troca.click()
        esperar(lambda: w.relatorio.completo)
        self.assertIn("Restaurante", w.relatorio.modelo.rows[0]["nome"])
        w.close()
        self.assertFalse(w.sessao.esta_logado())

    def test_sessao_limitada(self):
        s = Sessao()
        s.iniciar(dict(id=2, nome="Lab", usuario="lab", perfil="operador", estabelecimento="hotel"))
        w = Janela(self.db, s)
        self.addCleanup(w.close)
        self.assertEqual(len(w.opcoes), 1)
        self.assertEqual(w.chave, "hotel")
        w.trocar("restaurante")
        self.assertEqual(w.chave, "hotel")
        w.abrir()
        w.close()
        self.assertFalse(s.esta_logado())

    def test_agenda_qt(self):
        agenda = AgendaQt()
        chamadas = []
        timer = agenda.call_later_ms(1, lambda: chamadas.append("cancelado"))
        agenda.cancel(timer)
        agenda.call_later_ms(10, lambda: chamadas.append("ok"))
        esperar(lambda: bool(chamadas))
        self.assertEqual(chamadas, ["ok"])

    def test_consultas_simultaneas(self):
        paginas = [Gerencial(path, chave) for chave, path in self.db.items()]
        for w in paginas:
            self.addCleanup(w.close)
        esperar(lambda: all(w.tarefa is None for w in paginas))
        for w in paginas:
            self.assertTrue(w.completo, w.estado.text())
            self.assertTrue(all(item["nome"].lower().startswith(w.nome) for item in w.base))
            self.assertEqual(len(w.base), 100)
            self.assertEqual(w.modelo.rows, w.base)
            with closing(leitura(w.caminho)) as con:
                self.assertEqual(con.execute("PRAGMA query_only").fetchone()[0], 1)
                self.assertEqual(con.execute("PRAGMA integrity_check").fetchone()[0], "ok")
