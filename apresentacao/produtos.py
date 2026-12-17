"""Consulta do cadastro em unidade-base. Sem comandos de escrita."""
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QShortcut
from PySide6.QtWidgets import QHBoxLayout, QLineEdit, QLabel, QHeaderView
from dados.estoque import status_estoque
from dados.servicos_produtos import listar_produtos, fatores
from dados.utilitarios import fmt
from relatorios.impressao import dinheiro
from relatorios.posicao import gerar_html_estoque
from .consulta import Consulta, grade, previa
from .relatorios import CNPJ
from .tabelas import Paginador
from .tema import titulo, botao, legenda

COLUNAS = (("codigo","Código"), ("nome","Produto"), ("unidade","Unidade"),
           ("estoque","Estoque"), ("minimo","Estoque mín."), ("valor_unitario","Valor unitário"),
           ("total","Valor total"), ("ativo","Ativo"), ("status","Situação"))


def dados(q, nome, relatorio):
    rows = listar_produtos(q)
    if relatorio:
        return gerar_html_estoque(rows, nome, CNPJ[nome], dinheiro, fmt)
    registros = []
    for r in rows:
        registros.append(dict(r, termo=f"{r['codigo']} {r['nome']}".casefold(),
                              total=(r["estoque"] or 0)*(r["valor_unitario"] or 0),
                              status=status_estoque(r["estoque"], r["minimo"])[0]))
    return registros, fatores(q)


def formatar(r):
    return dict(r, estoque=fmt(round(r["estoque"], 4)), minimo=fmt(r["minimo"]),
                valor_unitario=dinheiro(r["valor_unitario"]), total=dinheiro(r["total"]),
                ativo="Sim" if r["ativo"] else "Não")


class Produtos(Consulta):
    def __init__(self, caminho, nome):
        super().__init__(caminho)
        self.nome = nome
        self.base = []
        self.fatores = {}
        self.ordem = None
        layout = self.layout_principal
        topo = QHBoxLayout()
        topo.addWidget(titulo("Produtos e estoque"))
        topo.addWidget(legenda("Consulte os produtos deste estabelecimento."), 1)
        topo.addWidget(botao("Gerar Relatório", self.relatorio, True))
        layout.addLayout(topo)
        layout.addWidget(botao("Atualizar", self.atualizar), alignment=Qt.AlignRight)
        layout.addWidget(QLabel("Buscar produto"))
        linha = QHBoxLayout()
        self.busca = QLineEdit()
        self.busca.setAccessibleName("Buscar produto")
        linha.addWidget(self.busca)
        linha.addWidget(botao("Limpar", self.busca.clear))
        layout.addLayout(linha)
        self.detalhe = legenda("Selecione um produto para consultar a unidade-base e os fatores de conversão.")
        layout.addWidget(self.detalhe)
        self.tabela = grade(self, "Produtos e estoque", COLUNAS, formatar, (3,4,5,6))
        layout.addWidget(self.tabela, 1)
        self.modelo = self.tabela.model()
        self.barra = Paginador(self.tabela, self.modelo)
        layout.addLayout(self.barra)
        header = self.tabela.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Interactive)
        for i, tamanho in enumerate((105,220,91,95,118,135,132,76,160)):
            self.tabela.setColumnWidth(i, tamanho)
        header.setSectionResizeMode(1, QHeaderView.Stretch)
        header.setMinimumSectionSize(75)
        header.setSectionsClickable(True)
        header.sectionClicked.connect(self.ordenar)
        self.tabela.selectionModel().currentRowChanged.connect(self.selecionar)
        self.timer = QTimer(self, interval=120, singleShot=True)
        self.timer.timeout.connect(self.filtrar)
        self.busca.textChanged.connect(lambda: self.timer.start())
        self.busca.returnPressed.connect(self.filtrar)
        QShortcut("Ctrl+F", self, activated=self.busca.setFocus)
        QShortcut("F5", self, activated=self.atualizar)
        self.atualizar()

    def selecionar(self, index, _):
        if not index.isValid():
            return
        r = self.barra.pagina.rows[index.row()]
        texto = " · ".join(f"{f} ({cod}) × {fmt(v)}" for f, cod, v in self.fatores.get(r["id"], ()))
        self.detalhe.setText(f"Unidade-base: {r['unidade'] or '—'}    •    Fatores por fornecedor: " +
                             (texto or "Sem vínculo cadastrado"))

    def atualizar(self):
        self.carregar(dados, self.nome, False)

    def relatorio(self):
        self.carregar(dados, self.nome, True)

    def renderizar(self, resultado):
        if isinstance(resultado, str):
            previa(self, resultado, "Relatório de Estoque")
            return
        self.base, self.fatores = resultado
        self.filtrar()

    def ordenar(self, coluna):
        desc = self.ordem == (coluna, False)
        self.ordem = coluna, desc
        h = self.tabela.horizontalHeader()
        h.setSortIndicator(coluna, Qt.DescendingOrder if desc else Qt.AscendingOrder)
        h.setSortIndicatorShown(True)
        self.filtrar()

    def filtrar(self):
        self.timer.stop()
        termo = self.busca.text().strip().casefold()
        rows = [r for r in self.base if termo in r["termo"]]
        if self.ordem:
            coluna, desc = self.ordem
            chave = COLUNAS[coluna][0]
            def valor(r):
                v = r[chave]
                return (v is None, v.casefold() if isinstance(v, str) else v)
            rows.sort(key=valor, reverse=desc)
        self.modelo.substituir(rows)
        self.tabela.scrollToTop()
        self.detalhe.setText("Selecione um produto para consultar a unidade-base e os fatores de conversão."
                             if rows else "Nenhum produto encontrado.")
