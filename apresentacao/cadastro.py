from dados.estoque import normalizar_destinacao
from dados.servicos_produtos import (estoque_inicial, previa_ajuste, preco_formulario,
    dados_produto, finalidade, ServicoProdutos)
from relatorios.impressao import dinheiro, quantidade_br
from .formulario import Formulario, confirmar, abrir
from .tema import botao, legenda

CAMPOS = (("codigo","Código",""), ("nome","Nome",""), ("unidade","Unidade de medida",""),
          ("minimo","Estoque mínimo","0"), ("destinacao","Destinação",("","Uso e Consumo","Revenda")),
          ("preco_venda","Preço de venda unitário",""), ("ativo","Ativo",True))


def gravar(db, r, pid):
    preco = preco_formulario(r["destinacao"], r["preco_venda"])
    dados = dados_produto(r, preco)
    if pid:
        return db.servico_produtos.atualizar_produto(pid, justificativa=r["motivo"], **dados)
    dados["finalidade"] = finalidade(r["destinacao"])
    return db.servico_produtos.cadastrar(dados, inicial(r))


def inicial(r):
    return estoque_inicial(r["qtd"], r["fator"], r["valor"])


class Produto(Formulario):
    def __init__(self, pai, contexto, row=None):
        if row:
            row = dict(row, destinacao=normalizar_destinacao(row["destinacao"]) or "")
        self.row = row
        extras = (("motivo","Justificativa da alteração",""),) if row else (
            ("qtd","Estoque inicial · quantidade","0"), ("fator","Fator de conversão","1"),
            ("valor","Valor por unidade informada","0"))
        super().__init__(pai, "Editar produto" if row else "Novo produto", contexto, CAMPOS+extras, row)
        self.campos["destinacao"].currentIndexChanged.connect(self.calcular)
        if not row:
            for k in ("qtd","fator","valor","unidade"):
                self.campos[k].textChanged.connect(self.calcular)
        self.previa = legenda("")
        self.form.addRow(self.previa)
        self.calcular()

    def calcular(self):
        r = self.valores()
        self.campos["preco_venda"].setEnabled(r["destinacao"] == "Revenda")
        if not self.row:
            try:
                _, _, qtd, custo, _ = inicial(r)
                self.previa.setText(f"Saldo inicial   {quantidade_br(qtd)} {r['unidade']}    ·    Custo por unidade-base   {dinheiro(custo)}")
            except ValueError as e:
                self.previa.setText(str(e))

    def salvar(self, r):
        preco = preco_formulario(r["destinacao"], r["preco_venda"])
        if self.row and ServicoProdutos.exige_justificativa(self.row, r["destinacao"], preco) and not r["motivo"].strip():
            raise ValueError("Justifique a alteração do preço ou da destinação.")
        self.iniciar(gravar, r, self.row["id"] if self.row else None)


class Ajuste(Formulario):
    def __init__(self, pai, contexto, row):
        self.row = row
        super().__init__(pai, "Definir estoque atual", contexto, (
            ("novo", "Novo estoque", str(row["estoque"]).replace(".", ",")),
            ("motivo", "Motivo", ("Inventário", "Estoque inicial", "Correção de contagem", "Ajuste de estoque")),
            ("custo", "Custo unitário", str(row["valor_unitario"] or 0).replace(".", ",")),
            ("obs", "Observação", "")))
        self.form.insertRow(0, legenda(f"{row['nome']}    ·    Saldo atual   {quantidade_br(row['estoque'])} {row['unidade']}"))
        self.campos["custo"].setEnabled(row["estoque"] <= 0)

    def salvar(self, r):
        saldo = self.row["estoque"]
        novo, dif = previa_ajuste(saldo, r["novo"], r["motivo"])
        if confirmar(self, f"{self.row['nome']}\nDe {quantidade_br(saldo)} para {quantidade_br(novo)} {self.row['unidade']}\nDiferença de {quantidade_br(dif)} · {r['motivo']}\nAplicar ajuste?"):
            self.iniciar(lambda db, *args: db.servico_produtos.ajustar(*args),
                         self.row["id"], saldo, novo, r["motivo"], r["custo"], r["obs"])


class Remover(Formulario):
    def __init__(self, pai, contexto, row):
        super().__init__(pai, "Excluir produto", contexto)
        self.pid = row["id"]
        self.form.addRow(legenda(row["nome"]))
        self.iniciar(lambda db, pid: any(db.servico_produtos.referencias(pid)), self.pid, pronto=self.definir)

    def definir(self, tem):
        self.inativar = tem
        self.aviso.setText("Produto com histórico. Só é possível inativá-lo." if tem else "Confirme a exclusão.")
        self.ok.setText("Inativar" if tem else "Excluir")

    def salvar(self, r):
        if hasattr(self, "inativar"):
            self.iniciar(lambda db, pid, flag: db.servico_produtos.remover(pid, inativar=flag), self.pid, self.inativar)


def habilitar(pagina, contexto, atualizar):
    from PySide6.QtWidgets import QHBoxLayout
    linha = QHBoxLayout()
    pagina.layout_principal.insertLayout(4, linha)

    def mostrar(classe):
        if classe is None:
            d = Produto(pagina, contexto)
        else:
            indice = pagina.tabela.currentIndex()
            if not indice.isValid():
                pagina.detalhe.setText("Selecione um produto.")
                return
            d = classe(pagina, contexto, pagina.barra.pagina.rows[indice.row()])
        abrir(d, atualizar)

    for nome, classe in (("Editar produto", Produto), ("Excluir produto", Remover),
                         ("+ Novo produto", None), ("Definir estoque atual", Ajuste)):
        linha.addWidget(botao(nome, lambda _, c=classe: mostrar(c), classe is None))
    linha.addStretch()
    pagina.tabela.activated.connect(lambda _: mostrar(Produto))
