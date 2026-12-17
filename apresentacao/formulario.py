"""Diálogos modais. A transação termina no worker antes de qualquer reconfirmação."""
from copy import copy
from PySide6.QtCore import Qt, Slot
from PySide6.QtWidgets import (QDialog, QFormLayout, QVBoxLayout, QHBoxLayout, QLabel,
    QComboBox, QCheckBox, QLineEdit, QMessageBox, QScrollArea, QWidget)
from .tema import botao, titulo, legenda
from .tarefas import Tarefa


def confirmar(pai, texto):
    return QMessageBox.question(pai, "Confirmar", texto, QMessageBox.Yes | QMessageBox.No,
                                QMessageBox.No) == QMessageBox.Yes


def executar(cancelar, parcial, bases, sessao, chave, funcao, args):
    try:
        return True, bases.executar(sessao, chave, funcao, *args)
    except Exception as erro:
        return False, erro.with_traceback(None)


class Formulario(QDialog):
    def __init__(self, pai, nome, contexto, campos=(), valores=None):
        super().__init__(pai)
        self.contexto = contexto
        self.tarefa = None
        self.setWindowTitle(nome)
        self.setObjectName("acesso")
        self.resize(610, min(650, self.screen().availableGeometry().height()-55))
        self.col = QVBoxLayout(self)
        self.col.addWidget(titulo(nome))
        area = QScrollArea()
        area.setWidgetResizable(True)
        self.col.addWidget(area)
        self.corpo = QWidget()
        self.corpo.setObjectName("filtros")
        area.setWidget(self.corpo)
        self.form = QFormLayout(self.corpo)
        self.form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        self.campos = {}
        valores = valores or {}
        for chave, texto, padrao in campos:
            valor = valores.get(chave, padrao)
            if isinstance(padrao, tuple):
                w = QComboBox()
                for item in padrao:
                    if isinstance(item, tuple):
                        w.addItem(item[1], item[0])
                    else:
                        w.addItem(item, item)
                if chave in valores:
                    w.setCurrentIndex(w.findData(valor))
            elif isinstance(padrao, bool):
                w = QCheckBox()
                w.setChecked(bool(valor))
            else:
                w = QLineEdit("" if valor is None else str(valor).replace(".", ",") if isinstance(valor, float) else str(valor))
                if "senha" in chave:
                    w.setEchoMode(QLineEdit.Password)
            w.setAccessibleName(texto)
            self.campos[chave] = w
            self.form.addRow(texto, w)
        self.aviso = legenda("")
        self.col.addWidget(self.aviso)
        self.acoes = QHBoxLayout()
        self.col.addLayout(self.acoes)
        self.acoes.addWidget(botao("Cancelar", self.reject))
        self.ok = botao("Salvar", self.enviar, True)
        self.ok.setDefault(True)
        self.acoes.addWidget(self.ok)

    def valores(self):
        return {k: w.currentData() if isinstance(w, QComboBox) else
                w.isChecked() if isinstance(w, QCheckBox) else w.text()
                for k, w in self.campos.items()}

    def enviar(self):
        if self.tarefa:
            return
        try:
            self.salvar(self.valores())
        except ValueError as erro:
            self.aviso.setText(str(erro.args[-1]))

    def iniciar(self, funcao, *args, pronto=None):
        if self.tarefa:
            return
        bases, sessao, chave = self.contexto
        self.pronto = pronto or self.accept
        self.aviso.setText("Processando…")
        self.setEnabled(False)
        self.tarefa = Tarefa(self, executar, bases, copy(sessao), chave, funcao, args)
        self.tarefa.pronto.connect(self.receber)
        self.tarefa.start()

    @Slot(object)
    def receber(self, resultado):
        self.tarefa.wait()
        self.tarefa.deleteLater()
        self.tarefa = None
        self.setEnabled(True)
        self.aviso.clear()
        sucesso, valor = resultado
        if not sucesso:
            self.erro(valor)
        elif self.pronto == self.accept:
            self.accept()
        else:
            self.pronto(valor)

    def erro(self, erro):
        self.aviso.setText(str(erro.args[-1]) if erro.args else str(erro))

    def done(self, r):
        if not self.tarefa:
            super().done(r)

    def closeEvent(self, e):
        if self.tarefa:
            e.ignore()
        else:
            super().closeEvent(e)


def abrir(d, atualizar):
    try:
        if d.exec():
            atualizar()
    finally:
        if d.tarefa:
            d.tarefa.encerrar()
        d.deleteLater()
