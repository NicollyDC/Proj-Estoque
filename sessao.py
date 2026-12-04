class Sessao:
    def __init__(self):
        self.usuario_id = None
        self.usuario = None
        self.nome = None
        self.perfil = None
        self.estabelecimento = "ambos"
        self.estabelecimento_atual = None

    def iniciar(self, usuario):
        self.usuario_id = usuario["id"]
        self.usuario = usuario["usuario"]
        self.nome = usuario["nome"]
        self.perfil = usuario["perfil"]
        try:
            self.estabelecimento = usuario["estabelecimento"] or "ambos"
        except (KeyError, IndexError):
            self.estabelecimento = "geral" if self.perfil == "admin" else "ambos"
        self.estabelecimento_atual = None

    def encerrar(self):
        self.usuario_id = None
        self.usuario = None
        self.nome = None
        self.perfil = None
        self.estabelecimento = "ambos"
        self.estabelecimento_atual = None

    def esta_logado(self):
        return self.usuario_id is not None

    def tem_permissao(self, permissao):
        permissoes = {
            "admin": {
                "usuarios.visualizar",
                "usuarios.criar",
                "usuarios.ativar",
                "usuarios.desativar",
                "usuarios.redefinir_senha",
                "produtos.alterar_destinacao",
                "produtos.alterar_preco_venda",
            },

            "operador": {
            },
        }

        if not self.esta_logado():
            return False
        if self.perfil == "admin" and self.estabelecimento == "geral":
            return True
        if (
            self.perfil == "admin"
            and permissao.startswith("usuarios.")
            and permissao in permissoes["admin"]
        ):
            return True
        return (
            self.perfil == "admin"
            and self.estabelecimento_atual == self.estabelecimento
            and permissao in permissoes["admin"]
        )

    def tem_acesso_estabelecimento(self, estabelecimento):
        if not self.esta_logado():
            return False
        if self.perfil == "admin" and self.estabelecimento == "geral":
            return True
        return self.estabelecimento in {estabelecimento, "ambos"}

    def selecionar_estabelecimento(self, estabelecimento):
        if not self.tem_acesso_estabelecimento(estabelecimento):
            return False
        self.estabelecimento_atual = estabelecimento
        return True

    def rotulo_perfil(self):
        if self.perfil == "admin":
            if self.estabelecimento == "geral":
                return "Administrador geral"
            nome = "Hotel" if self.estabelecimento == "hotel" else "Restaurante"
            return f"Administrador do {nome}"
        if self.estabelecimento == "hotel":
            return "Usuário comum · Hotel"
        if self.estabelecimento == "restaurante":
            return "Usuário comum · Restaurante"
        return "Usuário comum · Hotel e Restaurante"


sessao = Sessao()
