"""Autenticação local. A sessão só existe em memória."""
from contextlib import closing
from PySide6.QtCore import Qt, Slot
from PySide6.QtWidgets import (QWidget, QMainWindow, QHBoxLayout, QVBoxLayout,
    QLabel, QLineEdit, QDialog)
from dados.usuarios import servico
from sessao import Sessao
from .cenario import leitura
from .janela import Janela
from .tarefas import Tarefa
from .tema import botao, cartao, titulo, legenda, aviso_erro


def consultar(arquivo, funcao, *args):
    with closing(leitura(arquivo)) as con:
        return funcao(*args, consultar=lambda sql, p=(): con.execute(sql, p).fetchall())


def autenticar(cancelada, parcial, arquivo, nome, senha):
    row = consultar(arquivo, servico.autenticar, nome, senha)
    if row is not None:
        return {k: row[k] for k in ("id", "nome", "usuario", "perfil", "estabelecimento") if k in row.keys()}


def cadastrar(cancelada, parcial, usuario, nome, senha):
    servico.criar_usuario_admin(usuario, nome, senha)


class Acesso(QMainWindow):
    def __init__(self, arquivos, usuarios, *, primeiro=False):
        self.primeiro = primeiro
        super().__init__()
        self.arquivos, self.usuarios = arquivos, usuarios
        self.sessao = Sessao()
        self.janela = self.tarefa = None
        self.setWindowTitle("Controle de estoque")
        self.login()

    @Slot(object)
    def criado(self, _):
        self.finalizar()
        self.primeiro = False
        self.login()

    def pagina(self, largura, altura):
        w = QWidget()
        w.setObjectName("acesso")
        self.setCentralWidget(w)
        tela = self.screen().availableGeometry()
        self.resize(min(largura, tela.width()), min(altura, tela.height()-40))
        self.move(self.screen().availableGeometry().center() - self.rect().center())
        return QVBoxLayout(w)

    def login(self):
        self.sessao.encerrar()
        layout = self.pagina(650, 620 if self.primeiro else 465)
        caixa, form = cartao(34)
        caixa.setFixedWidth(min(520, self.width()-30))
        form.addWidget(titulo("Controle de estoque"))
        if self.primeiro:
            form.addWidget(legenda("Primeiro acesso · Cadastre o administrador geral"))
            self.nome = QLineEdit()
            self.nome.setAccessibleName("Nome completo")
            form.addWidget(QLabel("Nome completo"))
            form.addWidget(self.nome)
        else:
            form.addWidget(legenda("Acesse o controle de estoque do seu estabelecimento"))
        self.usuario, self.senha = QLineEdit(), QLineEdit()
        for campo, texto in ((self.usuario, "Usuário"), (self.senha, "Senha")):
            label = QLabel("<b>" + texto + "</b>")
            label.setBuddy(campo)
            campo.setAccessibleName(texto)
            form.addWidget(label)
            form.addWidget(campo)
        self.senha.setEchoMode(QLineEdit.Password)
        self.usuario.returnPressed.connect(self.senha.setFocus)
        if self.primeiro:
            self.confirmar = QLineEdit()
            self.confirmar.setEchoMode(QLineEdit.Password)
            self.confirmar.setAccessibleName("Confirmar senha")
            form.addWidget(QLabel("Confirmar senha"))
            form.addWidget(self.confirmar)
            self.senha.returnPressed.connect(self.confirmar.setFocus)
            self.confirmar.returnPressed.connect(self.entrar)
        else:
            self.senha.returnPressed.connect(self.entrar)
        self.erro = legenda("")
        self.erro.hide()
        form.addWidget(self.erro)
        self.enviar = botao("Criar administrador" if self.primeiro else "Entrar", self.entrar, True)
        form.addWidget(self.enviar)
        layout.addWidget(caixa, alignment=Qt.AlignCenter)
        self.usuario.setFocus()

    def entrar(self):
        if self.tarefa:
            return
        if not self.usuario.text().strip() or not self.senha.text():
            self.erro.setText("Informe usuário e senha.")
            self.erro.show()
            return
        if self.primeiro:
            if self.confirmar.text() != self.senha.text():
                self.erro.setText("As senhas não coincidem.")
                self.erro.show()
                return
            self.tarefa = Tarefa(self, cadastrar, self.usuario.text(), self.nome.text(), self.senha.text())
            self.confirmar.clear()
        else:
            self.tarefa = Tarefa(self, autenticar, self.usuarios, self.usuario.text(), self.senha.text())
        self.senha.clear()
        self.erro.hide()
        self.centralWidget().setEnabled(False)
        self.tarefa.pronto.connect(self.criado if self.primeiro else self.resultado)
        self.tarefa.falha.connect(self.falha)
        self.tarefa.start()

    @Slot(str)
    def falha(self, mensagem):
        if self.primeiro:
            self.resultado(None, mensagem)
            return
        self.resultado(None, "Banco de usuários indisponível.")

    @Slot(object)
    def resultado(self, row, erro="Usuário ou senha inválidos."):
        if self.tarefa is None:
            return
        self.finalizar()
        self.centralWidget().setEnabled(True)
        if not row:
            self.erro.setText(erro)
            self.erro.show()
            self.senha.setFocus()
            return
        self.sessao.iniciar(row)
        layout = self.pagina(1100, 740)
        layout.setContentsMargins(74 if self.width() >= 1000 else 20, 18,
                                  74 if self.width() >= 1000 else 20, 18)
        layout.addStretch(1)
        topo = QHBoxLayout()
        topo.addWidget(titulo("Controle de estoque"), 1)
        identidade = legenda(self.sessao.nome + "   ·   " + self.sessao.rotulo_perfil())
        identidade.setWordWrap(False)
        topo.addWidget(identidade)
        layout.addLayout(topo)
        layout.addWidget(legenda("Selecione o estabelecimento para continuar"))
        layout.addStretch(1)
        layout.addWidget(QLabel("<h3>Estabelecimentos</h3>"))
        cards = QHBoxLayout()
        cards.setSpacing(26)
        self.opcoes = {}
        for chave in self.arquivos:
            if not self.sessao.tem_acesso_estabelecimento(chave):
                continue
            caixa, col = cartao(26)
            caixa.setMinimumHeight(190)
            col.addWidget(titulo(chave.capitalize()))
            col.addWidget(legenda("Controle de estoque do " + chave))
            col.addStretch()
            b = botao("Abrir " + chave, lambda _, c=chave: self.abrir(c))
            b.setObjectName("abrir")
            b.setMinimumWidth(170)
            self.opcoes[chave] = b
            col.addWidget(b, alignment=Qt.AlignLeft)
            cards.addWidget(caixa, 1)
        layout.addLayout(cards, 4)
        layout.addSpacing(32)
        self.sair = botao("Sair", self.login)
        self.sair.setObjectName("sair")
        self.sair.setMinimumWidth(100)
        layout.addWidget(self.sair, alignment=Qt.AlignCenter)
        if self.sessao.tem_permissao("usuarios.visualizar"):
            layout.addWidget(botao("Gerenciar usuários", self.listar), alignment=Qt.AlignCenter)
        layout.addStretch(2)
        if self.opcoes:
            next(iter(self.opcoes.values())).setFocus()

    def listar(self):
        from .operacoes import BasesLocais
        if not self.sessao.tem_permissao("usuarios.visualizar"):
            return
        if isinstance(self.arquivos, BasesLocais):
            from .usuarios import Usuarios
            from .formulario import abrir
            abrir(Usuarios(self.janela or self, (self.arquivos, self.sessao, None)), lambda: None)
            return
        try:
            rows = consultar(self.usuarios, servico.listar, self.sessao, servico.contexto(self.sessao))
        except Exception:
            aviso_erro(self.janela or self, "Consulta de usuários indisponível.")
            return
        d = QDialog(self.janela or self)
        d.setWindowTitle("Usuários — somente leitura")
        from .consulta import grade
        colunas = ("Nome", "Usuário", "Perfil", "Estabelecimento", "Ativo")
        t = grade(d, "Usuários", list(enumerate(colunas)),
                  lambda row: tuple(map(str, tuple(row)[1:])))
        t.model().substituir(rows)
        t.horizontalHeader().setMinimumSectionSize(125)
        QVBoxLayout(d).addWidget(t)
        d.resize(680, 420)
        d.exec()
        d.deleteLater()

    def abrir(self, chave):
        if self.janela or chave not in self.arquivos or not self.sessao.selecionar_estabelecimento(chave):
            return
        self.janela = Janela(self.arquivos, self.sessao, painel=True)
        self.janela.usuarios.connect(self.listar)
        self.janela.voltar.connect(self.voltar)
        self.janela.showMaximized()
        self.hide()

    def voltar(self):
        self.show()
        self.janela.deleteLater()
        self.janela = None

    def finalizar(self):
        if self.tarefa:
            self.tarefa.encerrar()
            self.tarefa.args = ()
            self.tarefa.deleteLater()
            self.tarefa = None

    def closeEvent(self, event):
        self.finalizar()
        if self.janela:
            self.janela.close()
        self.sessao.encerrar()
        super().closeEvent(event)
