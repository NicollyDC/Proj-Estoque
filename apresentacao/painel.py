from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QHeaderView
from dados.estoque import ESTOQUE_SQL, status_estoque
from relatorios.impressao import dinheiro
from dados.utilitarios import fmt as quantidade_br
from relatorios.painel import consultar_visao_geral
from .consulta import Consulta, grade
from .tema import ALERTAS, botao, titulo, legenda, cartao


def formatar(p):
    return dict(p, estoque=quantidade_br(p["estoque"]), minimo=quantidade_br(p["minimo"]),
                valor=dinheiro(p["valor_unitario"]), status=status_estoque(p["estoque"], p["minimo"])[0])


class Painel(Consulta):
    def __init__(self, caminho, produtos):
        super().__init__(caminho)
        layout = self.layout_principal
        layout.addWidget(titulo("Visão geral"))
        layout.addWidget(legenda("Confira rapidamente a situação do seu estoque e as movimentações recentes."))
        cards = QHBoxLayout()
        layout.addLayout(cards)
        self.valores = []
        for i, texto in enumerate(("▦ Total de produtos", "⚠ Estoque baixo", "$ Valor do estoque", "▤ Notas recebidas")):
            card, col = cartao(13)
            card.setObjectName("metrica" + str(i))
            col.addWidget(QLabel(texto))
            n = titulo("—")
            self.valores.append(n)
            col.addWidget(n)
            cards.addWidget(card, 1)
        conteudo = QHBoxLayout()
        layout.addLayout(conteudo, 1)
        card, col = cartao(15)
        conteudo.addWidget(card, 4)
        col.addWidget(QLabel("<h3>Situação do estoque</h3>"))
        self.tabela = grade(self, "Situação do estoque", list(zip(
            ("nome","codigo","unidade","estoque","minimo","valor","status"),
            ("Produto","Código","Unid.","Qtd. estoque","Est. mín.","Vlr. unit.","Situação"))), formatar)
        header = self.tabela.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Interactive)
        for i, largura in enumerate((204, 89, 73, 118, 101, 94, 146)):
            self.tabela.setColumnWidth(i, largura)
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        self.tabela.model().cor = lambda r: ALERTAS.get(status_estoque(r["estoque"], r["minimo"])[1])
        col.addWidget(self.tabela, 1)
        col.addWidget(botao("Ver todos os produtos", produtos), alignment=Qt.AlignLeft)
        card, col = cartao()
        card.setMinimumWidth(216)
        conteudo.addWidget(card, 1)
        col.addWidget(QLabel("<h3>Resumo</h3>"))
        self.resumo = QLabel()
        self.resumo.setMinimumHeight(80)
        col.addWidget(self.resumo)
        col.addWidget(QLabel("<h3>Atividades recentes</h3>"))
        self.atividades = legenda("")
        col.addWidget(self.atividades)
        col.addStretch()
        self.atualizar()

    def atualizar(self):
        self.carregar(consultar_visao_geral, ESTOQUE_SQL)

    def renderizar(self, dados):
        total, baixos, zeros, valor, notas, linhas, atividades = dados
        for label, v in zip(self.valores, (total, baixos, dinheiro(valor), notas)):
            label.setText(str(v))
        self.tabela.model().substituir(linhas)
        self.tabela.setVisible(bool(linhas))
        if not linhas:
            self.estado.setText("Nenhum produto cadastrado.")
            self.estado.show()
        itens = (("Em estoque", total-baixos-zeros, "#3D744E"), ("Estoque baixo", baixos, "#874B10"),
                 ("Sem estoque", zeros, "#A74548"))
        self.resumo.setText("<table width='100%' cellpadding='4'>" + "".join(
            f"<tr><td style='color:{cor}'>{nome}</td><td align='right'><b>{n}</b></td></tr>"
            for nome, n, cor in itens) + "</table>")
        self.atividades.setText("\n\n".join(
            f"{a['atividade']} · {a['detalhe'] or ''}\n{a['data'] or ''}" for a in atividades)
            or "Não há atividades recentes.")
