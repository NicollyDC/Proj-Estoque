from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QVBoxLayout, QLineEdit
from dados import saidas as s
from relatorios.impressao import dinheiro, quantidade_br
from .movimento import Lista, Itens, data_br
from .formulario import Formulario, confirmar, abrir
from .tema import botao, legenda
from .consulta import grade
from .relatorios import Saidas

CAMPOS = (("responsavel","Quem retirou os produtos",""), ("tipo","Tipo de saída", tuple(s.TIPOS)))


class Cabecalho(Formulario):
    def __init__(self, pai, contexto, row=None):
        self.sid = row["id"] if row else None
        super().__init__(pai, "Editar saída" if row else "Nova saída", contexto, CAMPOS, row or {"tipo": "uso e consumo"})

    def salvar(self, r):
        self.iniciar(s.salvar, r["responsavel"], r["tipo"], self.sid, pronto=self.salvo)

    def salvo(self, sid):
        self.sid = sid
        self.accept()


class Retirada(Formulario):
    def __init__(self, pai, contexto, sid):
        super().__init__(pai, "Adicionar produto", contexto, (("qtd","Quantidade na unidade-base",""),))
        self.sid = sid
        self.resize(820, self.height())
        self.ok.setText("Adicionar")
        self.busca = QLineEdit()
        self.busca.setPlaceholderText("Pesquise pelo código ou nome do produto")
        self.busca.setAccessibleName("Buscar produto")
        self.form.insertRow(0, self.busca)
        self.grade = grade(self,"Produtos ativos",list(enumerate(
            ("Código","Produto","Unidade-base","Saldo","Custo unitário"))),
            lambda r: (r["codigo"],r["nome"],r["unidade"],quantidade_br(r["estoque"]),dinheiro(r["valor_unitario"])))
        self.grade.setMinimumHeight(275)
        self.form.insertRow(1,self.grade)
        self.grade.activated.connect(lambda _: self.campos["qtd"].setFocus())
        self.base = []
        self.busca.textChanged.connect(self.filtrar)
        self.iniciar(s.produtos,"",pronto=self.mostrar)

    def mostrar(self, rows):
        self.base = rows
        self.filtrar()

    def filtrar(self):
        termo = self.busca.text().strip().casefold()
        self.grade.model().substituir([r for r in self.base if termo in f"{r['codigo']} {r['nome']}".casefold()])

    def salvar(self, r):
        idx = self.grade.currentIndex()
        if not idx.isValid():
            raise ValueError("Selecione um produto.")
        row = self.grade.model().rows[idx.row()]
        self.pid = row["id"]
        self.qtd = s.quantidade_base(r["qtd"])
        self.gravar(row["valor_unitario"])

    def gravar(self, custo):
        self.custo = custo
        self.iniciar(s.adicionar, self.sid, self.pid, self.qtd, custo)

    def erro(self, erro):
        if isinstance(erro, s.CustoAlterado):
            novo = erro.args[0]
            mensagem = f"Custo atualizado de R$ {self.custo:.6f} para R$ {novo:.6f}.".replace(".", ",").rstrip(",")
            if confirmar(self, mensagem + f"\nConfirmar retirada de {quantidade_br(self.qtd)} com o novo custo?"):
                self.gravar(novo)
            else:
                self.iniciar(s.produtos, "", pronto=self.mostrar)
        elif isinstance(erro, s.SaldoInsuficiente):
            self.aviso.setText("Saldo insuficiente. Disponível em unidade-base    " + quantidade_br(erro.args[0]))
        else:
            super().erro(erro)


def ficha(db, sid):
    return dict(s.cabecalho(db,sid)[0]), s.detalhes(db,sid)


class DetalhesSaida(Itens):
    remover = staticmethod(s.excluir_item)

    def __init__(self, pai, contexto, sid):
        super().__init__(pai, "Controle de Saídas", contexto,
            ("Código","Produto","Unidade-base","Quantidade","Valor unitário","Subtotal"),
            lambda r: (r["codigo"],r["nome"],r["unidade"],quantidade_br(r["qtd"]),
                       dinheiro(r["valor_unit"]),dinheiro(r["subtotal"])))
        self.ident = sid
        self.info = legenda("")
        self.form.insertRow(0, self.info)
        self.total = legenda("")
        self.form.addRow(self.total)
        self.acoes.addWidget(botao("Editar dados",self.editar))
        self.acoes.addWidget(botao("+ Adicionar produto",self.adicionar,True))
        self.acoes.addWidget(botao("Excluir item",lambda: self.selecionar(self.excluir)))
        self.atualizar()

    def atualizar(self, *_):
        self.iniciar(ficha, self.ident, pronto=self.exibir)

    def exibir(self, resultado):
        self.row, (rows, total) = resultado
        self.info.setText(f"{self.row['data_hora']}    ·    {self.row['responsavel'] or ''}    ·    {self.row['tipo']}")
        self.mostrar(rows)
        self.total.setText("Valor total    " + dinheiro(total))

    def editar(self):
        abrir(Cabecalho(self,self.contexto,self.row),self.atualizar)

    def adicionar(self):
        abrir(Retirada(self,self.contexto,self.ident), self.atualizar)

    def reject(self):
        if self.tarefa:
            return
        if hasattr(self,"row") and not self.tabela.model().rowCount() and confirmar(self, "Esta saída não possui produtos. Deseja apagá-la?"):
            self.iniciar(lambda db, sid: s.excluir(db, sid, apenas_vazia=True), self.ident)
        else:
            super().reject()


class Controle(Lista):
    remover = staticmethod(s.excluir)

    def __init__(self, contexto, alterou):
        super().__init__(contexto, "Controle de Saídas", ("Data e hora","Responsável","Tipo","Itens","Valor total"),
            lambda r: (data_br(r["data_hora"]), r["responsavel"] or "-", r["tipo"], str(r["itens"]), dinheiro(r["total"])), alterou)
        self.comandos(("+ Nova saída",self.nova), ("Editar saída",lambda: self.selecionar(self.detalhes)),
                      ("Excluir saída",lambda: self.selecionar(self.excluir)), ("Atualizar",self.atualizar),
                      ("Gerar Relatório",self.relatorio))
        self.atualizar()

    def pergunta(self, row):
        return f"Excluir a saída de {row['data_hora']} e todos os seus itens?"

    def atualizar(self):
        self.carregar(s.listar)

    def detalhes(self, row):
        abrir(DetalhesSaida(self,self.contexto,row["id"]),lambda: None)
        self.alterou()

    def nova(self):
        d = Cabecalho(self,self.contexto)
        abrir(d,lambda: self.detalhes({"id":d.sid}))

    def relatorio(self):
        bases, _, chave = self.contexto
        d = QDialog(self)
        d.resize(1150,700)
        d.setWindowTitle("Relatório de Saídas")
        w = Saidas(bases[chave],chave.capitalize())
        QVBoxLayout(d).addWidget(w)
        try:
            d.exec()
        finally:
            w.encerrar()
            d.deleteLater()
