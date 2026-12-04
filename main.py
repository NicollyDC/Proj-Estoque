import tkinter as tk
from tkinter import ttk

from login import iniciar_login
from sessao import sessao
from ui.usuarios import JanelaUsuarios
from ui import design_system as design
from dados.hotel.database import DB as HOTEL_DB, sync_tracker as HOTEL_SYNC_TRACKER
from dados.restaurante.database import DB as RESTAURANTE_DB, sync_tracker as RESTAURANTE_SYNC_TRACKER
from dados.sync import get_sync_coordinator, shutdown_coordinators


# ============================================================
# CORES
# ============================================================

FUNDO = design.PALETA["bg"]
BRANCO = design.PALETA["surface"]
TEXTO = design.PALETA["text"]
TEXTO_SECUNDARIO = design.PALETA["muted"]
BORDA = design.PALETA["border"]
PRINCIPAL = design.PALETA["primary"]
PRINCIPAL_HOVER = design.PALETA["primary_hover"]
PERIGO = design.PALETA["danger"]


# ============================================================
# FUNÇÕES VISUAIS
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


def criar_botao_arredondado(
    parent,
    texto,
    comando,
    largura=150,
    altura=40,
    cor=PRINCIPAL,
    cor_hover=PRINCIPAL_HOVER,
    cor_texto=BRANCO,
    raio=10,
    fonte=("Segoe UI", 10, "bold"),
    fundo=FUNDO
):
    canvas = tk.Canvas(
        parent,
        width=largura,
        height=altura,
        bg=fundo,
        highlightthickness=0,
        bd=0
    )

    cor_exibida = [cor]

    def desenhar(cor_atual=None):
        if cor_atual is not None:
            cor_exibida[0] = cor_atual
        largura_atual = canvas.winfo_width()
        if largura_atual <= 1:
            largura_atual = largura
        canvas.delete("all")

        desenhar_retangulo_arredondado(
            canvas,
            0,
            0,
            largura_atual,
            altura,
            raio,
            cor_exibida[0]
        )

        canvas.create_text(
            largura_atual / 2,
            altura / 2,
            text=texto,
            fill=cor_texto,
            font=fonte,
            tags=("button-label-neutral" if cor == BRANCO else "button-label-primary",)
        )

    desenhar(cor)

    canvas.bind("<Configure>", lambda _event: desenhar())
    canvas.bind(
        "<Enter>",
        lambda event: desenhar(
            design.palette()["surface2"] if cor == BRANCO
            else design.palette()["primary_hover"]
        )
    )

    canvas.bind(
        "<Leave>",
        lambda event: desenhar(
            design.palette()["surface"] if cor == BRANCO
            else design.palette()["primary"]
        )
    )

    canvas.bind(
        "<Button-1>",
        lambda event: comando()
    )

    return canvas


def criar_card_arredondado(
    parent,
    largura,
    altura,
    raio=16
):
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
        raio,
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
        itens = desenhar_retangulo_arredondado(
            canvas, 1, 1, max(2, event.width - 1),
            max(2, event.height - 1), raio, BRANCO,
        )
        for item in itens:
            canvas.addtag_withtag("card-background", item)
        canvas.tag_lower("card-background")
        canvas.coords(janela_conteudo, event.width / 2, event.height / 2)
        canvas.itemconfigure(
            janela_conteudo,
            width=max(1, event.width - 4),
            height=max(1, event.height - 4),
        )

    canvas.bind("<Configure>", redimensionar, add="+")

    return canvas, conteudo


# ============================================================
# AÇÕES
# ============================================================

def abrir_hotel():
    if not sessao.selecionar_estabelecimento("hotel"):
        return
    from estoque_hotel.main import criar_janela_hotel

    root.withdraw()

    criar_janela_hotel(
        root,
        ao_fechar=voltar_painel
    )


def abrir_restaurante():
    if not sessao.selecionar_estabelecimento("restaurante"):
        return
    from estoque_restaurante.main import criar_janela_restaurante

    root.withdraw()

    criar_janela_restaurante(
        root,
        ao_fechar=voltar_painel
    )


def abrir_usuarios():
    if not sessao.tem_permissao("usuarios.visualizar"):
        return

    JanelaUsuarios(root)


def logout():
    sessao.encerrar()

    btn_usuarios.pack_forget()

    root.withdraw()

    iniciar_login(
        root,
        criar_painel
    )


def voltar_painel():
    sessao.estabelecimento_atual = None
    root.deiconify()


def criar_painel(usuario):
    sessao.iniciar(usuario)

    titulo_usuario.config(
        text=sessao.nome
    )

    perfil_usuario.config(
        text=sessao.rotulo_perfil()
    )

    acesso_hotel = sessao.tem_acesso_estabelecimento("hotel")
    acesso_restaurante = sessao.tem_acesso_estabelecimento("restaurante")
    if acesso_hotel and acesso_restaurante:
        card_hotel.grid(row=0, column=0, columnspan=1)
        card_restaurante.grid(row=0, column=1, columnspan=1)
    elif acesso_hotel:
        card_hotel.grid(row=0, column=0, columnspan=2, padx=0)
        card_restaurante.grid_remove()
    elif acesso_restaurante:
        card_restaurante.grid(row=0, column=0, columnspan=2, padx=0)
        card_hotel.grid_remove()
    else:
        card_hotel.grid_remove()
        card_restaurante.grid_remove()

    if sessao.tem_permissao("usuarios.visualizar"):
        btn_usuarios.pack(
            fill="x",
            pady=(0, 8)
        )
    else:
        btn_usuarios.pack_forget()

    root.deiconify()


def fechar():
    shutdown_coordinators(timeout=4)
    root.destroy()


# ============================================================
# JANELA PRINCIPAL
# ============================================================

root = tk.Tk()
design.instalar_roteador_rodinha(root)


def inicializar_coordenadores_sync():
    get_sync_coordinator(root, HOTEL_SYNC_TRACKER, HOTEL_DB, "hotel")
    get_sync_coordinator(
        root, RESTAURANTE_SYNC_TRACKER, RESTAURANTE_DB, "restaurante"
    )


root.after_idle(inicializar_coordenadores_sync)

root.title("Proj-Estoque")
design.configurar_janela(root, 1100, 740, 900, 640)
root.resizable(True, True)
root.configure(bg=FUNDO)


# ============================================================
# ESTILO
# ============================================================

style = ttk.Style()
style.theme_use("clam")
design.configure_styles()

style.configure(
    "TFrame",
    background=FUNDO
)

style.configure(
    "Title.TLabel",
    background=FUNDO,
    foreground=TEXTO,
    font=("Segoe UI", 23, "bold")
)

style.configure(
    "Subtitle.TLabel",
    background=FUNDO,
    foreground=TEXTO_SECUNDARIO,
    font=("Segoe UI", 10)
)

style.configure(
    "Section.TLabel",
    background=FUNDO,
    foreground=TEXTO,
    font=("Segoe UI", 12, "bold")
)

style.configure(
    "User.TLabel",
    background=BRANCO,
    foreground=TEXTO,
    font=("Segoe UI", 11, "bold")
)

style.configure(
    "Profile.TLabel",
    background=BRANCO,
    foreground=TEXTO_SECUNDARIO,
    font=("Segoe UI", 9)
)

style.configure(
    "CardTitle.TLabel",
    background=BRANCO,
    foreground=TEXTO,
    font=("Segoe UI", 15, "bold")
)

style.configure(
    "CardSubtitle.TLabel",
    background=BRANCO,
    foreground=TEXTO_SECUNDARIO,
    font=("Segoe UI", 9)
)


# ============================================================
# CABEÇALHO
# ============================================================

header = ttk.Frame(root)

header.pack(
    fill="x",
    padx=52,
    pady=(38, 0)
)

titulo = ttk.Label(
    header,
    text="Proj-Estoque",
    style="Title.TLabel"
)

titulo.pack(anchor="w")

subtitulo = ttk.Label(
    header,
    text="Selecione o estabelecimento para continuar",
    style="Subtitle.TLabel"
)

subtitulo.pack(
    anchor="w",
    pady=(3, 0)
)

# ============================================================
# USUÁRIO
# ============================================================

usuario_card, usuario_conteudo = criar_card_arredondado(
    root,
    largura=996,
    altura=86,
    raio=14
)

usuario_card.pack(
    fill="x",
    padx=52,
    pady=(26, 24)
)

usuario_interno = tk.Frame(
    usuario_conteudo,
    bg=BRANCO
)

usuario_interno.pack(
    fill="both",
    expand=True,
    padx=20,
    pady=12
)

titulo_usuario = ttk.Label(
    usuario_interno,
    text="",
    style="User.TLabel"
)

titulo_usuario.pack(
    anchor="w"
)

perfil_usuario = ttk.Label(
    usuario_interno,
    text="",
    style="Profile.TLabel"
)

perfil_usuario.pack(
    anchor="w",
    pady=(2, 0)
)


# ============================================================
# ESTABELECIMENTOS
# ============================================================

ttk.Label(
    root,
    text="Estabelecimentos",
    style="Section.TLabel"
).pack(
    anchor="w",
    padx=52
)

frame_estabelecimentos = ttk.Frame(root)

frame_estabelecimentos.pack(
    fill="both",
    expand=True,
    padx=52,
    pady=(12, 0)
)
frame_estabelecimentos.grid_columnconfigure(0, weight=1, uniform="estabelecimento")
frame_estabelecimentos.grid_columnconfigure(1, weight=1, uniform="estabelecimento")
frame_estabelecimentos.grid_rowconfigure(0, weight=1)


# ============================================================
# HOTEL
# ============================================================

card_hotel, conteudo_hotel = criar_card_arredondado(
    frame_estabelecimentos,
    largura=480,
    altura=198,
    raio=16
)

card_hotel.grid(
    row=0,
    column=0,
    padx=(0, 10),
    sticky="nsew",
)

titulo_hotel = ttk.Label(
    conteudo_hotel,
    text="⌂  Hotel",
    style="CardTitle.TLabel"
)

titulo_hotel.pack(
    anchor="w",
    padx=20,
    pady=(24, 5)
)

descricao_hotel = ttk.Label(
    conteudo_hotel,
    text="Controle de estoque do hotel",
    style="CardSubtitle.TLabel"
)

descricao_hotel.pack(
    anchor="w",
    padx=20
)

btn_hotel = criar_botao_arredondado(
    conteudo_hotel,
    "Acessar hotel  →",
    abrir_hotel,
    largura=440,
    altura=48,
    fundo=BRANCO
)

btn_hotel.pack(
    padx=20,
    fill="x",
    pady=(22, 0)
)


# ============================================================
# RESTAURANTE
# ============================================================

card_restaurante, conteudo_restaurante = criar_card_arredondado(
    frame_estabelecimentos,
    largura=480,
    altura=198,
    raio=16
)

card_restaurante.grid(
    row=0,
    column=1,
    padx=(10, 0),
    sticky="nsew",
)

titulo_restaurante = ttk.Label(
    conteudo_restaurante,
    text="▦  Restaurante",
    style="CardTitle.TLabel"
)

titulo_restaurante.pack(
    anchor="w",
    padx=20,
    pady=(24, 5)
)

descricao_restaurante = ttk.Label(
    conteudo_restaurante,
    text="Controle de estoque do restaurante",
    style="CardSubtitle.TLabel"
)

descricao_restaurante.pack(
    anchor="w",
    padx=20
)

btn_restaurante = criar_botao_arredondado(
    conteudo_restaurante,
    "Acessar restaurante  →",
    abrir_restaurante,
    largura=440,
    altura=48,
    fundo=BRANCO
)

btn_restaurante.pack(
    padx=20,
    fill="x",
    pady=(22, 0)
)


# ============================================================
# ÁREA ADMINISTRATIVA
# ============================================================

frame_admin = ttk.Frame(root)

frame_admin.pack(
    fill="x",
    padx=52,
    pady=(18, 0)
)

btn_usuarios = criar_botao_arredondado(
    frame_admin,
    "♙  Gerenciar usuários",
    abrir_usuarios,
    largura=750,
    altura=42,
    cor=BRANCO,
    cor_hover=design.PALETA["surface2"],
    cor_texto=TEXTO,
    raio=10,
    fonte=("Segoe UI", 9, "bold"),
    fundo=FUNDO
)


# ============================================================
# RODAPÉ
# ============================================================

footer = ttk.Frame(root)

footer.pack(
    fill="x",
    side="bottom",
    padx=52,
    pady=18
)

btn_sair = criar_botao_arredondado(
    footer,
    "Sair",
    logout,
    largura=82,
    altura=36,
    cor=BRANCO,
    cor_hover=design.PALETA["danger_soft"],
    cor_texto=PERIGO,
    raio=9,
    fonte=("Segoe UI", 9, "bold"),
    fundo=FUNDO
)

btn_sair.pack(
    side="right"
)


# ============================================================
# EVENTOS
# ============================================================

root.protocol(
    "WM_DELETE_WINDOW",
    fechar
)


# ============================================================
# LOGIN
# ============================================================

root.withdraw()

iniciar_login(
    root,
    criar_painel
)

root.mainloop()
