"""Administração restrita ao escopo autorizado pelo serviço local."""
from dados.usuarios import servico
from .movimento import Itens
from .formulario import Formulario, abrir, confirmar
from .tema import botao, legenda


class Credenciais(Formulario):
    def __init__(self, pai, contexto, alvo=None):
        self.alvo = alvo
        escopo = servico.contexto(contexto[1])
        campos = []
        if not alvo:
            perfis = (("operador","Usuário comum"), ("admin","Administrador do estabelecimento"))
            if escopo == "geral":
                perfis += (("geral","Administrador geral"),)
            destinos = (escopo,) if escopo in ("hotel","restaurante") else ("hotel","restaurante","ambos")
            campos.extend((("nome","Nome",""),("usuario","Usuário",""),
                           ("perfil","Nível de acesso",perfis), ("destino","Estabelecimento",destinos)))
        campos.extend((("senha","Nova senha",""),("senha2","Confirmar senha","")))
        super().__init__(pai, "Redefinir senha" if alvo else "Novo usuário", contexto, campos)
        if alvo:
            self.form.insertRow(0, legenda(alvo["usuario"]))
        else:
            self.campos["perfil"].currentIndexChanged.connect(self.perfil)

    def perfil(self):
        self.campos["destino"].setEnabled(self.campos["perfil"].currentData() != "geral")

    def salvar(self, r):
        if r["senha"] != r["senha2"]:
            raise ValueError("As senhas não coincidem.")
        if self.alvo:
            self.iniciar(servico.redefinir_senha, self.alvo["id"], r["senha"])
        else:
            geral = r["perfil"] == "geral"
            self.iniciar(servico.criar, r["usuario"], r["nome"], r["senha"],
                         "admin" if geral else r["perfil"], "geral" if geral else r["destino"])


class Usuarios(Itens):
    def __init__(self, pai, contexto):
        super().__init__(pai, "Gerenciar usuários", contexto,
            ("ID","Nome","Usuário","Nível de acesso","Estabelecimento","Status"),
            lambda r: (str(r["id"]), r["nome"], r["usuario"],
                       "Administrador" if r["perfil"]=="admin" else "Usuário comum",
                       r["estabelecimento"], "Ativo" if r["ativo"] else "Inativo"))
        for nome, fn in (("+ Novo usuário", lambda: self.editar()),
                         ("Redefinir senha",lambda: self.selecionar(self.editar)),
                         ("Ativar",lambda: self.selecionar(lambda row: self.ativo(row,True))),
                         ("Desativar",lambda: self.selecionar(lambda row: self.ativo(row,False)))):
            self.acoes.addWidget(botao(nome,fn,nome.startswith("+")))
        self.atualizar()

    def atualizar(self, *_):
        self.iniciar(servico.listar, pronto=self.mostrar)

    def editar(self, alvo=None):
        abrir(Credenciais(self,self.contexto,alvo),self.atualizar)

    def ativo(self, row, ativo):
        acao = "Ativar" if ativo else "Desativar"
        if confirmar(self, f"{acao} {row['usuario']}?"):
            self.iniciar(servico.definir_ativo,row["id"],ativo,pronto=self.atualizar)
