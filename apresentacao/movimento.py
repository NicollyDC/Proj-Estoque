"""Listas de documentos e comandos assíncronos por estabelecimento."""
from datetime import datetime
from PySide6.QtCore import Qt, Slot
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QLabel
from .consulta import grade
from .formulario import Formulario, executar, abrir, confirmar
from .tabelas import Paginador
from .tarefas import Tarefa
from .tema import titulo, legenda, botao


def data_br(valor):
    try:
        data = datetime.fromisoformat(valor)
    except (ValueError, TypeError):
        return valor or "-"
    return data.strftime("%d/%m/%Y %H:%M" if len(valor)>10 else "%d/%m/%Y")


class Lista(QWidget):
    def __init__(self, contexto, nome, rotulos, formatar, alterou):
        super().__init__()
        self.contexto = contexto
        self.alterou = alterou
        self.tarefa = None
        self.fechando = False
        self.setObjectName("pagina")
        self.col = QVBoxLayout(self)
        self.col.setContentsMargins(20, 24, 20, 18)
        self.col.setSpacing(14)
        self.col.addWidget(titulo(nome))
        self.estado = legenda("")
        self.col.addWidget(self.estado)
        self.barra = QHBoxLayout()
        self.col.addLayout(self.barra)
        self.tabela = grade(self, nome, list(enumerate(rotulos)), formatar)
        self.tabela.horizontalHeader().setMinimumSectionSize(110)
        self.col.addWidget(self.tabela, 1)
        self.modelo = self.tabela.model()
        self.paginador = Paginador(self.tabela, self.modelo)
        self.col.addLayout(self.paginador)
        self.tabela.activated.connect(lambda _: self.selecionar(self.detalhes))

    def comandos(self, *pares):
        for nome, fn in pares:
            self.barra.addWidget(botao(nome, fn, nome.startswith("+")))
        self.barra.addStretch()

    def selecionar(self, fn):
        i = self.tabela.currentIndex()
        if i.isValid():
            fn(dict(self.paginador.pagina.rows[i.row()]))
        else:
            self.estado.setText("Selecione um registro.")

    def carregar(self, funcao, *args):
        if self.tarefa or self.fechando:
            return
        self.estado.setText("Carregando…")
        self.setEnabled(False)
        self.tarefa = Tarefa(self, executar, *self.contexto, funcao, args)
        self.tarefa.pronto.connect(self.receber)
        self.tarefa.start()

    @Slot(object)
    def receber(self, result):
        self.tarefa.wait()
        self.tarefa.deleteLater()
        self.tarefa = None
        if self.fechando:
            return
        self.setEnabled(True)
        ok, rows = result
        self.modelo.substituir(rows if ok else [])
        self.estado.setText((f"{len(rows)} registros" if rows else "Nenhum registro encontrado.") if ok else str(rows))

    def encerrar(self):
        self.fechando = True
        if self.tarefa:
            self.tarefa.encerrar()

    def excluir(self, row):
        d = Formulario(self, "Confirmar exclusão", self.contexto)
        d.form.addRow(legenda(self.pergunta(row)))
        d.ok.setText("Excluir")
        d.salvar = lambda _: d.iniciar(self.remover, row["id"])
        abrir(d, self.alterou)


class Itens(Formulario):
    def __init__(self, pai, nome, contexto, rotulos, formatar):
        super().__init__(pai, nome, contexto)
        self.resize(min(1100, self.screen().availableGeometry().width()-50), self.height())
        self.tabela = grade(self, nome, list(enumerate(rotulos)), formatar)
        self.tabela.horizontalHeader().setMinimumSectionSize(115)
        self.tabela.setMinimumHeight(280)
        self.form.addRow(self.tabela)
        self.acoes.itemAt(0).widget().setText("Fechar")
        self.ok.setDefault(False)
        self.ok.setDisabled(True)
        self.ok.hide()

    def selecionar(self, fn):
        i = self.tabela.currentIndex()
        if i.isValid():
            fn(dict(self.tabela.model().rows[i.row()]))
        else:
            self.aviso.setText("Selecione um item.")

    def excluir(self, row):
        if confirmar(self, "Excluir este item?"):
            self.iniciar(self.remover, self.ident, row["id"], pronto=self.atualizar)

    def mostrar(self, rows):
        self.tabela.model().substituir(rows)
