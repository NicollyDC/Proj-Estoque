"""O chamador mantém a referência até finished. Dados pela fila de sinais."""
from PySide6.QtCore import QObject, QThread, QTimer, Signal


class Tarefa(QThread):
    parcial = Signal(object)
    pronto = Signal(object)
    falha = Signal(str)

    def __init__(self, parent, executar, *args):
        super().__init__(parent)
        self.executar = executar
        self.args = args

    def run(self):
        try:
            resultado = self.executar(self.isInterruptionRequested, self.parcial.emit, *self.args)
            if not self.isInterruptionRequested():
                self.pronto.emit(resultado)
        except Exception as erro:
            if not self.isInterruptionRequested():
                self.falha.emit(str(erro))

    def encerrar(self):
        self.requestInterruption()
        self.wait()


class AgendaQt(QObject):
    """Temporizadores de uso único na thread proprietária do coordenador."""
    def call_later_ms(self, intervalo, callback):
        timer = QTimer(self)
        timer.setSingleShot(True)
        timer.timeout.connect(timer.deleteLater)
        timer.timeout.connect(callback)
        timer.start(int(intervalo))
        return timer

    def cancel(self, timer):
        timer.stop()
        timer.deleteLater()
