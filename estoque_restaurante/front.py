"""
Estilos e componentes visuais (tkinter / ttk) - versão Restaurante.

Arquivo independente: não depende do módulo de UI do Hotel.
"""

import functools
import sqlite3
import traceback
import tkinter as tk
from tkinter import ttk, messagebox
from ui import design_system as design


# ============================================================
# PALETA
# ============================================================

FUNDO = design.PALETA["bg"]
BRANCO = design.PALETA["surface"]

TEXTO = design.PALETA["text"]
TEXTO_SECUNDARIO = design.PALETA["muted"]

AZUL = design.PALETA["primary"]
AZUL_HOVER = design.PALETA["primary_hover"]
AZUL_CLARO = design.PALETA["primary_soft"]

VERDE = design.PALETA["success"]
VERDE_HOVER = "#166534"
VERDE_CLARO = design.PALETA["success_soft"]

VERMELHO = design.PALETA["danger"]
VERMELHO_HOVER = design.PALETA["danger_hover"]
VERMELHO_CLARO = design.PALETA["danger_soft"]

AMARELO = design.PALETA["warning"]
AMARELO_HOVER = "#92400E"
AMARELO_CLARO = design.PALETA["warning_soft"]

LILAS = design.PALETA["info"]
LILAS_HOVER = "#5B21B6"
LILAS_CLARO = design.PALETA["info_soft"]

CINZA = design.PALETA["muted"]
CINZA_HOVER = "#475569"

BORDA = design.PALETA["border"]
LINHA = design.PALETA["surface2"]

FONTE = "Segoe UI"


# ============================================================
# BOTÃO ARREDONDADO
# ============================================================

def _desenhar_fundo_arredondado(canvas, largura, altura, cor, raio=10):
    """Desenha o retângulo de cantos arredondados (polígono + 4 círculos)."""

    pontos = [
        raio, 0,
        largura - raio, 0,
        largura, raio,
        largura, altura - raio,
        largura - raio, altura,
        raio, altura,
        0, altura - raio,
        0, raio
    ]

    canvas.create_polygon(pontos, fill=cor, outline=cor, tags="botao")

    diametro = raio * 2
    cantos = (
        (0, 0),                                  # superior esquerdo
        (largura - diametro, 0),                 # superior direito
        (0, altura - diametro),                  # inferior esquerdo
        (largura - diametro, altura - diametro)  # inferior direito
    )

    for x, y in cantos:
        canvas.create_oval(
            x, y, x + diametro, y + diametro,
            fill=cor, outline=cor, tags="botao"
        )


def criar_botao_arredondado(
    parent,
    texto,
    comando,
    largura=150,
    altura=38,
    cor=AZUL,
    cor_hover=AZUL_HOVER
):
    canvas = tk.Canvas(
        parent,
        width=largura,
        height=altura,
        bg=parent.cget("bg"),
        highlightthickness=0,
        bd=0,
        cursor="hand2"
    )

    _desenhar_fundo_arredondado(canvas, largura, altura, cor)

    canvas.create_text(
        largura // 2,
        altura // 2,
        text=texto,
        fill=design.palette()["button_text"],
        font=(FONTE, 10, "bold"),
        tags=("button-label-primary",)
    )

    canvas.bind(
        "<Enter>",
        lambda e: canvas.itemconfig("botao", fill=design.palette()["primary_hover"], outline=design.palette()["primary_hover"])
    )
    canvas.bind(
        "<Leave>",
        lambda e: canvas.itemconfig("botao", fill=design.palette()["primary"], outline=design.palette()["primary"])
    )
    canvas.bind("<Button-1>", lambda e: comando())

    return canvas


# ============================================================
# ESTILOS (ttk)
# ============================================================

# nome do estilo -> (cor normal, cor hover)
_BOTOES_COLORIDOS = {
    "Primario.TButton": (AZUL, AZUL_HOVER),
    "Sucesso.TButton": (VERDE, VERDE_HOVER),
    "Atencao.TButton": (AMARELO, AMARELO_HOVER),
    "Perigo.TButton": (VERMELHO, VERMELHO_HOVER),
}


def _estilo_campo(style, nome, padding):
    """Estilo comum de Entry / Combobox."""

    style.configure(
        nome,
        fieldbackground=BRANCO,
        foreground=TEXTO,
        bordercolor=BORDA,
        lightcolor=BORDA,
        darkcolor=BORDA,
        padding=padding
    )


def configurar():

    style = ttk.Style()

    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    # --------------------------------------------------------
    # FRAME / LABELS
    # --------------------------------------------------------

    style.configure("App.TFrame", background=FUNDO)

    style.configure(
        "App.TLabel",
        background=FUNDO,
        foreground=TEXTO,
        font=(FONTE, 10)
    )

    style.configure(
        "AppTitle.TLabel",
        background=FUNDO,
        foreground=TEXTO,
        font=(FONTE, 15, "bold")
    )

    style.configure(
        "AppSubtitle.TLabel",
        background=FUNDO,
        foreground=TEXTO_SECUNDARIO,
        font=(FONTE, 9)
    )

    # --------------------------------------------------------
    # LABEL FRAME
    # --------------------------------------------------------

    style.configure(
        "App.TLabelframe",
        background=BRANCO,
        foreground=TEXTO,
        bordercolor=BORDA,
        borderwidth=1,
        relief="solid"
    )

    style.configure(
        "App.TLabelframe.Label",
        background=BRANCO,
        foreground=TEXTO,
        font=(FONTE, 10, "bold")
    )

    # --------------------------------------------------------
    # ENTRY / COMBOBOX
    # --------------------------------------------------------

    _estilo_campo(style, "App.TEntry", padding=6)
    _estilo_campo(style, "App.TCombobox", padding=5)
    style.configure("App.TCombobox", background=BRANCO)

    # --------------------------------------------------------
    # BOTÕES COLORIDOS
    # --------------------------------------------------------

    for nome, (cor, hover) in _BOTOES_COLORIDOS.items():

        style.configure(
            nome,
            background=cor,
            foreground=BRANCO,
            borderwidth=0,
            padding=(12, 7),
            font=(FONTE, 9, "bold")
        )

        style.map(
            nome,
            background=[("active", hover), ("pressed", hover)],
            foreground=[("active", BRANCO), ("pressed", BRANCO)]
        )

    # --------------------------------------------------------
    # BOTÃO PADRÃO (branco com borda)
    # --------------------------------------------------------

    style.configure(
        "Padrao.TButton",
        background=BRANCO,
        foreground=TEXTO,
        borderwidth=1,
        relief="solid",
        padding=(12, 7),
        font=(FONTE, 9, "bold")
    )

    style.map(
        "Padrao.TButton",
        background=[("active", design.PALETA["surface2"]), ("pressed", design.PALETA["border"])],
        foreground=[("active", TEXTO), ("pressed", TEXTO)]
    )

    # --------------------------------------------------------
    # CHECKBUTTON
    # --------------------------------------------------------

    style.configure(
        "App.TCheckbutton",
        background=BRANCO,
        foreground=TEXTO,
        font=(FONTE, 9)
    )

    # --------------------------------------------------------
    # TREEVIEW
    # --------------------------------------------------------

    style.configure(
        "App.Treeview",
        background=BRANCO,
        foreground=TEXTO,
        fieldbackground=BRANCO,
        rowheight=30,
        font=(FONTE, 10),
        borderwidth=0
    )

    style.configure(
        "App.Treeview.Heading",
        background=design.PALETA["surface2"],
        foreground=TEXTO,
        font=(FONTE, 10, "bold"),
        relief="flat",
        padding=(8, 8)
    )

    style.map(
        "App.Treeview",
        background=[("selected", AZUL_CLARO)],
        foreground=[("selected", TEXTO)]
    )

    # --------------------------------------------------------
    # SCROLLBAR
    # --------------------------------------------------------

    style.configure(
        "App.Vertical.TScrollbar",
        background=design.PALETA["border"],
        troughcolor=FUNDO,
        borderwidth=0,
        arrowsize=12
    )


def configurar_notebook_restaurante():

    style = ttk.Style()

    style.configure(
        "Restaurante.TNotebook",
        background=FUNDO,
        borderwidth=0
    )

    style.configure(
        "Restaurante.TNotebook.Tab",
        background=AZUL_CLARO,
        foreground=TEXTO_SECUNDARIO,
        padding=(20, 10),
        font=(FONTE, 10, "bold"),
        borderwidth=0
    )

    style.map(
        "Restaurante.TNotebook.Tab",
        background=[("selected", BRANCO), ("active", design.PALETA["primary_soft"])],
        foreground=[("selected", AZUL), ("active", TEXTO)]
    )


# ============================================================
# COMPONENTES VISUAIS
# ============================================================

def painel(parent, **kwargs):

    kwargs.setdefault("bg", BRANCO)
    kwargs.setdefault("highlightbackground", BORDA)
    kwargs.setdefault("highlightthickness", 1)

    return tk.Frame(parent, **kwargs)


def titulo(parent, texto):

    return tk.Label(
        parent,
        text=texto,
        bg=BRANCO,
        fg=TEXTO,
        font=(FONTE, 15, "bold")
    )


def subtitulo(parent, texto):

    return tk.Label(
        parent,
        text=texto,
        bg=BRANCO,
        fg=TEXTO_SECUNDARIO,
        font=(FONTE, 9)
    )


def label(parent, texto):

    return tk.Label(
        parent,
        text=texto,
        bg=BRANCO,
        fg=TEXTO,
        font=(FONTE, 9)
    )


def botao(parent, texto, command, estilo="Padrao.TButton"):

    return ttk.Button(
        parent,
        text=texto,
        command=command,
        style=estilo
    )


def separador(parent):

    return tk.Frame(parent, bg=LINHA, height=1)


# ============================================================
# FORMULÁRIO
# ============================================================

def form(parent, title, fields, values=None, extra_content=None, conditional_fields=None):
    """
    Abre um formulário modal e retorna um dict com os valores,
    ou None se a janela for fechada sem salvar.

    fields: lista de tuplas (chave, rótulo, tipo, opções)
            tipo: "check", "combo", "combo_ro" ou qualquer outro (Entry)
    """

    values = values or {}

    win = tk.Toplevel(parent)
    win.title(title)
    win.configure(bg=BRANCO)
    win.transient(parent)
    win.grab_set()

    # ---------------- cabeçalho ----------------

    cabecalho = tk.Frame(win, bg=BRANCO)
    cabecalho.pack(fill="x", padx=24, pady=(20, 8))

    tk.Label(
        cabecalho,
        text=title,
        bg=BRANCO,
        fg=TEXTO,
        font=(FONTE, 15, "bold")
    ).pack(anchor="w")

    tk.Label(
        cabecalho,
        text="Preencha as informações e clique em Salvar. Use Cancelar para voltar sem gravar.",
        bg=BRANCO,
        fg=TEXTO_SECUNDARIO,
        font=(FONTE, 9)
    ).pack(anchor="w", pady=(2, 0))

    # ---------------- campos ----------------

    viewport = tk.Frame(win, bg=BRANCO)
    viewport.pack(fill="both", expand=True, padx=24, pady=8)
    viewport.grid_rowconfigure(0, weight=1)
    viewport.grid_columnconfigure(0, weight=1)
    canvas = tk.Canvas(viewport, bg=BRANCO, highlightthickness=0, bd=0)
    barra = ttk.Scrollbar(viewport, orient="vertical", command=canvas.yview)
    canvas.configure(yscrollcommand=barra.set)
    canvas.grid(row=0, column=0, sticky="nsew")
    barra.grid(row=0, column=1, sticky="ns")
    area = tk.Frame(canvas, bg=BRANCO)
    janela_area = canvas.create_window((0, 0), window=area, anchor="nw")
    area.bind(
        "<Configure>",
        lambda _event: canvas.configure(scrollregion=canvas.bbox("all")),
    )
    canvas.bind(
        "<Configure>",
        lambda event: canvas.itemconfigure(janela_area, width=event.width),
    )
    area.columnconfigure(1, weight=1)

    variaveis = {}
    resultado = {}

    for i, (key, label_text, kind, options) in enumerate(fields):

        label = tk.Label(
            area,
            text=label_text,
            bg=BRANCO,
            fg=TEXTO,
            font=(FONTE, 9, "bold"),
            wraplength=300,
            justify="left",
        )
        label.grid(row=i, column=0, sticky="w", padx=(0, 16), pady=6)

        valor = values.get(key)

        if kind == "check":

            var = tk.IntVar(value=int(valor or 0))

            widget = ttk.Checkbutton(
                area,
                variable=var,
                style="App.TCheckbutton"
            )

        elif kind in ("combo", "combo_ro"):

            var = tk.StringVar(value=valor or "")
            opcoes = tuple(options or ())

            widget = ttk.Combobox(
                area,
                textvariable=var,
                values=opcoes,
                width=38,
                state="readonly" if kind == "combo_ro" else "normal",
                style="App.TCombobox"
            )
            if kind == "combo":
                def filtrar(event, combo=widget, variable=var, all_options=opcoes):
                    if event.keysym in {"Up", "Down", "Left", "Right", "Return", "Escape", "Tab", "Shift_L", "Control_L"}:
                        return
                    termo = variable.get().strip().casefold()
                    resultados = design.filtrar_opcoes(all_options, termo)
                    combo.configure(values=resultados if termo else all_options)
                    if termo and resultados:
                        def abrir_lista():
                            try:
                                combo.tk.call("ttk::combobox::Post", combo)
                            except tk.TclError:
                                pass
                        combo.after_idle(abrir_lista)
                widget.bind("<KeyRelease>", filtrar)
                widget.bind("<<ComboboxSelected>>", lambda _event, combo=widget, all_options=opcoes: combo.configure(values=all_options))

        else:

            var = tk.StringVar(value="" if valor is None else str(valor))

            widget = ttk.Entry(
                area,
                textvariable=var,
                width=40,
                style="App.TEntry"
            )

        widget.grid(row=i, column=1, padx=0, pady=6, sticky="ew")
        widget._proj_form_field = key

        variaveis[key] = var

        dependencia = (conditional_fields or {}).get(key)
        if dependencia:
            chave_origem, valor_exigido = dependencia
            origem = variaveis[chave_origem]

            def atualizar_visibilidade(*_, origem=origem, label=label, widget=widget, esperado=valor_exigido):
                if origem.get() == esperado:
                    label.grid()
                    widget.grid()
                else:
                    label.grid_remove()
                    widget.grid_remove()

            origem.trace_add("write", atualizar_visibilidade)
            atualizar_visibilidade()

    if extra_content is not None:
        extra_content(area, len(fields))

    # ---------------- rodapé ----------------

    rodape = tk.Frame(
        win,
        bg=FUNDO,
        highlightbackground=BORDA,
        highlightthickness=1
    )

    rodape.pack(fill="x", side="bottom")

    def salvar():

        resultado.update({k: v.get() for k, v in variaveis.items()})
        win.destroy()

    def cancelar():
        win.destroy()

    ttk.Button(
        rodape,
        text="Cancelar",
        command=cancelar,
        style="Padrao.TButton"
    ).pack(side="right", padx=(0, 20), pady=12)

    ttk.Button(
        rodape,
        text="Salvar",
        command=salvar,
        style="Primario.TButton"
    ).pack(side="right", padx=8, pady=12)

    win.bind("<Return>", lambda e: salvar())
    win.bind("<Escape>", lambda e: cancelar())

    # ---------------- tamanho da janela ----------------

    win.update_idletasks()
    largura_tela = win.winfo_screenwidth()
    altura_tela = win.winfo_screenheight()
    largura = min(max(520, win.winfo_reqwidth()), max(420, largura_tela - 64))
    altura_maxima = max(360, altura_tela - 96)
    altura = min(max(300, win.winfo_reqheight()), altura_maxima)
    win.geometry(f"{largura}x{altura}")
    win.minsize(min(largura, 460), min(altura, 300))
    win.resizable(True, True)

    win.wait_window()

    return resultado or None


# ============================================================
# TABELA
# ============================================================

def tree(parent, cols):
    """cols: lista de tuplas (chave, título, largura)."""

    frame = tk.Frame(parent, bg=BRANCO)
    frame.pack(fill="both", expand=True, padx=10, pady=10)

    tabela = ttk.Treeview(
        frame,
        columns=[c[0] for c in cols],
        show="headings",
        selectmode="browse",
        style="App.Treeview"
    )

    for key, title, _width in cols:
        tabela.heading(key, text=title)

    barra = ttk.Scrollbar(
        frame,
        orient="vertical",
        command=tabela.yview,
        style="App.Vertical.TScrollbar"
    )

    barra_horizontal = ttk.Scrollbar(frame, orient="horizontal", command=tabela.xview)
    tabela.configure(yscrollcommand=barra.set, xscrollcommand=barra_horizontal.set)
    design.configurar_treeview_responsivo(
        tabela,
        frame,
        [(key, width) for key, _title, width in cols],
        barra,
        barra_horizontal,
    )

    return tabela


# ============================================================
# BOTÕES
# ============================================================

# A ordem importa: a primeira categoria que casar define o estilo.
_PALAVRAS_POR_ESTILO = (
    ("Perigo.TButton", ("excluir", "remover", "apagar", "deletar")),
    ("Primario.TButton", ("salvar", "adicionar", "nova", "novo", "criar",
                         "confirmar", "importar")),
    ("Primario.TButton", ("abrir", "editar", "selecionar", "visualizar",
                          "detalhes", "consultar")),
    ("Atencao.TButton", ("atualizar", "recarregar", "refresh")),
    ("Padrao.TButton", ("limpar", "cancelar", "voltar", "fechar")),
)


def estilo_botao(texto):

    texto_lower = texto.lower().strip()

    for estilo, palavras in _PALAVRAS_POR_ESTILO:

        if any(palavra in texto_lower for palavra in palavras):
            return estilo

    return "Padrao.TButton"


def buttons(parent, items):
    """items: lista de tuplas (texto, comando)."""

    frame = tk.Frame(parent, bg=FUNDO)
    frame.pack(fill="x", padx=10, pady=(0, 10))

    for texto, command in items:

        ttk.Button(
            frame,
            text=texto,
            command=command,
            style=estilo_botao(texto)
        ).pack(side="left", padx=(0, 6))

    return frame


# ============================================================
# SELEÇÃO
# ============================================================

def sel(treeview, parent=None):

    selecionado = treeview.selection()

    if not selecionado:

        messagebox.showinfo(
            "Atenção",
            "Selecione uma linha da lista primeiro.",
            parent=parent
        )
        return None

    return int(selecionado[0])


# ============================================================
# TRATAMENTO DE ERROS
# ============================================================

def safe(func):

    @functools.wraps(func)
    def wrapper(*args, **kwargs):

        try:
            return func(*args, **kwargs)

        except ValueError as e:
            messagebox.showerror("Dados inválidos", str(e))

        except sqlite3.IntegrityError as e:
            texto = str(e).lower()
            if "foreign key" in texto:
                msg = (
                    "Não foi possível concluir esta operação porque existem "
                    "movimentações ou vínculos relacionados."
                )
            elif "unique" in texto:
                msg = (
                    "Já existe um cadastro com essas informações. "
                    "Verifique o código do produto ou a chave da nota."
                )
            else:
                msg = "Não foi possível gravar os dados. Confira as informações e tente novamente."
            messagebox.showerror("Não foi possível salvar", msg)

        except Exception:
            traceback.print_exc()
            messagebox.showerror(
                "Algo deu errado",
                "Não foi possível concluir esta ação. Tente novamente."
            )

    return wrapper


# ============================================================
# INICIALIZAÇÃO
# ============================================================

configurar()
configurar_notebook_restaurante()
design.configure_styles()
