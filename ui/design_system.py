"""Paleta e estilos compartilhados do Proj-Estoque (tema claro único)."""

import tkinter as tk
from tkinter import ttk


PALETA = {
    "bg": "#F3F6FA",
    "surface": "#FFFFFF",
    "surface2": "#F8FAFC",
    "text": "#172033",
    "muted": "#64748B",
    "border": "#DCE4EE",
    "primary": "#2563EB",
    "primary_hover": "#1D4ED8",
    "primary_soft": "#EAF2FF",
    "success": "#15803D",
    "success_soft": "#ECFDF3",
    "warning": "#B45309",
    "warning_soft": "#FFF7E8",
    "danger": "#DC2626",
    "danger_soft": "#FEF2F2",
    "info": "#6D28D9",
    "info_soft": "#F3EEFF",
    "selection": "#DBEAFE",
    "low": "#FEF2F2",
    "sidebar": "#111827",
    "sidebar_hover": "#1F2937",
    "sidebar_text": "#F8FAFC",
    "sidebar_muted": "#A8B3C5",
    "button_text": "#FFFFFF",
    "danger_action": "#DC2626",
    "danger_hover": "#B91C1C",
    "danger_button_text": "#FFFFFF",
    "focus": "#2563EB",
}
FONT = "Segoe UI"


def palette():
    return PALETA


def filtrar_opcoes(opcoes, busca):
    """Retorna resultados que correspondem ao texto digitado, sem distinção de caixa."""
    termo = (busca or "").strip().casefold()
    if not termo:
        return list(opcoes)
    return [opcao for opcao in opcoes if termo in str(opcao).casefold()]


def dinheiro(valor):
    """Formata valores em reais com separadores brasileiros."""
    texto = f"{float(valor or 0):,.2f}"
    return "R$ " + texto.replace(",", "X").replace(".", ",").replace("X", ".")


def configurar_treeview_responsivo(tabela, container, colunas, barra_vertical=None,
                                  barra_horizontal=None, padx=0, pady=0):
    """Centraliza cabeçalhos e células e adapta as colunas à largura disponível."""
    especificacoes = []
    for coluna in colunas:
        chave, largura = coluna[:2]
        minimo = coluna[2] if len(coluna) > 2 else min(largura, max(42, int(largura * 0.55)))
        especificacoes.append((chave, largura, min(minimo, largura)))
        tabela.heading(chave, anchor="center")
        tabela.column(chave, anchor="center", width=largura, minwidth=min(minimo, largura), stretch=False)

    container.grid_rowconfigure(0, weight=1)
    container.grid_columnconfigure(0, weight=1)
    tabela.grid(row=0, column=0, sticky="nsew", padx=padx, pady=pady)
    if barra_vertical is not None:
        barra_vertical.grid(row=0, column=1, sticky="ns", padx=(0, padx), pady=pady)
    if barra_horizontal is not None:
        barra_horizontal.grid(row=1, column=0, sticky="ew", padx=padx, pady=(0, pady))
        barra_horizontal.grid_remove()

    mostrar_horizontal_anterior = None

    def adaptar_larguras(_evento=None):
        nonlocal mostrar_horizontal_anterior
        largura_container = container.winfo_width()
        if largura_container <= 1:
            return

        largura_barra = barra_vertical.winfo_reqwidth() if barra_vertical is not None else 0
        disponivel = max(0, largura_container - largura_barra - (2 * padx) - 4)
        soma_base = sum(item[1] for item in especificacoes)
        soma_minima = sum(item[2] for item in especificacoes)

        if disponivel >= soma_base:
            fator = disponivel / soma_base if soma_base else 1
            larguras = [max(minimo, int(base * fator)) for _, base, minimo in especificacoes]
        elif disponivel >= soma_minima:
            inferior, superior = 0.0, 1.0
            for _ in range(24):
                meio = (inferior + superior) / 2
                total = sum(max(minimo, int(base * meio)) for _, base, minimo in especificacoes)
                if total <= disponivel:
                    inferior = meio
                else:
                    superior = meio
            larguras = [max(minimo, int(base * inferior)) for _, base, minimo in especificacoes]
            sobra = disponivel - sum(larguras)
            for indice, (_, base, _) in enumerate(especificacoes):
                acrescimo = min(sobra, base - larguras[indice])
                larguras[indice] += acrescimo
                sobra -= acrescimo
                if sobra <= 0:
                    break
        else:
            larguras = [minimo for _, _, minimo in especificacoes]

        for (chave, _, _), largura in zip(especificacoes, larguras):
            tabela.column(chave, width=largura)

        mostrar_horizontal = sum(larguras) > disponivel
        if barra_horizontal is not None and mostrar_horizontal != mostrar_horizontal_anterior:
            if mostrar_horizontal:
                barra_horizontal.grid()
            else:
                barra_horizontal.grid_remove()
            mostrar_horizontal_anterior = mostrar_horizontal
    container.bind("<Configure>", adaptar_larguras, add="+")
    container.after_idle(adaptar_larguras)
    return adaptar_larguras


def instalar_roteador_rodinha(root):
    """Encaminha a roda ao componente rolável sob o cursor desta aplicação."""
    if getattr(root, "_mousewheel_router_installed", False):
        return

    def rolar(event, direcao=None):
        try:
            if str(event.widget._root()) != str(root):
                return
            alvo = root.winfo_containing(event.x_root, event.y_root)
            if direcao is None:
                delta = getattr(event, "delta", 0)
                if not delta:
                    return
                direcao = -1 if delta > 0 else 1
                passos = max(1, round(abs(delta) / 120))
            else:
                passos = 1

            while alvo is not None and str(alvo) != str(root):
                yview = getattr(alvo, "yview", None)
                yview_scroll = getattr(alvo, "yview_scroll", None)
                if callable(yview) and callable(yview_scroll):
                    inicio, fim = yview()
                    pode_rolar = (inicio > 0) if direcao < 0 else (fim < 1)
                    if pode_rolar:
                        yview_scroll(direcao * passos, "units")
                        return "break"
                alvo = getattr(alvo, "master", None)
        except (AttributeError, tk.TclError, TypeError, ValueError):
            return

    root.bind_all("<MouseWheel>", rolar, add="+")
    root.bind_all("<Button-4>", lambda event: rolar(event, -1), add="+")
    root.bind_all("<Button-5>", lambda event: rolar(event, 1), add="+")
    root._mousewheel_router_installed = True


def configurar_janela(window, largura=1360, altura=820,
                      largura_minima=1024, altura_minima=660):
    """Dimensiona e centraliza uma janela sem ultrapassar a área de trabalho."""
    window.update_idletasks()
    tela_largura = max(640, window.winfo_screenwidth())
    tela_altura = max(480, window.winfo_screenheight())
    largura_final = min(largura, tela_largura - 48)
    altura_final = min(altura, tela_altura - 80)
    largura_minima_final = min(largura_minima, largura_final)
    altura_minima_final = min(altura_minima, altura_final)
    x = max(0, (tela_largura - largura_final) // 2)
    y = max(0, (tela_altura - altura_final) // 2)
    window.geometry(f"{largura_final}x{altura_final}+{x}+{y}")
    window.minsize(largura_minima_final, altura_minima_final)
    return largura_final, altura_final


def configure_styles():
    c = PALETA
    style = ttk.Style()
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    style.configure("TFrame", background=c["bg"])
    style.configure("TLabel", background=c["bg"], foreground=c["text"], font=(FONT, 10))
    style.configure("App.TLabel", background=c["bg"], foreground=c["text"], font=(FONT, 10))
    style.configure("AppTitle.TLabel", background=c["bg"], foreground=c["text"], font=(FONT, 18, "bold"))
    style.configure("AppSubtitle.TLabel", background=c["bg"], foreground=c["muted"], font=(FONT, 10))
    style.configure("Painel.TLabel", background=c["surface"], foreground=c["text"], font=(FONT, 10))
    for name, size, weight in (("Title.TLabel", 25, "bold"), ("Section.TLabel", 13, "bold"), ("CardTitle.TLabel", 16, "bold"), ("User.TLabel", 11, "bold")):
        style.configure(name, background=c["bg"] if name != "User.TLabel" else c["surface"], foreground=c["text"], font=(FONT, size, weight))
    for name in ("Subtitle.TLabel", "CardSubtitle.TLabel"):
        style.configure(name, background=c["bg"] if name == "Subtitle.TLabel" else c["surface"], foreground=c["muted"], font=(FONT, 10))
    style.configure("Profile.TLabel", background=c["surface"], foreground=c["muted"], font=(FONT, 9))
    style.configure("TEntry", fieldbackground=c["surface"], foreground=c["text"], insertcolor=c["text"], bordercolor=c["border"], padding=8, font=(FONT, 10))
    style.configure("App.TEntry", fieldbackground=c["surface"], foreground=c["text"], insertcolor=c["text"], bordercolor=c["border"], padding=8, font=(FONT, 10))
    for name in ("TEntry", "App.TEntry"):
        style.map(name, bordercolor=[("focus", c["focus"])], lightcolor=[("focus", c["focus"])], darkcolor=[("focus", c["focus"])])
    for name in ("TCombobox", "App.TCombobox"):
        style.configure(name, fieldbackground=c["surface"], background=c["surface"], foreground=c["text"], arrowcolor=c["muted"], bordercolor=c["border"], padding=8, font=(FONT, 10))
        style.map(name, fieldbackground=[("readonly", c["surface"])], foreground=[("readonly", c["text"])], bordercolor=[("focus", c["focus"])], lightcolor=[("focus", c["focus"])], darkcolor=[("focus", c["focus"])])
    style.configure("TButton", background=c["surface"], foreground=c["text"], bordercolor=c["border"], padding=(13, 9), font=(FONT, 9, "bold"), relief="flat")
    style.map("TButton", background=[("active", c["surface2"]), ("pressed", c["border"]), ("disabled", c["surface2"])], foreground=[("disabled", c["muted"])])
    actions = (("Primario", c["primary"], c["primary_hover"], "#FFFFFF"), ("Sucesso", c["success"], "#166534", "#FFFFFF"), ("Perigo", c["danger_action"], c["danger_hover"], "#FFFFFF"), ("Atencao", c["warning_soft"], "#FDE68A", c["warning"]), ("Warning", c["warning"], "#92400E", "#FFFFFF"), ("Neutral", c["muted"], "#475569", "#FFFFFF"))
    for name, color, hover, foreground in actions:
        style.configure(f"{name}.TButton", background=color, foreground=foreground, borderwidth=0, padding=(14, 9), font=(FONT, 9, "bold"), relief="flat")
        style.map(f"{name}.TButton", background=[("active", hover), ("pressed", hover), ("disabled", c["surface2"])], foreground=[("disabled", c["muted"])])
    style.configure("Padrao.TButton", background=c["surface"], foreground=c["text"], bordercolor=c["border"], padding=(13, 9), font=(FONT, 9, "bold"), relief="flat")
    style.map("Padrao.TButton", background=[("active", c["surface2"]), ("pressed", c["border"]), ("disabled", c["surface2"])], foreground=[("disabled", c["muted"])])
    style.configure("App.TButton", background=c["surface"], foreground=c["text"], bordercolor=c["border"], padding=(13, 9), font=(FONT, 9, "bold"), relief="flat")
    style.configure("Sidebar.TButton", background=c["sidebar"], foreground=c["sidebar_text"], borderwidth=0, padding=(14, 10), font=(FONT, 9, "bold"), anchor="w")
    style.map("Sidebar.TButton", background=[("active", c["sidebar_hover"])], foreground=[("active", c["sidebar_text"])])
    style.configure("App.TCheckbutton", background=c["surface"], foreground=c["text"], font=(FONT, 10), padding=4)
    style.map("App.TCheckbutton", foreground=[("disabled", c["muted"])])
    style.configure("TNotebook", background=c["bg"], borderwidth=0)
    style.configure("TNotebook.Tab", background=c["bg"], foreground=c["muted"], padding=(18, 11), font=(FONT, 10, "bold"), borderwidth=0)
    style.map("TNotebook.Tab", background=[("selected", c["surface"]), ("active", c["primary_soft"])], foreground=[("selected", c["primary"]), ("active", c["text"])])
    for name in ("Hotel.TNotebook", "Restaurante.TNotebook"):
        style.configure(name, background=c["bg"], borderwidth=0)
        style.configure(f"{name}.Tab", background=c["bg"], foreground=c["muted"], padding=(18, 11), font=(FONT, 10, "bold"), borderwidth=0)
        style.map(f"{name}.Tab", background=[("selected", c["surface"]), ("active", c["primary_soft"])], foreground=[("selected", c["primary"]), ("active", c["text"])])
    for name in ("App.Treeview", "Usuarios.Treeview"):
        style.configure(name, background=c["surface"], foreground=c["text"], fieldbackground=c["surface"], rowheight=36, borderwidth=0, font=(FONT, 10))
        style.map(name, background=[("selected", c["selection"])], foreground=[("selected", c["text"])])
        style.configure(f"{name}.Heading", background=c["surface2"], foreground=c["text"], font=(FONT, 9, "bold"), relief="flat", borderwidth=0, padding=(9, 9))
    style.map("App.Treeview.Heading", background=[("active", c["primary_soft"])])
    style.configure("App.Vertical.TScrollbar", background=c["border"], troughcolor=c["bg"], borderwidth=0, arrowsize=14)
    style.configure("App.Horizontal.TScrollbar", background=c["border"], troughcolor=c["bg"], borderwidth=0, arrowsize=14)
    style.configure("TScrollbar", background=c["border"], troughcolor=c["bg"], borderwidth=0, arrowsize=14)
    style.configure("TLabelframe", background=c["surface"], bordercolor=c["border"], borderwidth=1, relief="solid", padding=12)
    style.configure("TLabelframe.Label", background=c["surface"], foreground=c["text"], font=(FONT, 10, "bold"))
    style.configure("Filtro.TLabelframe", background=c["surface"], bordercolor=c["border"], borderwidth=1, relief="solid", padding=12)
    style.configure("Filtro.TLabelframe.Label", background=c["surface"], foreground=c["text"], font=(FONT, 10, "bold"))
    style.configure("Filtro.TFrame", background=c["surface"])
    style.configure("Filtro.TLabel", background=c["surface"], foreground=c["text"])
    style.configure("Filtro.TCheckbutton", background=c["surface"], foreground=c["text"])
    style.configure("TSeparator", background=c["border"])
    return c
