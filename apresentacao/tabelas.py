"""Tabela virtual. O formatador só é chamado para as linhas solicitadas."""
from PySide6.QtCore import Qt, QAbstractTableModel, QModelIndex, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QTableView, QHBoxLayout, QLabel, QComboBox
from .tema import botao, CABECALHOS


class Modelo(QAbstractTableModel):
    def __init__(self, parent, colunas, formatar, numericas):
        self.colunas = colunas
        self.formatar = formatar
        self.numericas = numericas
        super().__init__(parent)
        self.rows = []
        self.cache = {}
        self.cor = None

    def substituir(self, rows):
        self.beginResetModel()
        self.rows = rows
        self.cache.clear()
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.rows)

    def columnCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.colunas)

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if role == Qt.ItemDataRole.TextAlignmentRole:
            return Qt.AlignmentFlag.AlignCenter
        if role == Qt.ForegroundRole and orientation == Qt.Horizontal:
            cor = CABECALHOS.get(self.colunas[section][0])
            if cor:
                return QColor(cor)
        if role == Qt.DisplayRole and orientation == Qt.Horizontal:
            return self.colunas[section][1]
        return super().headerData(section, orientation, role)

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None
        i, j = index.row(), index.column()
        if role == Qt.BackgroundRole and self.cor:
            cor = self.cor(self.rows[i])
            return QColor(cor) if cor else None
        if role == Qt.ItemDataRole.TextAlignmentRole:
            return Qt.AlignmentFlag.AlignCenter
        if role in (Qt.DisplayRole, Qt.AccessibleTextRole, Qt.ToolTipRole):
            if i not in self.cache:
                self.cache[i] = self.formatar(self.rows[i])
            return self.cache[i][self.colunas[j][0]]


class Tabela(QTableView):
    pintada = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        for header in (self.horizontalHeader(), self.verticalHeader()):
            header.setDefaultAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setTextElideMode(Qt.ElideRight)

    def paintEvent(self, evento):
        super().paintEvent(evento)
        if self.model() and self.model().rowCount():
            self.pintada.emit()


class Paginador(QHBoxLayout):
    """Mantém o conjunto filtrado completo para exportação e fatia apenas a visão."""
    def __init__(self, tabela, modelo, estado=None):
        super().__init__()
        self.tabela = tabela
        self.modelo = modelo
        self.pagina = Modelo(tabela, modelo.colunas, modelo.formatar, modelo.numericas)
        tabela.setModel(self.pagina)
        self.indice = 0
        self.anterior = botao("‹ Anterior", lambda: self.paginar(self.indice-1))
        self.proxima = botao("Próxima ›", lambda: self.paginar(self.indice+1))
        self.posicao = QLabel()
        self.tamanho = QComboBox()
        self.tamanho.addItems(["20", "25", "50", "100"])
        self.tamanho.setAccessibleName("Linhas por página")
        self.tamanho.currentIndexChanged.connect(lambda: self.paginar(0))
        for widget in (self.anterior, self.proxima, self.posicao):
            self.addWidget(widget)
        if estado is not None:
            self.addWidget(estado, 1)
        else:
            self.addStretch()
        self.addWidget(self.tamanho)
        self.addWidget(QLabel("Linhas por página"))
        self.modelo.modelReset.connect(self.reiniciar)
        self.reiniciar()

    def reiniciar(self):
        self.paginar(0)

    def paginar(self, indice):
        n = int(self.tamanho.currentText())
        total = max(1, (len(self.modelo.rows)+n-1)//n)
        self.indice = max(0, min(indice, total-1))
        self.posicao.setText(f"Página {self.indice+1} de {total}")
        self.anterior.setEnabled(self.indice > 0)
        self.proxima.setEnabled(self.indice+1 < total)
        self.pagina.substituir(self.modelo.rows[self.indice*n:(self.indice+1)*n])
        self.tabela.scrollToTop()
