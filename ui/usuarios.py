import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

from dados.usuarios.database import q, run
from login import gerar_senha, usuario_valido, normalizar_usuario
from sessao import sessao
from ui import design_system as design


# ============================================================
# CORES
# ============================================================

FUNDO = design.PALETA["bg"]
BRANCO = design.PALETA["surface"]

TEXTO = design.PALETA["text"]
SECUNDARIO = design.PALETA["muted"]

BORDA = design.PALETA["border"]

AZUL = design.PALETA["primary"]
AZUL_HOVER = design.PALETA["primary_hover"]

VERMELHO = design.PALETA["danger"]

CINZA = design.PALETA["surface2"]
CINZA_HOVER = design.PALETA["danger_soft"]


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
    itens = [canvas.create_rectangle(
        x1 + raio,
        y1,
        x2 - raio,
        y2,
        fill=preenchimento,
        outline=""
    )]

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
    largura=150,
    altura=40,
    cor=AZUL,
    hover=AZUL_HOVER,
    texto_cor=BRANCO,
    fundo=FUNDO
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

    raio = 9

    def aparencia():
        p = design.palette()
        if texto in {"Ativar", "Criar usuário"}:
            return p["success"], p["success"], p["button_text"], "success"
        if texto == "Desativar":
            return p["danger_action"], p["danger_hover"], p["danger_button_text"], "danger"
        if texto == "+ Novo usuário":
            return p["primary"], p["primary_hover"], p["button_text"], "primary"
        return p["surface"], p["surface2"], p["text"], "neutral"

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

        _, _, _, tipo = aparencia()
        for item in canvas.find_withtag("botao"):
            canvas.addtag_withtag(f"theme-{tipo}", item)

        canvas.create_text(
            largura / 2,
            altura / 2,
            text=texto,
            fill=aparencia()[2],
            font=("Segoe UI", 9, "bold"),
            tags=(f"button-label-{aparencia()[3]}",)
        )

    desenhar(cor)

    canvas.bind(
        "<Enter>",
        lambda event: desenhar(aparencia()[1])
    )

    canvas.bind(
        "<Leave>",
        lambda event: desenhar(aparencia()[0])
    )

    canvas.bind(
        "<Button-1>",
        lambda event: comando()
    )

    return canvas


def criar_card(parent, largura, altura, raio=14):

    canvas = tk.Canvas(
        parent,
        width=largura,
        height=altura,
        bg=FUNDO,
        highlightthickness=0,
        bd=0
    )

    itens = desenhar_retangulo_arredondado(
        canvas,
        1,
        1,
        largura - 1,
        altura - 1,
        raio,
        BRANCO
    )

    conteudo = tk.Frame(
        canvas,
        bg=BRANCO
    )

    for item in itens:
        canvas.addtag_withtag("card-background", item)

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
            canvas, 1, 1, event.width - 1, event.height - 1, raio, BRANCO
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
# GERENCIAR USUÁRIOS
# ============================================================

class JanelaUsuarios:

    def __init__(self, parent):

        self.estabelecimento_contexto = (
            sessao.estabelecimento
            if sessao.estabelecimento in {"hotel", "restaurante"}
            else sessao.estabelecimento_atual
        )

        self.janela = tk.Toplevel(parent)

        self.janela.title("Gerenciar usuários")
        self.janela.geometry("780x520")
        self.janela.resizable(True, True)
        self.janela.minsize(640, 460)

        self.janela.configure(
            bg=FUNDO
        )

        self.janela.transient(parent)
        self.janela.grab_set()

        self.criar_interface()
        design.configure_styles()
        self.carregar_usuarios()

        self.centralizar()

    # --------------------------------------------------------
    # CENTRALIZAR
    # --------------------------------------------------------

    def centralizar(self):

        self.janela.update_idletasks()

        largura = 780
        altura = 520

        tela_largura = self.janela.winfo_screenwidth()
        tela_altura = self.janela.winfo_screenheight()

        x = (tela_largura - largura) // 2
        y = (tela_altura - altura) // 2

        self.janela.geometry(
            f"{largura}x{altura}+{x}+{y}"
        )

    # --------------------------------------------------------
    # INTERFACE
    # --------------------------------------------------------

    def criar_interface(self):

        # Cabeçalho
        header = tk.Frame(
            self.janela,
            bg=FUNDO
        )

        header.pack(
            fill="x",
            padx=35,
            pady=(25, 0)
        )

        tk.Label(
            header,
            text="Gerenciar usuários",
            bg=FUNDO,
            fg=TEXTO,
            font=("Segoe UI", 21, "bold")
        ).pack(anchor="w")

        tk.Label(
            header,
            text="Gerencie os acessos ao sistema.",
            bg=FUNDO,
            fg=SECUNDARIO,
            font=("Segoe UI", 9)
        ).pack(
            anchor="w",
            pady=(3, 0)
        )

        # Card da tabela
        card, conteudo = criar_card(
            self.janela,
            710,
            300,
            raio=14
        )

        card.pack(
            fill="both",
            expand=True,
            padx=35,
            pady=(20, 15)
        )

        # Estilo da tabela
        style = ttk.Style(self.janela)

        style.configure(
            "Usuarios.Treeview",
            background=BRANCO,
            fieldbackground=BRANCO,
            foreground=TEXTO,
            rowheight=34,
            font=("Segoe UI", 9),
            borderwidth=0
        )

        style.configure(
            "Usuarios.Treeview.Heading",
            background=design.PALETA["surface2"],
            foreground=SECUNDARIO,
            font=("Segoe UI", 9, "bold"),
            padding=7,
            relief="flat"
        )

        style.map(
            "Usuarios.Treeview",
            background=[
                ("selected", "#DBEAFE")
            ],
            foreground=[
                ("selected", TEXTO)
            ]
        )

        colunas = (
            "id",
            "nome",
            "usuario",
            "perfil",
            "estabelecimento",
            "status"
        )

        tabela_frame = tk.Frame(
            conteudo,
            bg=BRANCO
        )

        tabela_frame.pack(
            fill="both",
            expand=True,
            padx=12,
            pady=12
        )

        self.tabela = ttk.Treeview(
            tabela_frame,
            columns=colunas,
            show="headings",
            style="Usuarios.Treeview",
            selectmode="browse"
        )

        configuracoes = {
            "id": ("ID", 45, "center"),
            "nome": ("Nome", 245, "w"),
            "usuario": ("Usuário", 165, "w"),
            "perfil": ("Perfil", 185, "w"),
            "estabelecimento": ("Estabelecimento", 150, "w"),
            "status": ("Status", 90, "center")
        }

        for coluna, (titulo, _largura, _ancora) in configuracoes.items():

            self.tabela.heading(
                coluna,
                text=titulo
            )

        scrollbar = ttk.Scrollbar(
            tabela_frame,
            orient="vertical",
            command=self.tabela.yview
        )
        scrollbar_horizontal = ttk.Scrollbar(
            tabela_frame,
            orient="horizontal",
            command=self.tabela.xview
        )
        self.tabela.configure(
            yscrollcommand=scrollbar.set,
            xscrollcommand=scrollbar_horizontal.set
        )
        design.configurar_treeview_responsivo(
            self.tabela,
            tabela_frame,
            [(coluna, valores[1], 42 if coluna == "id" else max(60, int(valores[1] * 0.5)))
             for coluna, valores in configuracoes.items()],
            scrollbar,
            scrollbar_horizontal,
        )

        # Botões
        botoes = tk.Frame(
            self.janela,
            bg=FUNDO
        )

        botoes.pack(
            fill="x",
            padx=35
        )

        criar_botao(
            botoes,
            "+ Novo usuário",
            self.novo_usuario,
            largura=140,
            altura=40,
            fundo=FUNDO
        ).pack(
            side="left"
        )

        criar_botao(
            botoes,
            "Ativar",
            self.ativar_usuario,
            largura=82,
            altura=40,
            cor=CINZA,
            hover=CINZA_HOVER,
            texto_cor=TEXTO,
            fundo=FUNDO
        ).pack(
            side="left",
            padx=(7, 0)
        )

        criar_botao(
            botoes,
            "Desativar",
            self.desativar_usuario,
            largura=98,
            altura=40,
            cor=CINZA,
            hover=design.PALETA["danger_soft"],
            texto_cor=VERMELHO,
            fundo=FUNDO
        ).pack(
            side="left",
            padx=(7, 0)
        )

        criar_botao(
            botoes,
            "Redefinir senha",
            self.redefinir_senha,
            largura=125,
            altura=40,
            cor=CINZA,
            hover=CINZA_HOVER,
            texto_cor=TEXTO,
            fundo=FUNDO
        ).pack(
            side="left",
            padx=(7, 0)
        )

        criar_botao(
            botoes,
            "Fechar",
            self.janela.destroy,
            largura=78,
            altura=40,
            cor=BRANCO,
            hover=CINZA_HOVER,
            texto_cor=TEXTO,
            fundo=FUNDO
        ).pack(
            side="right"
        )

    # --------------------------------------------------------
    # SELEÇÃO
    # --------------------------------------------------------

    def usuario_selecionado(self):

        selecionado = self.tabela.selection()

        if not selecionado:

            messagebox.showwarning(
                "Usuário",
                "Selecione um usuário.",
                parent=self.janela
            )

            return None

        return self.tabela.item(
            selecionado[0]
        )["values"]

    # --------------------------------------------------------
    # LISTAGEM
    # --------------------------------------------------------

    def carregar_usuarios(self):

        self.tabela.delete(
            *self.tabela.get_children()
        )

        sql = """
            SELECT id, nome, usuario, perfil, estabelecimento, ativo
            FROM usuarios
        """
        parametros = ()
        if self.estabelecimento_contexto and self.estabelecimento_contexto != "geral":
            sql += " WHERE estabelecimento = ?"
            parametros = (self.estabelecimento_contexto,)
        sql += " ORDER BY nome"

        for usuario in q(sql, parametros):

            self.tabela.insert(
                "",
                "end",
                values=(
                    usuario["id"],
                    usuario["nome"],
                    usuario["usuario"],
                    "Administrador" if usuario["perfil"] == "admin" else "Usuário comum",
                    {
                        "geral": "Todos os estabelecimentos",
                        "hotel": "Hotel",
                        "restaurante": "Restaurante",
                        "ambos": "Hotel e Restaurante",
                    }.get(usuario["estabelecimento"], "Não definido"),
                    "Ativo"
                    if usuario["ativo"]
                    else "Inativo"
                )
            )

    # --------------------------------------------------------
    # NOVO
    # --------------------------------------------------------

    def novo_usuario(self):

        if not sessao.tem_permissao(
            "usuarios.criar"
        ):

            messagebox.showwarning(
                "Acesso negado",
                "Você não tem permissão para criar usuários.",
                parent=self.janela
            )

            return

        JanelaNovoUsuario(
            self,
            self.carregar_usuarios
        )

    # --------------------------------------------------------
    # DESATIVAR
    # --------------------------------------------------------

    def desativar_usuario(self):

        if not sessao.tem_permissao(
            "usuarios.desativar"
        ):

            messagebox.showwarning(
                "Acesso negado",
                "Você não tem permissão para desativar usuários.",
                parent=self.janela
            )

            return

        dados = self.usuario_selecionado()

        if not dados:
            return

        usuario_id = int(dados[0])
        usuario = dados[2]
        perfil = dados[3].lower()
        estabelecimento_label = dados[4]
        estabelecimento = {
            "Todos os estabelecimentos": "geral",
            "Hotel": "hotel",
            "Restaurante": "restaurante",
            "Hotel e Restaurante": "ambos",
        }.get(estabelecimento_label, "ambos")
        status = dados[5]
        perfil = "admin" if perfil == "administrador" else "operador"

        if usuario_id == sessao.usuario_id:

            messagebox.showwarning(
                "Operação não permitida",
                "Você não pode desativar o próprio usuário.",
                parent=self.janela
            )

            return

        if status == "Inativo":

            messagebox.showinfo(
                "Usuário",
                "Este usuário já está inativo.",
                parent=self.janela
            )

            return

        if perfil == "admin":

            total = q(
                """
                SELECT COUNT(*) AS total
                FROM usuarios
                WHERE perfil = 'admin' AND estabelecimento = ?
                AND ativo = 1
                """,
                (estabelecimento,)
            )[0]["total"]

            if total <= 1:

                messagebox.showwarning(
                    "Operação não permitida",
                    "O sistema precisa ter pelo menos "
                    "um administrador ativo.",
                    parent=self.janela
                )

                return

        if not messagebox.askyesno(
            "Desativar usuário",
            f"Deseja desativar '{usuario}'?",
            parent=self.janela
        ):
            return

        run(
            "UPDATE usuarios SET ativo = 0 WHERE id = ?",
            (usuario_id,)
        )

        self.carregar_usuarios()

    # --------------------------------------------------------
    # ATIVAR
    # --------------------------------------------------------

    def ativar_usuario(self):

        if not sessao.tem_permissao(
            "usuarios.ativar"
        ):

            messagebox.showwarning(
                "Acesso negado",
                "Você não tem permissão para ativar usuários.",
                parent=self.janela
            )

            return

        dados = self.usuario_selecionado()

        if not dados:
            return

        usuario_id = int(dados[0])
        usuario = dados[2]

        if dados[5] == "Ativo":

            messagebox.showinfo(
                "Usuário",
                "Este usuário já está ativo.",
                parent=self.janela
            )

            return

        if not messagebox.askyesno(
            "Ativar usuário",
            f"Deseja ativar '{usuario}'?",
            parent=self.janela
        ):
            return

        run(
            "UPDATE usuarios SET ativo = 1 WHERE id = ?",
            (usuario_id,)
        )

        self.carregar_usuarios()

    # --------------------------------------------------------
    # REDEFINIR SENHA
    # --------------------------------------------------------

    def redefinir_senha(self):

        if not sessao.tem_permissao(
            "usuarios.redefinir_senha"
        ):

            messagebox.showwarning(
                "Acesso negado",
                "Você não tem permissão para redefinir senhas.",
                parent=self.janela
            )

            return

        dados = self.usuario_selecionado()

        if not dados:
            return

        usuario_id = int(dados[0])
        usuario = dados[2]

        if dados[5] == "Inativo":

            messagebox.showwarning(
                "Usuário",
                "Não é possível redefinir a senha "
                "de um usuário inativo.",
                parent=self.janela
            )

            return

        senha = simpledialog.askstring(
            "Redefinir senha",
            f"Nova senha para '{usuario}':",
            show="*",
            parent=self.janela
        )

        if senha is None:
            return

        if len(senha) < 6:

            messagebox.showwarning(
                "Senha",
                "A senha deve ter pelo menos 6 caracteres.",
                parent=self.janela
            )

            return

        confirmar = simpledialog.askstring(
            "Redefinir senha",
            "Confirme a nova senha:",
            show="*",
            parent=self.janela
        )

        if confirmar != senha:

            messagebox.showwarning(
                "Senha",
                "As senhas não coincidem.",
                parent=self.janela
            )

            return

        salt, senha_hash = gerar_senha(senha)

        run(
            """
            UPDATE usuarios
            SET senha_hash = ?, salt = ?
            WHERE id = ?
            """,
            (
                senha_hash,
                salt,
                usuario_id
            )
        )

        messagebox.showinfo(
            "Senha",
            "Senha redefinida com sucesso.",
            parent=self.janela
        )


# ============================================================
# NOVO USUÁRIO
# ============================================================

class JanelaNovoUsuario:

    def __init__(self, parent, ao_salvar):

        self.ao_salvar = ao_salvar
        self.estabelecimento_contexto = getattr(
            parent, "estabelecimento_contexto", None
        ) or (
            sessao.estabelecimento
            if sessao.estabelecimento in {"hotel", "restaurante"}
            else sessao.estabelecimento_atual
        )

        self.janela = tk.Toplevel(
            parent.janela
        )

        self.janela.title("Novo usuário")
        self.janela.geometry("440x590")
        self.janela.minsize(420, 560)
        self.janela.resizable(True, True)

        self.janela.configure(
            bg=FUNDO
        )

        self.janela.transient(
            parent.janela
        )

        self.janela.grab_set()

        self.criar_interface()
        design.configure_styles()

        self.centralizar()

    # --------------------------------------------------------
    # CENTRALIZAR
    # --------------------------------------------------------

    def centralizar(self):

        self.janela.update_idletasks()

        largura = max(420, min(440, self.janela.winfo_screenwidth() - 40))
        altura = max(560, min(590, self.janela.winfo_screenheight() - 80))

        tela_largura = self.janela.winfo_screenwidth()
        tela_altura = self.janela.winfo_screenheight()

        x = (tela_largura - largura) // 2
        y = (tela_altura - altura) // 2

        self.janela.geometry(
            f"{largura}x{altura}+{x}+{y}"
        )

    # --------------------------------------------------------
    # INTERFACE
    # --------------------------------------------------------

    def criar_interface(self):

        header = tk.Frame(
            self.janela,
            bg=FUNDO
        )

        header.pack(
            fill="x",
            padx=35,
            pady=(25, 0)
        )

        tk.Label(
            header,
            text="Novo usuário",
            bg=FUNDO,
            fg=TEXTO,
            font=("Segoe UI", 21, "bold")
        ).pack(anchor="w")

        tk.Label(
            header,
            text="Crie um novo acesso ao sistema.",
            bg=FUNDO,
            fg=SECUNDARIO,
            font=("Segoe UI", 9)
        ).pack(
            anchor="w",
            pady=(3, 0)
        )

        card, conteudo = criar_card(
            self.janela,
            370,
            415,
            raio=14
        )

        card.pack(
            fill="both",
            expand=True,
            padx=35,
            pady=(18, 12)
        )

        form = tk.Frame(
            conteudo,
            bg=BRANCO
        )

        form.pack(
            fill="both",
            expand=True,
            padx=24,
            pady=20
        )

        self.nome = self.campo(
            form,
            "Nome completo"
        )

        self.usuario = self.campo(
            form,
            "Nome de usuário"
        )

        self.usuario.bind(
            "<KeyRelease>",
            self.normalizar_usuario
        )

        tk.Label(
            form,
            text="Letras, números, ponto ou _",
            bg=BRANCO,
            fg=SECUNDARIO,
            font=("Segoe UI", 8)
        ).pack(
            anchor="w",
            pady=(0, 8)
        )

        self.senha = self.campo(
            form,
            "Senha",
            show="*"
        )

        tk.Label(
            form,
            text="Nível de acesso",
            bg=BRANCO,
            fg=TEXTO,
            font=("Segoe UI", 9, "bold")
        ).pack(
            anchor="w",
            pady=(0, 5)
        )

        self.perfil = ttk.Combobox(
            form,
            state="readonly",
            values=(
                ("Usuário comum", "Administrador do estabelecimento")
                if self.estabelecimento_contexto != "geral"
                else (
                    "Usuário comum",
                    "Administrador do estabelecimento",
                    "Administrador geral",
                )
            ),
            font=("Segoe UI", 9)
        )

        self.perfil.set("Usuário comum")

        self.perfil.pack(
            fill="x",
            ipady=3
        )

        tk.Label(
            form,
            text="Estabelecimento",
            bg=BRANCO,
            fg=TEXTO,
            font=("Segoe UI", 9, "bold")
        ).pack(anchor="w", pady=(10, 0))

        if self.estabelecimento_contexto in {"hotel", "restaurante"}:
            self.estabelecimento = ttk.Combobox(
                form, state="readonly", values=(self.estabelecimento_contexto,),
                font=("Segoe UI", 9)
            )
            self.estabelecimento.set(self.estabelecimento_contexto)
        else:
            self.estabelecimento = ttk.Combobox(
                form, state="readonly",
                values=("hotel", "restaurante", "ambos"),
                font=("Segoe UI", 9)
            )
            self.estabelecimento.set("hotel")

        self.estabelecimento.pack(fill="x", ipady=3)

        self.perfil.bind("<<ComboboxSelected>>", self.atualizar_estabelecimento)
        self.atualizar_estabelecimento()

        criar_botao(
            self.janela,
            "Criar usuário",
            self.salvar,
            largura=370,
            altura=42,
            fundo=FUNDO
        ).pack(
            pady=(12, 0)
        )

    # --------------------------------------------------------
    # CAMPO
    # --------------------------------------------------------

    def campo(
        self,
        parent,
        titulo,
        show=None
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
            relief="solid",
            bd=1,
            highlightthickness=1,
            highlightbackground=BORDA,
            highlightcolor=design.palette()["focus"],
            insertbackground=TEXTO,
            font=("Segoe UI", 10),
            show=show or ""
        )

        entrada.pack(
            fill="x",
            ipady=6,
            pady=(5, 10)
        )

        return entrada

    # --------------------------------------------------------
    # NORMALIZAR USUÁRIO
    # --------------------------------------------------------

    def normalizar_usuario(self, event=None):

        valor = self.usuario.get()

        normalizado = normalizar_usuario(
            valor
        )

        if valor == normalizado:
            return

        posicao = self.usuario.index(
            tk.INSERT
        )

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

    def atualizar_estabelecimento(self, _event=None):
        perfil = self.perfil.get()
        if perfil == "Administrador geral":
            self.estabelecimento.set("geral")
            self.estabelecimento.configure(state="disabled")
        elif self.estabelecimento_contexto in {"hotel", "restaurante"}:
            self.estabelecimento.set(self.estabelecimento_contexto)
            self.estabelecimento.configure(state="disabled")
        else:
            self.estabelecimento.configure(state="readonly")

    # --------------------------------------------------------
    # SALVAR
    # --------------------------------------------------------

    def salvar(self):

        nome = self.nome.get().strip()

        usuario = normalizar_usuario(
            self.usuario.get()
        )

        senha = self.senha.get()

        perfil_exibido = self.perfil.get()
        estabelecimento = self.estabelecimento.get()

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
                "Use de 3 a 30 caracteres: letras, números, "
                "ponto (.) ou sublinhado (_).",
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

        perfis = {
            "Usuário comum": "operador",
            "Administrador do estabelecimento": "admin",
            "Administrador geral": "admin",
        }
        perfil = perfis.get(perfil_exibido)
        if perfil is None:
            return

        estabelecimentos = {"hotel", "restaurante", "ambos", "geral"}
        if estabelecimento not in estabelecimentos:
            messagebox.showwarning(
                "Estabelecimento obrigatório",
                "Selecione o estabelecimento ao qual o usuário terá acesso.",
                parent=self.janela,
            )
            return
        if perfil_exibido == "Administrador geral":
            estabelecimento = "geral"
        elif self.estabelecimento_contexto in {"hotel", "restaurante"}:
            estabelecimento = self.estabelecimento_contexto
        elif perfil == "admin" and estabelecimento == "ambos":
            messagebox.showwarning(
                "Estabelecimento inválido",
                "Um administrador deve ser vinculado a apenas um estabelecimento.",
                parent=self.janela,
            )
            return

        if q(
            "SELECT id FROM usuarios WHERE usuario = ?",
            (usuario,)
        ):

            messagebox.showerror(
                "Usuário existente",
                "Este usuário já está cadastrado.",
                parent=self.janela
            )

            return

        salt, senha_hash = gerar_senha(
            senha
        )

        run(
            """
            INSERT INTO usuarios
            (usuario, nome, senha_hash, salt, perfil, estabelecimento, ativo)
            VALUES (?, ?, ?, ?, ?, ?, 1)
            """,
            (
                usuario,
                nome,
                senha_hash,
                salt,
                perfil,
                estabelecimento,
            )
        )

        messagebox.showinfo(
            "Usuário criado",
            "Usuário criado com sucesso!",
            parent=self.janela
        )

        self.janela.destroy()

        self.ao_salvar()
