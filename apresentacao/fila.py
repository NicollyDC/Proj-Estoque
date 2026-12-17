from contextlib import closing
from PySide6.QtCore import Slot, Qt
from PySide6.QtWidgets import QPushButton, QMessageBox
from dados.sync import SyncTracker
from .cenario import leitura
from .tarefas import Tarefa


def consultar(cancelar, parcial, caminho, detalhes):
    with closing(leitura(caminho)) as con:
        tracker = SyncTracker(con, initialize=False)
        return tracker.status(), tracker.conflicts(include_resolved=True) if detalhes else None


def rotulo(status):
    if status.conflict_count:
        return f"⚠ {status.conflict_count} divergência(s)"
    if status.state == "failed":
        return "⚠ Falha na sincronização"
    if status.state == "syncing":
        return "↻ Sincronizando…"
    if status.pending_count:
        return f"◷ {status.pending_count} pendente(s)"
    return "✓ Sincronizado" if status.state == "synced" else "● Somente local"


def descricao(st, conflitos):
    linhas = [rotulo(st), f"Alterações pendentes    {st.pending_count}",
              "Última confirmação    " + (st.last_sync_at or "Sem registro"),
              f"Tentativas    {st.retry_count}", "Próxima tentativa    " + (st.next_retry_at or "Sem agendamento"),
              "Transporte remoto desativado nesta interface."]
    if st.last_error:
        linhas.append(st.last_error)
    abertos = [c for c in conflitos if c["status"] != "resolved"]
    for c in abertos[:5]:
        d = c["details"]
        linhas.append(f"{d.get('product_name') or 'Produto não identificado'} · {c['detected_at']}\n"
                      f"Retirada {d.get('requested_quantity')} · Saldo no servidor {d.get('available_quantity')}")
    if abertos:
        linhas.append("O histórico foi mantido. A resolução depende de confirmação do servidor.")
    for c in [c for c in conflitos if c["status"] == "resolved"][-5:]:
        linhas.append(f"Resolvido em {c['resolved_at']} · {c['details'].get('product_name')} · "
                      f"{(c['resolution'] or {}).get('decision', '')}")
    return "\n".join(linhas)


class Indicador(QPushButton):
    def __init__(self):
        super().__init__("● Somente local")
        self.setAccessibleName("Status da sincronização")
        self.tarefa = None
        self.clicked.connect(lambda: self.atualizar(self.caminho, True))

    def atualizar(self, caminho, detalhes=False):
        self.encerrar()
        self.caminho = caminho
        self.setText("Consultando fila…")
        self.tarefa = Tarefa(self, consultar, caminho, detalhes)
        self.tarefa.pronto.connect(self.exibir)
        self.tarefa.falha.connect(self.erro)
        self.tarefa.start()

    @Slot(str)
    def erro(self, mensagem):
        if self.tarefa is not None and self.sender() is self.tarefa:
            self.setText("Fila indisponível")
            self.setToolTip("Clique para consultar novamente.")
            self.encerrar()

    @Slot(object)
    def exibir(self, resultado):
        if self.tarefa is None or self.sender() is not self.tarefa:
            return
        st, conflitos = resultado
        self.encerrar()
        self.setText(rotulo(st))
        self.setToolTip("Consultar fila e histórico")
        if conflitos is not None:
            d = QMessageBox(self)
            d.setTextFormat(Qt.PlainText)
            d.setWindowTitle("Status da sincronização")
            d.setText(descricao(st, conflitos))
            d.exec()
            d.deleteLater()

    def encerrar(self):
        if self.tarefa:
            self.tarefa.encerrar()
            self.tarefa.deleteLater()
            self.tarefa = None
