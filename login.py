import tkinter as tk
from tkinter import messagebox
from ui import design_system as design
import hashlib
import secrets

from dados.usuarios.database import q, run


# ============================================================
# CORES
# ============================================================

FUNDO = design.PALETA["bg"]
BRANCO = design.PALETA["surface"]
TEXTO = design.PALETA["text"]
TEXTO_SECUNDARIO = design.PALETA["muted"]
PRINCIPAL = design.PALETA["primary"]
PRINCIPAL_HOVER = design.PALETA["primary_hover"]
BORDA = design.PALETA["border"]
PERIGO = design.PALETA["danger"]


# ============================================================
# CONFIGURAÇÕES
# ============================================================

ITERACOES = 600_000


# ============================================================
# FUNÇÕES DE AUTENTICAÇÃO
# ============================================================

def normalizar_usuario(usuario):
    return usuario.strip().lower()


def usuario_valido(usuario):
    if not usuario:
        return False

    if len(usuario) < 3:
        return False

    if len(usuario) > 30:
        return False

    permitido = usuario.replace("_", "").replace(".", "")

    return permitido.isalnum()


def gerar_senha(senha):
    salt = secrets.token_bytes(16)

    senha_hash = hashlib.pbkdf2_hmac(
        "sha256",
        senha.encode("utf-8"),
        salt,
        ITERACOES
    )

    return salt.hex(), senha_hash.hex()


def verificar_senha(senha, salt_hex, hash_hex):
    salt = bytes.fromhex(salt_hex)

    senha_hash = hashlib.pbkdf2_hmac(
        "sha256",
        senha.encode("utf-8"),
        salt,
        ITERACOES
    )

    return secrets.compare_digest(
        senha_hash.hex(),
        hash_hex
    )


def existem_usuarios():
    resultado = q(
        "SELECT COUNT(*) AS total FROM usuarios"
    )

    return resultado[0]["total"] > 0


def criar_usuario_admin(usuario, nome, senha):
    usuario = normalizar_usuario(usuario)

    salt, senha_hash = gerar_senha(senha)

    run(
        """
        INSERT INTO usuarios (
            usuario,
            nome,
            senha_hash,
            salt,
            perfil,
            estabelecimento,
            ativo
        )
        VALUES (?, ?, ?, ?, 'admin', 'geral', 1)
        """,
        (
            usuario,
            nome,
            senha_hash,
            salt
        )
    )


def autenticar(usuario, senha):
    usuario = normalizar_usuario(usuario)

    resultado = q(
        """
        SELECT *
        FROM usuarios
        WHERE usuario = ?
          AND ativo = 1
        """,
        (usuario,)
    )

    if not resultado:
        return None

    usuario_db = resultado[0]

    if verificar_senha(
        senha,
        usuario_db["salt"],
        usuario_db["senha_hash"]
    ):
        return usuario_db

    return None


# ============================================================
# ELEMENTOS VISUAIS
# ============================================================

def desenhar_retangulo_arredondado(
    canvas,
    x1,
    y1,
    x2,
    y2,
    raio,
    preenchimento
):
    itens = []

    itens.append(canvas.create_rectangle(
        x1 + raio,
        y1,
        x2 - raio,
        y2,
        fill=preenchimento,
        outline=""
    ))

    itens.append(canvas.create_rectangle(
        x1,
        y1 + raio,
        x2,
        y2 - raio,
        fill=preenchimento,
        outline=""
    ))

    itens.append(canvas.create_arc(
        x1,
        y1,
        x1 + raio * 2,
        y1 + raio * 2,
        start=90,
        extent=90,
        fill=preenchimento,
        outline=""
    ))

    itens.append(canvas.create_arc(
        x2 - raio * 2,
        y1,
        x2,
        y1 + raio * 2,
        start=0,
        extent=90,
        fill=preenchimento,
        outline=""
    ))

    itens.append(canvas.create_arc(
        x1,
        y2 - raio * 2,
        x1 + raio * 2,
        y2,
        start=180,
        extent=90,
        fill=preenchimento,
        outline=""
    ))

    itens.append(canvas.create_arc(
        x2 - raio * 2,
        y2 - raio * 2,
        x2,
        y2,
        start=270,
        extent=90,
        fill=preenchimento,
        outline=""
    ))

    return itens


def criar_botao(
    parent,
    texto,
    comando,
    largura=300,
    altura=42,
    cor=PRINCIPAL,
    cor_hover=PRINCIPAL_HOVER,
    cor_texto=BRANCO,
    fundo=BRANCO,
    raio=10
):
    canvas = tk.Canvas(
        parent,
        width=largura,
        height=altura,
        bg=fundo,
        highlightthickness=0,
        bd=0,
        cursor="hand2"
    )

    def desenhar(cor_atual):
        canvas.delete("all")

        desenhar_retangulo_arredondado(
            canvas,
            0,
            0,
            largura,
            altura,
            raio,
            cor_atual
        )

        canvas.create_text(
            largura / 2,
            altura / 2,
            text=texto,
            fill=cor_texto,
            font=("Segoe UI", 10, "bold")
        )

    desenhar(cor)

    canvas.bind(
        "<Enter>",
        lambda event: desenhar(cor_hover)
    )

    canvas.bind(
        "<Leave>",
        lambda event: desenhar(cor)
    )

    canvas.bind(
        "<Button-1>",
        lambda event: comando()
    )

    return canvas


def criar_card(parent, largura, altura):
    canvas = tk.Canvas(
        parent,
        width=largura,
        height=altura,
        bg=FUNDO,
        highlightthickness=0,
        bd=0
    )

    itens_fundo = desenhar_retangulo_arredondado(
        canvas,
        1,
        1,
        largura - 1,
        altura - 1,
        18,
        BRANCO
    )
    for item in itens_fundo:
        canvas.addtag_withtag("card-background", item)

    conteudo = tk.Frame(
        canvas,
        bg=BRANCO
    )

    janela_conteudo = canvas.create_window(
        largura / 2,
        altura / 2,
        window=conteudo,
        width=largura - 4,
        height=altura - 4
    )

    def redimensionar(event):
        canvas.delete("card-background")
        itens_fundo = desenhar_retangulo_arredondado(
            canvas,
            1,
            1,
            max(2, event.width - 1),
            max(2, event.height - 1),
            18,
            BRANCO
        )
        for item in itens_fundo:
            canvas.addtag_withtag("card-background", item)
        canvas.coords(janela_conteudo, event.width / 2, event.height / 2)
        canvas.itemconfigure(
            janela_conteudo,
            width=max(1, event.width - 4),
            height=max(1, event.height - 4),
        )

    canvas.bind("<Configure>", redimensionar, add="+")
    return canvas, conteudo


# ============================================================
# PRIMEIRO ADMINISTRADOR
# ============================================================

class TelaPrimeiroAdmin:

    def __init__(self, root, ao_concluir):

        self.root = root
        self.ao_concluir = ao_concluir

        self.janela = tk.Toplevel(root)

        self.janela.title("Configuração inicial")
        self.janela.geometry("560x700")
        self.janela.minsize(460, 580)
        self.janela.resizable(True, True)

        self.janela.configure(bg=FUNDO)

        self.janela.protocol(
            "WM_DELETE_WINDOW",
            self.fechar
        )

        self.criar_interface()
        design.configure_styles()

        self.centralizar()


    def centralizar(self):

        design.configurar_janela(self.janela, 560, 700, 460, 580)


    def criar_interface(self):

        header = tk.Frame(
            self.janela,
            bg=FUNDO
        )

        header.pack(
            fill="x",
            padx=44,
            pady=(30, 0)
        )

        tk.Label(
            header,
            text="Configuração inicial",
            bg=FUNDO,
            fg=TEXTO,
            font=("Segoe UI", 24, "bold")
        ).pack(anchor="w")

        tk.Label(
            header,
            text="Crie o primeiro administrador do sistema",
            bg=FUNDO,
            fg=TEXTO_SECUNDARIO,
            font=("Segoe UI", 10)
        ).pack(
            anchor="w",
            pady=(4, 0)
        )

        card, conteudo = criar_card(
            self.janela,
            450,
            430
        )

        card.pack(
            fill="both",
            expand=True,
            padx=44,
            pady=(24, 24)
        )

        formulario = tk.Frame(
            conteudo,
            bg=BRANCO
        )

        formulario.pack(
            fill="both",
            expand=True,
            padx=32,
            pady=28
        )

        self.criar_campo(
            formulario,
            "Nome",
            "Digite o nome do usuário"
        )

        self.nome = self.entrada

        self.criar_campo(
            formulario,
            "Usuário",
            "Digite o usuário"
        )

        self.usuario = self.entrada

        tk.Label(
            formulario,
            text="Use apenas letras, números, . ou _",
            bg=BRANCO,
            fg=TEXTO_SECUNDARIO,
            font=("Segoe UI", 8)
        ).pack(
            anchor="w",
            pady=(3, 12)
        )

        self.usuario.bind(
            "<KeyRelease>",
            self.atualizar_usuario
        )

        self.criar_campo(
            formulario,
            "Senha",
            "Digite a senha",
            senha=True
        )

        self.senha = self.entrada

        self.criar_campo(
            formulario,
            "Confirmar senha",
            "Digite novamente a senha",
            senha=True
        )

        self.confirmar = self.entrada

        btn = criar_botao(
            formulario,
            "Criar administrador",
            self.criar,
            largura=344,
            altura=42,
            fundo=BRANCO
        )

        btn.pack(
            fill="x",
            pady=(16, 0)
        )


    def criar_campo(
        self,
        parent,
        titulo,
        placeholder,
        senha=False
    ):

        tk.Label(
            parent,
            text=titulo,
            bg=BRANCO,
            fg=TEXTO,
            font=("Segoe UI", 9, "bold")
        ).pack(
            anchor="w"
        )

        entrada = tk.Entry(
            parent,
            bg=BRANCO,
            fg=TEXTO,
            relief="flat",
            bd=0,
            highlightthickness=1,
            highlightbackground=BORDA,
            highlightcolor=design.palette()["focus"],
            insertbackground=TEXTO,
            font=("Segoe UI", 10),
            show="*" if senha else ""
        )

        entrada.pack(
            fill="x",
            ipady=9,
            pady=(5, 0)
        )

        return_value = entrada

        self.entrada = return_value


    def atualizar_usuario(self, event=None):

        valor = self.usuario.get()

        normalizado = normalizar_usuario(valor)

        if valor != normalizado:

            posicao = self.usuario.index(tk.INSERT)

            self.usuario.delete(
                0,
                tk.END
            )

            self.usuario.insert(
                0,
                normalizado
            )

            self.usuario.icursor(
                min(
                    posicao,
                    len(normalizado)
                )
            )


    def criar(self):

        nome = self.nome.get().strip()

        usuario = normalizar_usuario(
            self.usuario.get()
        )

        senha = self.senha.get()

        confirmar = self.confirmar.get()

        if not nome or not usuario or not senha:

            messagebox.showwarning(
                "Campos obrigatórios",
                "Preencha todos os campos.",
                parent=self.janela
            )

            return

        if not usuario_valido(usuario):

            messagebox.showwarning(
                "Usuário inválido",
                "Use de 3 a 30 caracteres: letras, números, ponto (.) ou sublinhado (_).",
                parent=self.janela
            )

            self.usuario.focus()

            return

        if senha != confirmar:

            messagebox.showwarning(
                "Senha",
                "As senhas não coincidem.",
                parent=self.janela
            )

            return

        if len(senha) < 6:

            messagebox.showwarning(
                "Senha",
                "A senha deve ter pelo menos 6 caracteres.",
                parent=self.janela
            )

            return

        try:

            criar_usuario_admin(
                usuario,
                nome,
                senha
            )

        except Exception as erro:

            if "UNIQUE" in str(erro).upper():

                messagebox.showerror(
                    "Usuário existente",
                    "Este usuário já existe.",
                    parent=self.janela
                )

            else:

                messagebox.showerror(
                    "Erro",
                    "Não foi possível criar o administrador. Tente novamente. "
                    "Se o problema continuar, contate o suporte.",
                    parent=self.janela
                )

            return

        messagebox.showinfo(
            "Administrador criado",
            "Administrador criado com sucesso!",
            parent=self.janela
        )

        self.janela.destroy()

        self.ao_concluir()


    def fechar(self):

        resposta = messagebox.askyesno(
            "Sair",
            "A configuração inicial ainda não foi concluída.\n\nDeseja fechar o programa?",
            parent=self.janela
        )

        if resposta:
            self.root.destroy()


# ============================================================
# TELA DE LOGIN
# ============================================================

class TelaLogin:

    def __init__(self, root, ao_logar):

        self.root = root
        self.ao_logar = ao_logar

        self.janela = tk.Toplevel(root)

        self.janela.title("Login")
        self.janela.geometry("520x560")
        self.janela.minsize(440, 480)
        self.janela.resizable(True, True)

        self.janela.configure(bg=FUNDO)

        self.janela.protocol(
            "WM_DELETE_WINDOW",
            self.fechar
        )

        self.criar_interface()
        design.configure_styles()

        self.centralizar()


    def centralizar(self):

        design.configurar_janela(self.janela, 520, 560, 440, 480)


    def criar_interface(self):

        header = tk.Frame(
            self.janela,
            bg=FUNDO
        )

        header.pack(fill="x", padx=40, pady=(27, 0))

        tk.Label(
            header, text="▦", bg=design.PALETA["primary_soft"], fg=design.PALETA["primary"],
            font=("Segoe UI Symbol", 25, "bold"), width=2, height=1,
        ).pack(anchor="center", pady=(0, 12))

        tk.Label(
            header,
            text="Controle de estoque",
            bg=FUNDO,
            fg=TEXTO,
            font=("Segoe UI", 24, "bold")
        ).pack(anchor="center")

        tk.Label(
            header,
            text="Acesse o controle de estoque do seu estabelecimento",
            bg=FUNDO,
            fg=TEXTO_SECUNDARIO,
            font=("Segoe UI", 10)
        ).pack(anchor="center", pady=(4, 0))

        card, conteudo = criar_card(
            self.janela,
            440,
            300
        )

        card.pack(
            fill="both",
            expand=True,
            padx=40,
            pady=(20, 24)
        )

        formulario = tk.Frame(
            conteudo,
            bg=BRANCO
        )

        formulario.pack(
            fill="both",
            expand=True,
            padx=30,
            pady=28
        )

        tk.Label(
            formulario,
            text="♙  Usuário",
            bg=BRANCO,
            fg=TEXTO,
            font=("Segoe UI", 9, "bold")
        ).pack(
            anchor="w"
        )

        self.usuario = tk.Entry(
            formulario,
            bg=BRANCO,
            fg=TEXTO,
            relief="flat",
            bd=0,
            highlightthickness=1,
            highlightbackground=BORDA,
            highlightcolor=design.palette()["focus"],
            insertbackground=TEXTO,
            font=("Segoe UI", 10)
        )

        self.usuario.pack(
            fill="x",
            ipady=9,
            pady=(6, 18)
        )

        self.usuario.bind(
            "<KeyRelease>",
            self.atualizar_usuario
        )

        tk.Label(
            formulario,
            text="▣  Senha",
            bg=BRANCO,
            fg=TEXTO,
            font=("Segoe UI", 9, "bold")
        ).pack(
            anchor="w"
        )

        self.senha = tk.Entry(
            formulario,
            bg=BRANCO,
            fg=TEXTO,
            relief="flat",
            bd=0,
            highlightthickness=1,
            highlightbackground=BORDA,
            highlightcolor=design.palette()["focus"],
            insertbackground=TEXTO,
            font=("Segoe UI", 10),
            show="*"
        )

        self.senha.pack(
            fill="x",
            ipady=7,
            pady=(6, 22)
        )

        btn = criar_botao(
            formulario,
            "Entrar  →",
            self.entrar,
            largura=380,
            altura=48,
            fundo=BRANCO
        )

        btn.pack(
            fill="x"
        )

        self.usuario.focus_set()

        self.janela.bind(
            "<Return>",
            lambda event: self.entrar()
        )


    def atualizar_usuario(self, event=None):

        valor = self.usuario.get()

        normalizado = normalizar_usuario(valor)

        if valor != normalizado:

            posicao = self.usuario.index(tk.INSERT)

            self.usuario.delete(
                0,
                tk.END
            )

            self.usuario.insert(
                0,
                normalizado
            )

            self.usuario.icursor(
                min(
                    posicao,
                    len(normalizado)
                )
            )


    def entrar(self):

        usuario = normalizar_usuario(
            self.usuario.get()
        )

        senha = self.senha.get()

        if not usuario or not senha:

            messagebox.showwarning(
                "Login",
                "Informe usuário e senha.",
                parent=self.janela
            )

            return

        usuario_db = autenticar(
            usuario,
            senha
        )

        if usuario_db is None:

            messagebox.showerror(
                "Login",
                "Usuário ou senha inválidos.",
                parent=self.janela
            )

            self.senha.delete(
                0,
                tk.END
            )

            self.senha.focus()

            return

        self.janela.destroy()

        self.ao_logar(usuario_db)   

    def fechar(self):

        self.root.destroy()

# ============================================================
# INICIAR LOGIN
# ============================================================

def iniciar_login(root, ao_logar):

    if existem_usuarios():

        TelaLogin(
            root,
            ao_logar
        )
    else:

        TelaPrimeiroAdmin(
            root,
            lambda: TelaLogin(
                root,
                ao_logar
            )
        )
