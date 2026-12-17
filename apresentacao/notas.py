from pathlib import Path
from PySide6.QtWidgets import QFileDialog, QLineEdit, QHBoxLayout, QComboBox
from dados import entradas as e
from dados.xml_import import ler_xml_nfe_bytes
from dados.utilitarios import today, fmt
from dados.estoque import calcular_quantidade_estoque
from relatorios.impressao import dinheiro
from .formulario import Formulario, abrir, confirmar
from .movimento import Lista, Itens, data_br
from .tema import botao, legenda
from .cadastro import CAMPOS
from .relatorios import CNPJ


def conferir(db, chave, arquivo, transporte):
    if chave is not None:
        nota, itens = e.consultar(chave, transporte)
    else:
        nota, itens = ler_xml_nfe_bytes(Path(arquivo).read_bytes())
    if not CNPJ[db.chave.capitalize()]:
        raise ValueError("Configure o CNPJ do estabelecimento antes de importar.")
    e.validar_destinatario(nota, CNPJ[db.chave.capitalize()], db.nome)
    if nota["chave"] and e.existente(db, nota["chave"]):
        raise ValueError("Esta NF-e já foi importada.")
    return nota, itens


class Importar(Formulario):
    def __init__(self, pai, contexto, arquivo, transporte=None):
        campos = () if arquivo else (("chave","Chave de acesso",""),)
        super().__init__(pai, "Importar XML" if arquivo else "Consultar NF-e", contexto, campos)
        self.arquivo = arquivo
        self.transporte = transporte
        self.ok.setText("Conferir XML" if arquivo else "Consultar")
        self.form.addRow(legenda(str(arquivo) if arquivo else
            "Laboratório offline. Selecione a resposta XML de teste para simular a consulta por chave."))

    def salvar(self, r):
        transporte = self.transporte
        if not self.arquivo and not transporte:
            arq = escolher(self)
            if not arq:
                return
            transporte = lambda chave: Path(arq).read_bytes()
        self.iniciar(conferir, r.get("chave"), self.arquivo, transporte, pronto=self.confirmar)

    def confirmar(self, resultado):
        n, itens = resultado
        nome = self.contexto[2].capitalize()
        if confirmar(self, f"{nome} · Nota {n['numero']} · {n['data']}\n{n['fornecedor']}\n"
                     f"Destinatário {n['destinatario']} · {n['destinatario_cnpj']}\n"
                     f"{len(itens)} itens\nChave {n['chave']}\nImportar esta nota?"):
            self.iniciar(e.importar, n, itens, CNPJ[nome], pronto=self.concluir)

    def concluir(self, resultado):
        self.nid, self.total, self.vinculados = resultado
        self.accept()


def escolher(pai):
    return QFileDialog.getOpenFileName(pai, "Selecionar NF-e", "", "NF-e (*.xml)")[0]


class Nota(Formulario):
    def __init__(self, pai, contexto, row=None):
        self.nid = row["id"] if row else None
        valores = dict(row, data_fat=row.get("data_faturamento")) if row else {}
        super().__init__(pai, "Editar nota" if row else "Nova nota", contexto, (
            ("numero","Número",""), ("fornecedor","Fornecedor",""), ("data","Data (AAAA-MM-DD)",today()),
            ("faturada","Faturada",False), ("data_fat","Data do faturamento","")), valores)

    def salvar(self, r):
        if not r["numero"].strip():
            raise ValueError("Informe o número da nota.")
        self.iniciar(e.salvar_nota, r, self.nid, pronto=self.concluir)

    def concluir(self, nid):
        self.nid = nid or self.nid
        self.accept()


class Item(Formulario):
    def __init__(self, pai, contexto, nid, produtos, row=None):
        self.nid = nid
        valores = dict(row or {})
        self.iid = valores.get("id")
        if row and row["qtd_estoque"] == calcular_quantidade_estoque(row["qtd"], row["fator"] or 1):
            valores["qtd_estoque"] = ""
        opcoes = ((None, "Sem vínculo explícito"),) + tuple((pid, texto) for texto,pid in produtos.items())
        super().__init__(pai, "Item da nota", contexto, (
            ("cod_forn","Código do fornecedor",""), ("descricao","Descrição",""),
            ("qtd","Quantidade",""), ("unidade","Unidade",""), ("produto_id","Produto",opcoes),
            ("fator","Fator de conversão",""), ("qtd_estoque","Quantidade em estoque",""),
            ("valor_total","Valor total","")), valores)
        self.campos["qtd_estoque"].setPlaceholderText("Automática pela quantidade × fator")
        self.campos["produto_id"].setEditable(True)
        self.campos["produto_id"].setInsertPolicy(QComboBox.NoInsert)

    def salvar(self, r):
        combo = self.campos["produto_id"]
        if combo.currentText() != combo.itemText(combo.currentIndex()):
            raise ValueError("Escolha um produto da lista.")
        self.iniciar(e.salvar_item, self.nid, self.iid, r, r["produto_id"])


def carregar_nota(db, nid):
    return dict(e.nota(db, nid)), e.itens(db, nid), e.produtos(db)


class Detalhes(Itens):
    remover = staticmethod(e.excluir_item)

    def __init__(self, pai, contexto, nid):
        super().__init__(pai, "Itens da nota", contexto,
            ("Cód. fornecedor","Descrição","Qtd.","Unidade","Produto","Fator","Qtd. estoque","Valor total"),
            lambda r: (r["cod_forn"],r["descricao"],fmt(r["qtd"]),r["unidade"],r["prod"] or "Sem vínculo",
                       fmt(r["fator"]),fmt(r["qtd_estoque"]),dinheiro(r["valor_total"])))
        self.ident = nid
        self.info = legenda("")
        self.form.insertRow(0, self.info)
        for texto, fn in (("Editar nota", self.editar), ("+ Item", lambda: self.item()),
                          ("Editar item", lambda: self.selecionar(self.item)),
                          ("Criar produto", lambda: self.selecionar(self.criar)),
                          ("Excluir item", lambda: self.selecionar(self.excluir))):
            self.acoes.addWidget(botao(texto, fn))
        self.tabela.activated.connect(lambda _: self.selecionar(self.item))
        self.atualizar()

    def atualizar(self, *_):
        self.iniciar(carregar_nota, self.ident, pronto=self.exibir)

    def exibir(self, resultado):
        self.nota, rows, self.produtos = resultado
        self.info.setText(f"Nota {self.nota['numero']} · {self.nota['fornecedor']} · {self.nota['data']}")
        self.mostrar(rows)

    def editar(self):
        abrir(Nota(self, self.contexto, self.nota), self.atualizar)

    def item(self, row=None):
        abrir(Item(self, self.contexto, self.ident, self.produtos, row), self.atualizar)

    def criar(self, row):
        d = Formulario(self, "Novo produto", self.contexto, CAMPOS,
                       dict(codigo=row["cod_forn"], nome=row["descricao"], unidade=row["unidade"]))
        preco = d.campos["preco_venda"]
        preco.setEnabled(False)
        d.campos["destinacao"].currentTextChanged.connect(lambda valor: preco.setEnabled(valor == "Revenda"))
        d.salvar = lambda r: d.iniciar(e.criar_produto, self.ident, row["id"], r)
        abrir(d, self.atualizar)


def formatar(r):
    chave = r["chave"] or ""
    serie = str(int(chave[22:25])) if len(chave)==44 and chave.isascii() and chave.isdecimal() else "-"
    return (r["numero"],serie,data_br(r["data"]),r["fornecedor"],dinheiro(r["valor_itens"]) if r["valor_itens"] is not None else "-",
            str(r["qi"]), ("Faturada em " + str(r["data_faturamento"])) if r["faturada"] else "Não faturada",str(r["sv"]))


class Notas(Lista):
    remover = staticmethod(e.excluir_nota)

    def __init__(self, contexto, alterou):
        super().__init__(contexto, "Notas", ("Número","Série","Emissão","Fornecedor","Valor","Itens",
                                            "Faturamento","Sem vínculo"), formatar, alterou)
        self.busca = QLineEdit()
        self.busca.setPlaceholderText("Buscar pelo número da nota")
        self.busca.setAccessibleName("Número da nota")
        self.busca.returnPressed.connect(self.atualizar)
        linha = QHBoxLayout()
        linha.addWidget(self.busca)
        linha.addWidget(botao("Buscar", self.atualizar))
        linha.addWidget(botao("Limpar", self.limpar))
        self.col.insertLayout(1, linha)
        self.comandos(("+ Nova nota",self.nova), ("Importar XML",self.importar),
                      ("Consultar NF-e",lambda: self.importar(True)), ("Abrir",lambda: self.selecionar(self.detalhes)),
                      ("Excluir",lambda: self.selecionar(self.excluir)))
        self.atualizar()

    def pergunta(self, row):
        return f"Excluir a nota {row['numero']} de {row['fornecedor']} e seus itens?"

    def limpar(self):
        self.busca.clear()
        self.atualizar()

    def atualizar(self):
        self.carregar(e.listar, self.busca.text())

    def detalhes(self, row):
        abrir(Detalhes(self, self.contexto, row["id"]), lambda: None)
        self.alterou()

    def nova(self):
        d = Nota(self, self.contexto)
        abrir(d, lambda: self.detalhes({"id":d.nid}))

    def importar(self, chave=False):
        if chave and not self.contexto[0].demonstracao:
            self.estado.setText("Consulta externa desativada. Use Importar XML.")
            return
        path = None if chave else escolher(self)
        if path or chave:
            d = Importar(self, self.contexto, path)
            abrir(d, lambda: self.detalhes({"id":d.nid}))
