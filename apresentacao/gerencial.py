"""Relatório Gerencial em modo de leitura."""
from contextlib import closing

from PySide6.QtCore import Qt, Slot, QTimer
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QGridLayout, QHBoxLayout, QComboBox,
    QCheckBox, QLineEdit, QLabel, QHeaderView, QAbstractItemView, QMessageBox)

from relatorios.gerencial import (DESTINACOES, ORDENACOES, primeira_pagina, obter_dados_relatorio,
                                 resumir_dados, filtrar_dados_relatorio)
from relatorios.impressao import gerar_html_relatorio_gerencial, valor_ou_indisponivel, valores_tabela
from .cenario import leitura
from .tarefas import Tarefa
from .tema import titulo, botao
from .tabelas import Modelo, Tabela, Paginador


def consultar(cancelada, parcial, caminho):
    with closing(leitura(caminho)) as con:
        con.set_progress_handler(cancelada, 5000)
        inicio = primeira_pagina(con)
        if cancelada():
            return None
        parcial(inicio)
        return obter_dados_relatorio(con)


COLUNAS = (("codigo","Código"), ("nome","Produto"), ("fornecedor","Fornecedor"),
           ("quantidade","Qtd. est."), ("investimento","Investimento"), ("preco","Vlr. venda"),
           ("lucro","Lucro estimado"), ("ultimo_preco","Último preço"), ("custo_medio","Custo médio"))


class Gerencial(QWidget):
    def __init__(self, caminho, nome):
        super().__init__()
        self.caminho, self.nome = caminho, nome
        self.base = []
        self.impressao = None
        self.tarefa = None
        self.completo = False
        self.fechando = False
        self.setWindowTitle("Gerencial · " + nome + " · Somente local")
        self.resize(1240, 740)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(12)
        topo = QHBoxLayout()
        layout.addLayout(topo)
        self.setObjectName("pagina")
        topo.addWidget(titulo("Relatório Gerencial"))
        topo.addStretch()
        self.atualizar = botao("&Atualizar", self.carregar)
        topo.addWidget(self.atualizar)
        topo.addWidget(botao("? Ajuda", lambda: QMessageBox.information(self, "Relatório Gerencial",
            "Venda e lucro são estimativas. A impressão inclui todas as páginas filtradas.")))
        corpo = QHBoxLayout()
        layout.addLayout(corpo, 1)
        layout = QVBoxLayout()
        corpo.addLayout(layout, 1)
        layout.addWidget(QLabel("Produtos"))
        lateral = QVBoxLayout()
        corpo.addLayout(lateral)
        self.contagem = QLabel("Produtos")
        self.contagem.setObjectName("contagem")
        lateral.addWidget(self.contagem)
        self.indicadores = QLabel()
        self.indicadores.setObjectName("indicadores")
        self.indicadores.setWordWrap(True)
        lateral.addWidget(self.indicadores)
        lateral.addWidget(QLabel("Filtros"))
        self.campos = QWidget()
        self.campos.setObjectName("filtros")
        self.campos.setFixedWidth(218)
        grade = QGridLayout(self.campos)
        grade.setVerticalSpacing(3)
        lateral.addWidget(self.campos)
        self.busca = QLineEdit()
        self.busca.setClearButtonEnabled(True)
        self.busca.setPlaceholderText("Buscar por nome")
        self.fornecedor, self.destino, self.situacao, self.ordem = [QComboBox() for _ in range(4)]
        self.destino.addItems(["Todas", *DESTINACOES])
        self.situacao.addItems(["Todos", "Com estoque", "Estoque baixo ou zerado"])
        self.ordem.addItems(list(ORDENACOES))
        self.espera = QTimer(self, singleShot=True, interval=160)
        self.espera.timeout.connect(self.filtrar)
        self.busca.textChanged.connect(lambda: self.espera.start())
        for i, (nome_campo, campo) in enumerate(zip(
                ("Produto", "Fornecedor", "Destinação", "Situação", "Ordenar por"),
                (self.busca, self.fornecedor, self.destino, self.situacao, self.ordem))):
            campo.setAccessibleName(nome_campo)
            rotulo = QLabel(nome_campo)
            rotulo.setBuddy(campo)
            linha, coluna = divmod(i, 1)
            grade.addWidget(rotulo, linha*2, coluna)
            grade.addWidget(campo, linha*2+1, coluna)
            campo.setMinimumWidth(75)
            if isinstance(campo, QComboBox):
                campo.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
                campo.currentIndexChanged.connect(self.filtrar)
        self.tecnico = QCheckBox("Mostrar dados técnicos")
        grade.addWidget(self.tecnico, 10, 0)
        self.tecnico.toggled.connect(self.colunas)
        self.tabela = Tabela()
        self.tabela.setAccessibleName("Estoque por produto")
        self.modelo = Modelo(self, COLUNAS, valores_tabela, range(3, len(COLUNAS)))
        self.estado = QLabel()
        self.estado.setWordWrap(True)
        self.estado.setTextFormat(Qt.PlainText)
        self.barra = Paginador(self.tabela, self.modelo, self.estado)
        self.tabela.setShowGrid(False)
        self.tabela.setAlternatingRowColors(False)
        self.tabela.setWordWrap(False)
        self.tabela.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tabela.setSelectionMode(QAbstractItemView.SingleSelection)
        self.tabela.verticalHeader().hide()
        self.tabela.verticalHeader().setDefaultSectionSize(34)
        self.tabela.setHorizontalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.tabela.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        for i, largura in enumerate((92,180,208,110,142,128,144,130,124)):
            self.tabela.setColumnWidth(i, largura)
        self.tabela.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.tabela.horizontalHeader().setMinimumSectionSize(110)
        self.colunas(False)
        layout.addWidget(self.tabela, 1)
        layout.addLayout(self.barra)
        self.versao = QComboBox()
        self.versao.setAccessibleName("Versão para impressão")
        self.versao.addItems(["Resumido", "Detalhado"])
        lateral.addWidget(self.versao)
        self.imprimir = botao("&Imprimir relatório", self.abrir_html, principal=True)
        lateral.addWidget(self.imprimir)
        lateral.addStretch()
        QShortcut(QKeySequence.Find, self, activated=self.busca.setFocus)
        QShortcut(QKeySequence.Refresh, self, activated=self.atualizar.click)
        QShortcut(QKeySequence.Print, self, activated=self.imprimir.click)
        self.carregar()

    def colunas(self, mostrar):
        for i in (0, 7, 8):
            self.tabela.setColumnHidden(i, not mostrar)

    @Slot()
    def carregar(self):
        if self.tarefa is not None or self.fechando:
            return
        self.completo = False
        self.espera.stop()
        self.campos.setEnabled(False)
        self.imprimir.setEnabled(False)
        self.atualizar.setEnabled(False)
        self.indicadores.setText("Calculando indicadores…")
        self.estado.setText("Carregando " + self.nome + "…")
        self.modelo.substituir([])
        self.tarefa = Tarefa(self, consultar, self.caminho)
        self.tarefa.parcial.connect(self.previa)
        self.tarefa.pronto.connect(self.receber)
        self.tarefa.falha.connect(self.erro)
        self.tarefa.finished.connect(self.finalizar)
        self.tarefa.start()

    @Slot(object)
    def previa(self, rows):
        if not self.fechando and self.filtros() == ("", "Todas", "Todos", "Todos", "Nome"):
            self.modelo.substituir(rows)
            self.estado.setText("Primeiras linhas disponíveis. Calculando totais…")

    @Slot(object)
    def receber(self, rows):
        if self.fechando:
            return
        self.base = rows
        anterior = self.fornecedor.currentText()
        self.fornecedor.clear()
        self.fornecedor.addItems(["Todos", *sorted({f for r in rows for f in r["fornecedores"]}, key=str.casefold)])
        self.fornecedor.setCurrentText(anterior)
        self.completo = True
        self.campos.setEnabled(True)
        self.filtrar()

    @Slot(str)
    def erro(self, mensagem):
        self.modelo.substituir([])
        self.indicadores.setText("Dados indisponíveis")
        self.estado.setText("Falha na leitura. Tente atualizar. " + mensagem)

    @Slot()
    def finalizar(self):
        self.tarefa.deleteLater()
        self.tarefa = None
        self.atualizar.setEnabled(True)

    def filtros(self):
        return (self.busca.text(), self.destino.currentText(), self.fornecedor.currentText() or "Todos",
                self.situacao.currentText(), self.ordem.currentText())

    @Slot()
    def filtrar(self):
        if not self.completo:
            return
        self.espera.stop()
        filtros = self.filtros()
        rows = (self.base if filtros == ("", "Todas", "Todos", "Todos", "Nome")
                else filtrar_dados_relatorio(self.base, *filtros))
        resumo = resumir_dados(rows)
        self.modelo.substituir(rows)
        self.contagem.setText(f"Produtos<h2>{len(rows)}</h2>")
        self.indicadores.setText("Valor investido<h2>" + valor_ou_indisponivel(resumo["valor_total"]) + "</h2>")
        self.estado.setText(self.nome if rows else "Nenhum produto corresponde aos filtros.")
        self.imprimir.setEnabled(bool(rows) and self.impressao is None)

    def parametros_html(self):
        nome, destino, fornecedor, situacao, ordem = self.filtros()
        texto = (f"Busca: {nome or 'todas'}; destinação: {destino}; "
                 f"fornecedor: {fornecedor}; estoque: {situacao}; ordenação: {ordem}")
        return self.modelo.rows, self.nome, texto, bool(self.versao.currentIndex())

    def html(self):
        return gerar_html_relatorio_gerencial(*self.parametros_html())

    def abrir_html(self):
        self.filtrar()
        if not self.completo or not self.modelo.rows:
            return
        if self.impressao:
            return
        self.imprimir.setEnabled(False)
        self.imprimir.setText("Gerando…")
        self.impressao = Tarefa(self, lambda cancelar, parcial, *args: gerar_html_relatorio_gerencial(*args),
                                *self.parametros_html())
        self.impressao.pronto.connect(self.mostrar_documento)
        self.impressao.falha.connect(self.estado.setText)
        self.impressao.finished.connect(self.fim_impressao)
        self.impressao.start()

    @Slot(object)
    def mostrar_documento(self, documento):
        if not self.fechando:
            from .consulta import previa
            previa(self, documento, "Relatório Gerencial")

    @Slot()
    def fim_impressao(self):
        self.impressao.deleteLater()
        self.impressao = None
        self.imprimir.setText("&Imprimir relatório")
        self.imprimir.setEnabled(self.completo and bool(self.modelo.rows))

    def encerrar(self):
        self.fechando = True
        if self.impressao:
            self.impressao.encerrar()
        if self.tarefa:
            self.tarefa.encerrar()

    def closeEvent(self, evento):
        self.encerrar()
        super().closeEvent(evento)
