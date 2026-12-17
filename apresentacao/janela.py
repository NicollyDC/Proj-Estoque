"""Navegação restrita ao contexto selecionado."""
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QShortcut
from PySide6.QtWidgets import (QWidget, QLabel, QVBoxLayout, QHBoxLayout, QMainWindow,
    QStackedWidget, QScrollArea, QFrame)
from .gerencial import Gerencial
from .painel import Painel
from .fila import Indicador
from .operacoes import BasesLocais
from . import cadastro
from .produtos import Produtos
from .relatorios import Movimentos, Saidas
from .tema import botao, titulo, legenda, cartao


def rolagem(w):
    scroll = QScrollArea()
    scroll.setFrameShape(QFrame.NoFrame)
    scroll.setWidgetResizable(True)
    scroll.setWidget(w)
    return scroll


class Janela(QMainWindow):
    voltar = Signal()
    usuarios = Signal()

    def __init__(self, arquivos, sessao, painel=False):
        super().__init__()
        self.painel = painel
        self.arquivos = arquivos
        self.escrita = isinstance(arquivos, BasesLocais)
        self.sessao = sessao
        self.cache = {}
        self.botoes = {}
        self.resize(1440, 900)
        centro = QWidget()
        self.setCentralWidget(centro)
        layout = QHBoxLayout(centro)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        lateral = QWidget()
        lateral.setObjectName("lateral")
        self.barra = rolagem(lateral)
        layout.addWidget(self.barra)
        menu = QVBoxLayout(lateral)
        menu.setSpacing(4)
        menu.setContentsMargins(12, 20, 12, 12)
        self.marca = QLabel()
        menu.addWidget(self.marca)
        menu.addSpacing(18)
        menu.addWidget(QLabel("  NAVEGAÇÃO"))
        for chave, nome in (("inicio","⌂   Visão geral"),("notas","▤   Notas"),("produtos","▦   Produtos"),
                            ("saidas","↗   Controle de Saídas"),("relatorios","▣   Relatórios  ▾"),
                            ("gerencial","      Relatório Gerencial"),("movimentos","      Compras e Saídas")):
            b = botao(nome, lambda _, k=chave: self.exibir(k))
            b.setCheckable(True)
            self.botoes[chave] = b
            menu.addWidget(b)
            if chave == "notas" and not self.escrita:
                b.setEnabled(False)
                b.setToolTip("Indisponível em consulta")
        self.inicio = self.botoes["inicio"]
        self.gerencial = self.botoes["gerencial"]
        if painel and sessao.tem_permissao("usuarios.visualizar"):
            menu.addSpacing(12)
            menu.addWidget(QLabel("  ADMINISTRAÇÃO"))
            menu.addWidget(botao("♟   Usuários", lambda: self.usuarios.emit()))
        menu.addStretch()
        menu.addWidget(QLabel(sessao.nome, textFormat=Qt.PlainText))
        menu.addWidget(legenda(sessao.rotulo_perfil()))
        self.fila = Indicador()
        menu.addWidget(self.fila)
        self.opcoes = [k for k in arquivos if sessao.tem_acesso_estabelecimento(k)]
        if not self.opcoes:
            raise ValueError("Sessão sem estabelecimento autorizado.")
        self.troca = botao("", self.alternar)
        self.troca.setVisible(len(self.opcoes)>1)
        menu.addWidget(self.troca)
        menu.addWidget(botao("↩   Voltar ao painel", self.close))
        self.paginas = QStackedWidget()
        layout.addWidget(self.paginas, 1)
        self.trocar(sessao.estabelecimento_atual or self.opcoes[0])
        QShortcut("Ctrl+1", self, activated=self.mostrar_inicio)
        QShortcut("Ctrl+2", self, activated=self.abrir)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.barra.setFixedWidth(224 if self.width() >= 1080 else 196)

    def alternar(self):
        self.trocar(self.outra)

    def trocar(self, chave):
        if chave not in self.opcoes or not self.sessao.selecionar_estabelecimento(chave):
            return
        pagina = getattr(self, "atual", "inicio")
        self.descartar()
        self.chave = chave
        self.invalidas = set()
        self.fila.atualizar(self.arquivos[chave])
        self.outra = "hotel" if chave == "restaurante" else "restaurante"
        self.troca.setText("⇄   Abrir " + self.outra.capitalize())
        self.marca.setText("<table><tr><td bgcolor='#2563EB'> ▦ </td><td> <b>Estoque</b><br> " + chave.capitalize() + "</td></tr></table>")
        self.setWindowTitle("Estoque — " + chave.capitalize() + (" — Laboratório temporário" if getattr(self.arquivos, "demonstracao", False) else ""))
        self.mostrar_inicio()
        if pagina != "inicio":
            self.exibir(pagina)

    def relatorios(self):
        pagina = QWidget()
        pagina.setObjectName("pagina")
        layout = QVBoxLayout(pagina)
        layout.addSpacing(60)
        layout.addWidget(titulo("Relatórios"), alignment=Qt.AlignHCenter)
        layout.addWidget(QLabel("Selecione o relatório que deseja consultar."), alignment=Qt.AlignHCenter)
        for chave, texto in (("gerencial","Consulte os indicadores e a posição dos produtos."),
                             ("movimentos","Compare as compras com as saídas registradas no estoque.")):
            layout.addSpacing(26)
            card, coluna = cartao(24)
            card.setFixedSize(530, 150)
            b = self.botoes[chave]
            abrir = botao(b.text().strip(), b.click)
            abrir.setObjectName("destino")
            abrir.setEnabled(b.isEnabled())
            coluna.addWidget(abrir)
            coluna.addWidget(legenda(texto))
            layout.addWidget(card, alignment=Qt.AlignHCenter)
        layout.addStretch()
        return pagina

    def contexto(self):
        return self.arquivos, self.sessao, self.chave

    def alterou(self):
        self.fila.atualizar(self.arquivos[self.chave])
        for chave, (area, w) in list(self.cache.items()):
            if chave == self.atual:
                w.atualizar()
            elif chave == "inicio":
                self.invalidas.add(chave)
            elif chave == "relatorios":
                continue
            elif chave in ("produtos", "gerencial", "saidas", "notas") and w.tarefa is None and not getattr(w, "impressao", None):
                # Preserva filtros e controles, nunca o resultado anterior à escrita.
                self.invalidas.add(chave)
                if chave == "gerencial":
                    w.completo = False
                    w.contagem.setText("Produtos")
                    w.imprimir.setEnabled(False)
                if chave in ("produtos", "gerencial"):
                    w.base = []
                w.modelo.substituir([])
            else:
                self.invalidas.discard(chave)
                if hasattr(w, "encerrar"):
                    w.encerrar()
                self.paginas.removeWidget(area)
                area.deleteLater()
                del self.cache[chave]
                if chave == "gerencial":
                    self.relatorio = None

    def criar(self, chave):
        caminho = self.arquivos[self.chave]
        if chave == "inicio":
            self.home = Painel(caminho, self.botoes["produtos"].click)
            return self.home
        if chave == "relatorios":
            return self.relatorios()
        if chave == "gerencial":
            self.relatorio = Gerencial(caminho, "Hotel Lorde Camburi" if self.chave == "hotel" else "Restaurante")
            return self.relatorio
        if chave == "notas" and self.escrita:
            from .notas import Notas
            return Notas(self.contexto(), self.alterou)
        if chave == "produtos":
            pagina = Produtos(caminho, self.chave.capitalize())
            if self.escrita:
                cadastro.habilitar(pagina, self.contexto(), self.alterou)
            return pagina
        if chave == "saidas" and self.escrita:
            from .saidas import Controle
            return Controle(self.contexto(), self.alterou)
        if chave in ("movimentos", "saidas"):
            classe = Movimentos if chave == "movimentos" else Saidas
            return classe(caminho, self.chave.capitalize())
        raise KeyError(chave)

    def exibir(self, chave):
        if self.sessao.estabelecimento_atual != self.chave or not self.sessao.tem_acesso_estabelecimento(self.chave):
            self.close()
            return
        if not self.botoes[chave].isEnabled():
            return
        if chave not in self.cache:
            w = self.criar(chave)
            largura = {"inicio": 910, "movimentos": 790, "saidas": 740}.get(chave, 690)
            w.setMinimumSize(largura, max(560, w.minimumSizeHint().height()))
            area = rolagem(w)
            self.paginas.addWidget(area)
            self.cache[chave] = (area, w)
        elif chave in self.invalidas:
            self.invalidas.remove(chave)
            w = self.cache[chave][1]
            if chave == "gerencial":
                w.carregar()
            else:
                w.atualizar()
        elif chave == "inicio" and self.atual != chave and not getattr(self.arquivos, "demonstracao", False):
            self.home.atualizar()
        self.atual = chave
        self.paginas.setCurrentWidget(self.cache[chave][0])
        for k, b in self.botoes.items():
            b.setChecked(k == chave)
            if k in ("gerencial","movimentos"):
                b.setVisible(chave in ("relatorios","gerencial","movimentos"))
        if chave == "gerencial":
            self.relatorio.tabela.setFocus()

    def mostrar_inicio(self):
        self.exibir("inicio")

    def abrir(self):
        self.exibir("gerencial")

    def descartar(self):
        self.fila.encerrar()
        for area, w in self.cache.values():
            if hasattr(w, "encerrar"):
                w.encerrar()
            self.paginas.removeWidget(area)
            area.deleteLater()
        self.cache.clear()
        self.home = self.relatorio = None

    def encerrar(self):
        self.descartar()
        if self.painel:
            self.sessao.estabelecimento_atual = None
            self.voltar.emit()
        else:
            self.sessao.encerrar()

    def closeEvent(self, evento):
        self.encerrar()
        super().closeEvent(evento)
