from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QLabel, QCheckBox, QComboBox, QLineEdit, QHBoxLayout,
    QVBoxLayout, QMessageBox, QHeaderView)
from dados.utilitarios import fmt, TIPOS, today
from relatorios import movimentos, posicao
from relatorios.impressao import dinheiro
from dados.fiscal import cnpj
from .consulta import Consulta, grade, previa
from .tema import ALERTAS, cartao, botao, titulo, legenda

class IdentificacaoFiscal:
    demonstracao = False

    def __getitem__(self, nome):
        if self.demonstracao:
            return {"Hotel": "1" * 14, "Restaurante": "2" * 14}[nome]
        return cnpj(nome.lower())


CNPJ = IdentificacaoFiscal()


class Movimentos(Consulta):
    def __init__(self, caminho, nome):
        super().__init__(caminho)
        self.nome = nome
        layout = self.layout_principal
        topo = QHBoxLayout()
        layout.addLayout(topo)
        topo.addWidget(titulo("Compras e Saídas"))
        topo.addWidget(legenda("Compare as compras com as saídas registradas no estoque."), 1)
        topo.addWidget(botao("Ajuda", self.ajuda))
        corpo = QHBoxLayout()
        layout.addLayout(corpo, 1)
        esquerda = QVBoxLayout()
        corpo.addLayout(esquerda, 1)
        self.aviso = QLabel()
        self.aviso.setWordWrap(True)
        esquerda.addWidget(self.aviso)
        acoes = QHBoxLayout()
        esquerda.addLayout(acoes)
        for escopo in ("compras", "saidas"):
            texto = "Fluxo de compras" if escopo == "compras" else "Fluxo de saídas"
            acoes.addWidget(botao(texto, lambda _, e=escopo: self.buscar(e)))
        acoes.addWidget(botao("Atualizar", lambda: self.buscar()))
        acoes.addStretch()
        self.tabela = grade(self, "Compras e Saídas", list(enumerate(
            ["Período", "Compras", "Saídas", "Diferença", "Situação"])), tuple, (1,2,3))
        self.tabela.model().cor = lambda r: ALERTAS.get(r[5])
        self.tabela.horizontalHeader().setMinimumSectionSize(112)
        self.tabela.horizontalHeader().setSectionResizeMode(4, QHeaderView.Interactive)
        self.tabela.setColumnWidth(4, 244)
        esquerda.addWidget(self.tabela)
        lateral = QVBoxLayout()
        corpo.addLayout(lateral)
        lateral.addWidget(QLabel("Resumo financeiro"))
        self.valores = []
        for i, texto in enumerate(("Compras", "Saídas", "Diferença")):
            card, col = cartao(10)
            card.setObjectName("saldo" + str(i))
            col.addWidget(QLabel(texto))
            n = titulo("—")
            col.addWidget(n)
            self.valores.append(n)
            lateral.addWidget(card)
        lateral.addWidget(QLabel("Filtros"))
        card, col = cartao(12)
        card.setFixedWidth(274)
        lateral.addWidget(card)
        self.modo, self.tipo = QComboBox(), QComboBox()
        self.modo.addItems(["Mês", "Dia", "Ano"])
        self.tipo.addItems(["todos", *TIPOS])
        self.de, self.ate = QLineEdit(today()), QLineEdit(today())
        for texto, w in zip(("Agrupar por", "Tipo de saída", "De", "Até"),
                            (self.modo, self.tipo, self.de, self.ate)):
            w.setAccessibleName(texto)
            col.addWidget(QLabel(texto))
            col.addWidget(w)
        self.vazios = QCheckBox("Mostrar meses sem movimento")
        self.detalhar = QCheckBox("Detalhar por produto")
        col.addWidget(self.vazios)
        col.addWidget(self.detalhar)
        lateral.addWidget(botao("Imprimir relatório", lambda: self.buscar("resumo"), True))
        lateral.addStretch()
        self.timer = QTimer(self, interval=250, singleShot=True)
        self.timer.timeout.connect(self.buscar)
        for campo in (self.de, self.ate):
            campo.textChanged.connect(lambda: self.timer.start())
        for sinal in (self.modo.currentTextChanged, self.tipo.currentTextChanged, self.vazios.toggled):
            sinal.connect(lambda: self.buscar())
        self.buscar()

    def ajuda(self):
        QMessageBox.information(self, "Compras e Saídas",
            "Dia usa datas AAAA-MM-DD. Mês reúne 24 meses e Ano reúne 10 anos. "
            "A diferença corresponde a compras menos saídas. A impressão considera todo o intervalo. "
            "Marque Detalhar por produto para incluir os itens na impressão.")

    def buscar(self, escopo=""):
        self.timer.stop()
        modo = self.modo.currentText()
        for w in (self.de, self.ate):
            w.setEnabled(modo == "Dia")
        if not escopo:
            self.tabela.model().substituir([])
            self.aviso.clear()
            for label in self.valores:
                label.setText("—")
        self.carregar(movimentos.consultar, self.nome, modo, self.de.text(), self.ate.text(),
                      self.tipo.currentText(), self.detalhar.isChecked(), self.vazios.isChecked(), escopo)

    def renderizar(self, dados):
        if isinstance(dados, str):
            previa(self, dados, "Compras e Saídas")
            return
        linhas, valores, total = dados
        self.tabela.model().substituir(linhas)
        self.aviso.setText(f"Exibindo {len(linhas)} de {total} períodos. Totais consideram todo o intervalo selecionado."
                           if linhas else "Nenhuma movimentação encontrada.")
        for label, v in zip(self.valores, valores):
            label.setText(dinheiro(v))


def formatar_saida(r):
    data, _, hora = str(r["data_hora"] or "").partition(" ")
    return (data, hora, r["produto"], r["codigo"], fmt(r["qtd"]), r["unidade"],
            r["tipo"], r["responsavel"], dinheiro(r["valor_unit"]), dinheiro(r["total"]))


def saidas(q, filtros, nome, imprimir):
    rows = posicao.consultar_saidas(q, filtros)
    doc = posicao.documento_saidas(rows, filtros, nome, CNPJ[nome], dinheiro, fmt)[0] if imprimir else None
    resumo = (len({r["saida_id"] for r in rows}), sum(r["qtd"] or 0 for r in rows),
              sum(r["total"] or 0 for r in rows))
    return rows, resumo, doc


class Saidas(Consulta):
    def __init__(self, caminho, nome):
        super().__init__(caminho)
        self.nome = nome
        layout = self.layout_principal
        layout.addWidget(titulo("Relatório de Saídas"))
        linha = QHBoxLayout()
        layout.addLayout(linha)
        self.filtros = {}
        for k, nome in zip(("de","ate","produto","tipo","responsavel"),
                           ("De","Até","Produto","Tipo","Responsável")):
            col = QVBoxLayout()
            linha.addLayout(col)
            campo = QLineEdit("todos" if k == "tipo" else "")
            campo.setAccessibleName(nome)
            campo.returnPressed.connect(lambda: self.buscar())
            self.filtros[k] = campo
            col.addWidget(QLabel(nome))
            col.addWidget(campo)
        botoes = QHBoxLayout()
        layout.addLayout(botoes)
        botoes.addWidget(botao("Filtrar", lambda: self.buscar()))
        botoes.addWidget(botao("Limpar", self.limpar))
        botoes.addStretch()
        botoes.addWidget(botao("Imprimir relatório", lambda: self.buscar(True), True))
        self.resumo = legenda("")
        layout.addWidget(self.resumo)
        self.tabela = grade(self, "Saídas", list(enumerate(("Data","Hora","Produto","Código",
            "Qtd.","Unidade","Tipo","Responsável","Valor unitário","Valor total"))), formatar_saida, (4,8,9))
        self.tabela.horizontalHeader().setMinimumSectionSize(108)
        layout.addWidget(self.tabela, 1)
        self.buscar()

    def limpar(self):
        for f in self.filtros.values():
            f.clear()
        self.filtros["tipo"].setText("todos")
        self.buscar()

    def buscar(self, imprimir=False):
        self.tabela.model().substituir([])
        self.resumo.clear()
        self.carregar(saidas, {k: f.text() for k,f in self.filtros.items()}, self.nome, imprimir)

    def renderizar(self, dados):
        rows, (n, qtd, total), doc = dados
        self.tabela.model().substituir(rows)
        self.resumo.setText(f"Saídas: {n}    •    Quantidade total (unidade-base): {fmt(qtd)}    •    Valor total: {dinheiro(total)}"
                            if rows else "Nenhuma movimentação encontrada para os filtros selecionados.")
        if doc:
            previa(self, doc, "Relatório de Saídas")
