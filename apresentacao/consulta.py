from contextlib import closing
from tempfile import NamedTemporaryFile
from PySide6.QtCore import Qt, QUrl, Slot
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QWidget, QLabel, QVBoxLayout, QHeaderView
from .cenario import leitura
from .tarefas import Tarefa
from .tema import legenda, aviso_erro
from .tabelas import Modelo, Tabela


def imprimir(parent, documento):
    try:
        with NamedTemporaryFile(mode="w", encoding="utf8", suffix=".html", delete=False) as saida:
            saida.write(documento)
        if not QDesktopServices.openUrl(QUrl.fromLocalFile(saida.name)):
            aviso_erro(parent, "Não foi possível abrir o navegador.")
    except OSError:
        aviso_erro(parent, "Não foi possível gravar o relatório temporário.")


def executar(cancelada, parcial, caminho, consulta, args):
    with closing(leitura(caminho)) as con:
        con.set_progress_handler(cancelada, 2000)
        return consulta(lambda sql, params=(): con.execute(sql, params).fetchall(), *args)


class Consulta(QWidget):
    def __init__(self, caminho):
        super().__init__()
        self.caminho = caminho
        self.setObjectName("pagina")
        self.layout_principal = QVBoxLayout(self)
        self.layout_principal.setContentsMargins(19, 18, 19, 18)
        self.layout_principal.setSpacing(12)
        self.estado = legenda("")
        self.layout_principal.addWidget(self.estado)
        self.tarefa = self.pendente = None
        self.fechando = False

    def carregar(self, consulta, *args):
        if self.fechando:
            return
        if self.tarefa:
            self.pendente = (consulta, *args)
            return
        self.estado.setText("Carregando…")
        self.estado.show()
        self.tarefa = Tarefa(self, executar, self.caminho, consulta, args)
        self.tarefa.pronto.connect(self.receber)
        self.tarefa.falha.connect(self.falha)
        self.tarefa.finished.connect(self.finalizar)
        self.tarefa.start()

    @Slot(object)
    def receber(self, dados):
        if not self.fechando and not self.pendente:
            self.estado.hide()
            self.renderizar(dados)

    @Slot(str)
    def falha(self, erro):
        self.estado.setText("Falha na consulta. " + erro)

    @Slot()
    def finalizar(self):
        self.tarefa.deleteLater()
        self.tarefa = None
        if self.pendente:
            args, self.pendente = self.pendente, None
            self.carregar(*args)

    def encerrar(self):
        self.fechando = True
        if self.tarefa:
            self.tarefa.encerrar()


def grade(parent, nome, colunas, formatar, numeros=()):
    tabela = Tabela(parent)
    tabela.setAccessibleName(nome)
    tabela.setSelectionBehavior(Tabela.SelectRows)
    tabela.setSelectionMode(Tabela.SingleSelection)
    tabela.setShowGrid(False)
    tabela.setWordWrap(False)
    tabela.verticalHeader().hide()
    tabela.verticalHeader().setDefaultSectionSize(35)
    tabela.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
    tabela.setModel(Modelo(tabela, colunas, formatar, numeros))
    return tabela


def previa(parent, documento, nome):
    from PySide6.QtWidgets import QDialog, QTextBrowser
    from .tema import botao
    # Tabelas grandes em QTextDocument bloqueiam a interface durante a diagramação.
    if len(documento) > 250_000:
        imprimir(parent, documento)
        return
    d = QDialog(parent)
    d.setWindowTitle(nome)
    layout = QVBoxLayout(d)
    texto = QTextBrowser()
    texto.setOpenLinks(False)
    texto.setHtml(documento)
    layout.addWidget(texto)
    layout.addWidget(botao("Imprimir relatório", lambda: imprimir(d, documento), True))
    d.resize(1050, 700)
    d.setAttribute(Qt.WA_DeleteOnClose)
    d.open()
