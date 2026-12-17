"""Tema claro com medidas em pixels lógicos e tipografia em pontos."""
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QLabel, QPushButton, QMessageBox

CABECALHOS = {"investimento": "#A74548", "preco": "#285CA6", "lucro": "#3D744E",
              "estoque": "#70752F", "minimo": "#A74548", "valor_unitario": "#285CA6",
              "total": "#3D744E"}
ALERTAS = {"baixo": "#fff7e9", "zerado": "#fce8e8", "positivo": "#ecfdf5", "alerta": "#fce8e8"}

CORES = dict(fundo="#DCE3EB", painel="#ffffff", texto="#172033", linha="#dce3eb",
             azul="#2563EB", escuro="#111827", foco="#214fc5", suave="#e2edfc",
             destaque="#B4CDC0", positivo="#11543e")


def aplicar(app):
    app.setStyle("Fusion")
    app.setFont(QFont("Segoe UI", 10))
    app.setStyleSheet("""
        #metrica0 {{ background:#B2CBE2; border-radius:8px; }}
        #metrica1 {{ background:#F4DADA; border-radius:8px; }}
        #metrica2 {{ background:#DFEBD7; border-radius:8px; }}
        #metrica3 {{ background:white; border-radius:8px; }}
        #saldo0 {{ background:#e4f3f8; border-radius:8px; }}
        #saldo1 {{ background:#eff9de; border-radius:8px; }}
        #saldo2 {{ background:#f7e9e4; border-radius:8px; }}
        #filtros, #contagem {{ background:white; border-radius:8px; padding:8px; }}
        #acesso {{ background: #F3F6FA; }}
        QFrame#cartao {{ background:white; border-radius:12px; }}
        QLabel#legenda {{ color:#64748B; font-style:italic; }}
        QPushButton#abrir {{ background:#95bf9e; border:none; }}
        QPushButton#sair {{ background:#e79598; border:none; }}
        #lateral QPushButton {{ background: transparent; text-align:left; color:white; border:none; }}
        #lateral QPushButton:hover, #lateral QPushButton:checked {{ background:#1f2937; }}
        #lateral QPushButton:focus, #abrir:focus, #sair:focus {{ border:2px solid #669aff; }}
        #destino {{ border:0; text-align:left; font-size:12pt; }}
        #lateral QPushButton:disabled {{ color:#94a3b8; }}
        QWidget {{ color: {texto}; }}
        QMainWindow, QWidget#pagina, QScrollArea {{ background: {fundo}; }}
        QWidget#lateral {{ background: {escuro}; }}
        #lateral QLabel {{ color: white; }}
        QLabel#titulo, QLabel#marca {{ font-size: 18pt; font-weight: 700; }}
        QLabel#indicadores {{ color: {positivo}; background: {destaque}; padding: 10px;
                               font-weight: 600; border-radius: 7px; }}
        QLabel#aviso {{ background: {suave}; border-radius: 6px; padding: 9px; }}
        QPushButton, QComboBox, QLineEdit {{ min-height: 26px; padding: 3px 8px;
            border: 2px solid {linha}; background: {painel}; border-radius: 6px; }}
        QPushButton {{ color: {texto}; font-weight: 600; }}
        QPushButton:hover {{ background: {suave}; }}
        QPushButton:checked, QPushButton#principal {{ background: {azul}; color: white; }}
        QPushButton:disabled, QComboBox:disabled, QLineEdit:disabled {{
            background: #e4eaf1; color: #536477; }}
        QTableView, QHeaderView, QStatusBar {{ font: 10pt "Segoe UI"; }}
        QTableView::item {{ padding: 0 5px; }}
        QTableView {{ background: white; alternate-background-color: #eef4fa;
            gridline-color: #d6dfe9; selection-color: white; selection-background-color: {azul};
            border: 0; border-radius:7px; }}
        QHeaderView::section {{ font-size: 10pt; padding: 8px; background: #f5f8fc;
                               border: 0; font-weight: 600; }}
        QCheckBox::indicator {{ width: 21px; height: 21px; }}
        QLineEdit:focus, QComboBox:focus, QPushButton:focus, QTableView:focus,
        QCheckBox:focus {{ border: 2px solid {foco}; }}
        QScrollBar:vertical {{ width: 19px; }}
        QScrollBar:horizontal {{ height: 19px; }}
    """.format(**CORES))


def titulo(texto):
    label = QLabel(texto)
    label.setObjectName("titulo")
    label.setWordWrap(True)
    return label


def botao(texto, callback, principal=False):
    b = QPushButton(texto)
    b.setAccessibleName(texto.replace("&", ""))
    if principal:
        b.setObjectName("principal")
    b.clicked.connect(callback)
    return b


def aviso_erro(parent, mensagem):
    QMessageBox.warning(parent, "Proj-Estoque", mensagem)


def cartao(margem=18):
    from PySide6.QtWidgets import QFrame, QVBoxLayout
    caixa = QFrame()
    caixa.setObjectName("cartao")
    layout = QVBoxLayout(caixa)
    layout.setContentsMargins(*([margem]*4))
    layout.setSpacing(10)
    return caixa, layout


def legenda(texto):
    from PySide6.QtCore import Qt
    label = QLabel(texto, textFormat=Qt.PlainText)
    label.setObjectName("legenda")
    label.setWordWrap(True)
    return label
