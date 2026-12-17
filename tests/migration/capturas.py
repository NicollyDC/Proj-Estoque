"""Capturas exclusivas da janela alvo no laboratório isolado."""
from contextlib import contextmanager
from unittest.mock import patch
import shutil


@contextmanager
def bases(lab):
    from apresentacao.cenario import laboratorio
    from dados.usuarios import database, servico
    with laboratorio(100) as arquivos:
        for chave, arquivo in arquivos.items():
            pasta = lab / chave
            pasta.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(arquivo, pasta / "estoque.db")
        database.inicializar(lab)
        try:
            servico.criar_usuario_admin("laboratorio", "Laboratório", "somente-teste")
        finally:
            database.fechar()
        yield


def migrada(lab):
    from teste_qt import esperar, app
    from apresentacao.acesso import Acesso

    def foto(w, nome, largura=1440, altura=900):
        w.showNormal()
        w.resize(largura, altura)
        app.processEvents()
        assert w.grab().save("migrada-" + nome + ".png")
        print(nome, w.size(), flush=True)

    with bases(lab):
        acesso = Acesso({k: lab / k / "estoque.db" for k in ("hotel", "restaurante")},
                        lab / "usuarios/usuarios.db")
        try:
            foto(acesso, "login", 650, 465)
            acesso.usuario.setText("laboratorio")
            acesso.senha.setText("somente-teste")
            acesso.enviar.click()
            esperar(lambda: acesso.sessao.esta_logado())
            foto(acesso, "painel", 1100, 740)
            acesso.opcoes["hotel"].click()
            w = acesso.janela
            for nome in ("hotel", "produtos", "relatorios", "gerencial", "movimentos", "restaurante"):
                if nome == "restaurante":
                    w.troca.click()
                    w.inicio.click()
                elif nome != "hotel":
                    w.botoes[nome].click()
                pagina = w.cache[w.atual][1]
                esperar(lambda: getattr(pagina, "tarefa", None) is None)
                assert not getattr(pagina, "estado", w.marca).text().startswith("Falha")
                foto(w, nome)
        finally:
            acesso.close()


def escrita(lab):
    from teste_qt import esperar, app
    from apresentacao.operacoes import sinteticas
    from apresentacao.acesso import Acesso
    from apresentacao.cadastro import Produto, Ajuste
    from apresentacao.notas import Detalhes, Item, Importar, Nota
    from apresentacao.saidas import Retirada, DetalhesSaida
    from apresentacao.usuarios import Usuarios, Credenciais

    def foto(w, nome):
        w.show()
        app.processEvents()
        esperar(lambda: getattr(w,"tarefa",None) is None)
        app.processEvents()
        assert w.grab().save("escrita-" + nome + ".png")
        print(nome, w.size(), flush=True)

    def dialogo(d, nome, valores=None):
        for chave, valor in (valores or {}).items():
            d.campos[chave].setText(valor)
        foto(d,nome)
        d.hide()
        d.deleteLater()

    with sinteticas(100, senha="somente-teste") as (bases, usuarios):
        a = Acesso(bases,usuarios)
        a.show()
        try:
            a.usuario.setText("laboratorio")
            a.senha.setText("somente-teste")
            a.enviar.click()
            esperar(lambda: a.tarefa is None)
            admin = (bases,a.sessao,None)
            dialogo(Usuarios(a,admin),"usuarios")
            dialogo(Credenciais(a,admin),"perfil")
            a.opcoes["hotel"].click()
            w = a.janela
            w.showNormal()
            w.resize(1440,900)
            ctx = w.contexto()
            for rota in ("produtos","notas","saidas"):
                w.botoes[rota].click()
                pagina = w.cache[rota][1]
                esperar(lambda: pagina.tarefa is None and w.fila.tarefa is None)
                assert pagina.tabela.model().rowCount()
                foto(w,rota)
                if rota=="produtos":
                    dialogo(Produto(w,ctx),"cadastro",dict(codigo="A101",nome="Água mineral",unidade="UN",
                                                            fator="12",qtd="2",valor="36,00"))
                    dialogo(Ajuste(w,ctx,pagina.base[0]),"ajuste")
                if rota=="notas":
                    dialogo(Nota(w,ctx),"nota")
                    nf = Detalhes(w,ctx,10)
                    foto(nf,"itens")
                    dialogo(Item(nf,ctx,10,nf.produtos,dict(nf.tabela.model().rows[0])),"item")
                    nf.hide()
                    nf.deleteLater()
                    dialogo(Importar(w,ctx,None),"nfe")
                if rota=="saidas":
                    dialogo(DetalhesSaida(w,ctx,10),"detalhes")
                    dialogo(Retirada(w,ctx,10),"retirada")
            w.alternar()
            esperar(lambda: w.cache["saidas"][1].tarefa is None and w.fila.tarefa is None)
            foto(w,"restaurante")
        finally:
            a.close()
