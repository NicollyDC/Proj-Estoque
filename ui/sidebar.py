import tkinter as tk
from tkinter import ttk, messagebox
from ui import design_system as design


def criar_indicador_sync(parent, tracker):
    """Indicador local que nunca declara sincronização sem confirmação remota."""
    indicador = tk.Label(
        parent,
        text="💾 Somente local",
        bg=design.PALETA["sidebar_hover"],
        fg=design.PALETA["primary_soft"],
        font=(design.FONT, 8, "bold"),
        anchor="w",
        cursor="hand2",
        padx=9,
        pady=7,
        wraplength=184,
    )

    def obter_estado():
        status = tracker.status()
        state = status.state
        if status.conflict_count:
            texto = (
                f"⚠️ {status.conflict_count} divergência"
                f"{'s' if status.conflict_count != 1 else ''} de estoque"
            )
            return status, "conflict", texto, design.PALETA["danger"]
        if state not in {"syncing", "failed"} and status.pending_count:
            state = "pending"
        if state == "synced":
            return status, state, "✓ Sincronizado", design.PALETA["success"]
        if state == "pending":
            quantidade = status.pending_count
            texto = f"🟡 {quantidade} alteração{'ões' if quantidade != 1 else ''} pendente{'s' if quantidade != 1 else ''}"
            return status, state, texto, design.PALETA["warning"]
        if state == "syncing":
            return status, state, "🔄 Sincronizando...", design.PALETA["primary"]
        if state == "failed":
            return status, state, "🔴 Falha na sincronização", design.PALETA["danger"]
        return status, "local_only", "💾 Somente local", design.PALETA["primary_soft"]

    def atualizar():
        if not indicador.winfo_exists():
            return
        try:
            _, _, texto, cor = obter_estado()
        except Exception:
            texto, cor = "💾 Somente local", design.PALETA["primary_soft"]
        indicador.configure(text=texto, fg=cor)

    def mostrar_detalhes(_event=None):
        status, state, _, _ = obter_estado()
        todos_conflitos = tracker.conflicts(include_resolved=True)
        if state == "conflict":
            conflitos = [item for item in todos_conflitos if item["status"] != "resolved"]
            linhas = [
                "Há saídas que aguardam uma decisão por divergência de estoque.",
                "As saídas originais foram mantidas no histórico.",
            ]
            for conflito in conflitos[:5]:
                detalhes = conflito["details"]
                produto = detalhes.get("product_name") or "Produto não identificado"
                solicitada = detalhes.get("requested_quantity")
                disponivel = detalhes.get("available_quantity")
                data = detalhes.get("detected_at") or conflito["detected_at"]
                linhas.extend((
                    "",
                    f"Produto: {produto}",
                    f"Quantidade da saída: {solicitada if solicitada is not None else 'não informada'}",
                    f"Saldo disponível no servidor: {disponivel if disponivel is not None else 'não informado'}",
                    f"Data da ocorrência: {data}",
                ))
            if len(conflitos) > 5:
                linhas.extend(("", f"Há mais {len(conflitos) - 5} divergência(s)."))
            if status.pending_count:
                linhas.extend(("", f"Alterações aguardando envio: {status.pending_count}."))
            linhas.extend((
                "",
                "A resolução ainda depende de uma ação autorizada e da confirmação do servidor.",
            ))
            detalhe = "\n".join(linhas)
        elif state == "local_only":
            detalhe = (
                "Os dados continuam salvos neste dispositivo.\n"
                "A sincronização com a nuvem ainda não está configurada."
            )
        elif state == "pending":
            quantidade = status.pending_count
            detalhe = (
                "Os dados estão salvos neste dispositivo.\n"
                f"{quantidade} alteração(ões) aguardando sincronização."
            )
        elif state == "synced":
            detalhe = (
                "Sincronizado com a nuvem.\n"
                f"Última sincronização: {status.last_sync_at or 'não informada'}"
            )
        elif state == "syncing":
            detalhe = "As alterações permanecem salvas localmente enquanto a sincronização estiver em andamento."
        else:
            detalhe = (
                "A sincronização não foi concluída. As alterações continuam salvas "
                "localmente e permanecem pendentes. Tente novamente mais tarde.\n\n"
                f"Detalhes: {status.last_error or 'falha sem detalhes disponíveis'}"
            )
        historico = [item for item in todos_conflitos if item["status"] == "resolved"]
        if historico:
            linhas_historico = ["Histórico de divergências resolvidas:"]
            for conflito in historico[-5:]:
                dados = conflito["details"]
                resolucao = conflito["resolution"] or {}
                decisao = resolucao.get("decision", "Decisão registrada")
                decisao = {
                    "confirm_negative": "saída confirmada com saldo negativo",
                    "correct_quantity": "quantidade corrigida",
                    "restock_and_recheck": "reposição registrada e saída reavaliada",
                    "cancel": "saída cancelada operacionalmente",
                }.get(decisao, decisao)
                linhas_historico.append(
                    f"• {dados.get('product_name') or 'Produto não identificado'} — "
                    f"{decisao} em {conflito['resolved_at'] or 'data não informada'}."
                )
            if len(historico) > 5:
                linhas_historico.append(
                    f"Exibindo as 5 mais recentes de {len(historico)} divergências."
                )
            detalhe += "\n\n" + "\n".join(linhas_historico)
        messagebox.showinfo("Status da sincronização", detalhe, parent=indicador.winfo_toplevel())

    unsubscribe = tracker.add_listener(lambda: indicador.after_idle(atualizar) if indicador.winfo_exists() else None)
    indicador.bind("<Button-1>", mostrar_detalhes)
    indicador.bind(
        "<Destroy>",
        lambda event: unsubscribe() if event.widget is indicador else None,
    )
    atualizar()
    return indicador


def criar_sidebar(parent, notebook, titulo_estabelecimento, nome_usuario, perfil, voltar, abrir_usuarios=None, estilo_notebook="Hotel.TNotebook", sync_tracker=None, paginas_relatorios=None):
    """Navegação lateral para as páginas que já são mantidas pelo Notebook."""
    cores = design.PALETA
    paleta = {
        "sidebar": cores["sidebar"],
        "sidebar_hover": cores["sidebar_hover"],
        "sidebar_text": cores["sidebar_text"],
        "sidebar_muted": cores["sidebar_muted"],
        "bg": cores["bg"],
        "text": cores["text"],
        "muted": cores["muted"],
        "border": cores["border"],
        "blue": cores["primary"],
        "blue_soft": cores["primary_soft"],
    }
    bar = tk.Frame(parent, bg=paleta["sidebar"], width=232)
    bar.pack(side="left", fill="y")
    bar.pack_propagate(False)
    marca = tk.Frame(bar, bg=paleta["sidebar"])
    marca.pack(fill="x", padx=18, pady=(24, 22))
    tk.Label(
        marca, text="▦", bg=paleta["blue"], fg="#FFFFFF",
        font=(design.FONT, 16, "bold"), width=2, height=1,
    ).pack(side="left", padx=(0, 10))
    bloco_marca = tk.Frame(marca, bg=paleta["sidebar"])
    bloco_marca.pack(side="left", fill="x", expand=True)
    tk.Label(
        bloco_marca, text="Proj-Estoque", bg=paleta["sidebar"],
        fg=paleta["sidebar_text"], font=(design.FONT, 12, "bold"), anchor="w",
    ).pack(anchor="w")
    tk.Label(
        bloco_marca, text=titulo_estabelecimento, bg=paleta["sidebar"],
        fg=paleta["sidebar_muted"], font=(design.FONT, 9), anchor="w",
    ).pack(anchor="w", pady=(2, 0))
    tk.Label(
        bar, text="NAVEGAÇÃO", bg=paleta["sidebar"], fg=paleta["sidebar_muted"],
        font=(design.FONT, 8, "bold"), anchor="w",
    ).pack(fill="x", padx=18, pady=(0, 8))
    nav = tk.Frame(bar, bg=paleta["sidebar"])
    nav.pack(fill="x", padx=10)
    paginas_relatorios = paginas_relatorios or {}
    relatorios_abertos = {"valor": False}
    botoes_principais = []
    botoes_relatorios = {}

    def selecionar_pagina(pagina):
        notebook.select(pagina)
        sincronizar_selecao()

    def destacar_botao(botao, ativo, submenu=False):
        botao.configure(
            bg=paleta["blue"] if ativo and not submenu else (
                paleta["blue_soft"] if ativo else paleta["sidebar"]
            ),
            fg=("#FFFFFF" if ativo and not submenu else
                paleta["blue"] if ativo else paleta["sidebar_muted"]),
            activebackground=paleta["blue"] if ativo and not submenu else paleta["sidebar_hover"],
            activeforeground="#FFFFFF" if ativo and not submenu else paleta["sidebar_text"],
        )

    def sincronizar_selecao(_event=None):
        selecionada = notebook.select()
        paginas = notebook.tabs()
        if any(
            chave != "inicio" and str(pagina) == selecionada
            for chave, pagina in paginas_relatorios.items()
        ) and not relatorios_abertos["valor"]:
            relatorios_abertos["valor"] = True
            submenu_relatorios.pack(fill="x", padx=(14, 0), pady=(0, 4))
            botao_relatorios.configure(text="▥   Relatórios   ⌃")
        for indice, botao in enumerate(botoes_principais):
            if indice < 4:
                ativo = indice < len(paginas) and selecionada == paginas[indice]
            else:
                ativo = any(
                    str(pagina) == selecionada
                    for pagina in paginas_relatorios.values()
                )
            destacar_botao(botao, ativo)
        for chave, botao in botoes_relatorios.items():
            pagina = paginas_relatorios.get(chave)
            destacar_botao(botao, pagina is not None and selecionada == str(pagina), submenu=True)

    def alternar_relatorios():
        pagina_inicio = paginas_relatorios.get("inicio")
        if pagina_inicio is not None:
            selecionar_pagina(pagina_inicio)
        relatorios_abertos["valor"] = not relatorios_abertos["valor"]
        if relatorios_abertos["valor"]:
            submenu_relatorios.pack(fill="x", padx=(14, 0), pady=(0, 4))
            botao_relatorios.configure(text="▥   Relatórios   ⌃")
        else:
            submenu_relatorios.pack_forget()
            botao_relatorios.configure(text="▥   Relatórios   ⌄")
        sincronizar_selecao()

    itens = (("⌂", "Visão geral"), ("▤", "Notas"), ("▦", "Produtos"), ("↻", "Controle de Saídas"))
    for indice, (icone, rotulo) in enumerate(itens):
        botao = tk.Button(
            nav, text=f"{icone}   {rotulo}", command=lambda i=indice: selecionar_pagina(i),
            bg=paleta["sidebar"], fg=paleta["sidebar_muted"],
            activebackground=paleta["sidebar_hover"], activeforeground=paleta["sidebar_text"],
            relief="flat", bd=0, padx=12, pady=11, anchor="w",
            font=(design.FONT, 10, "bold"), cursor="hand2",
        )
        botao.pack(fill="x", pady=3)
        botoes_principais.append(botao)

    botao_relatorios = tk.Button(
        nav, text="▥   Relatórios   ⌄", command=alternar_relatorios,
        bg=paleta["sidebar"], fg=paleta["sidebar_muted"],
        activebackground=paleta["sidebar_hover"], activeforeground=paleta["sidebar_text"],
        relief="flat", bd=0, padx=12, pady=11, anchor="w",
        font=(design.FONT, 10, "bold"), cursor="hand2",
    )
    botao_relatorios.pack(fill="x", pady=3)
    botoes_principais.append(botao_relatorios)

    submenu_relatorios = tk.Frame(nav, bg=paleta["sidebar_hover"])
    for chave, rotulo in (("gerencial", "Relatório Gerencial"), ("movimentacoes", "Compras e Saídas")):
        pagina = paginas_relatorios.get(chave)
        if pagina is None:
            continue
        botao = tk.Button(
            submenu_relatorios, text=rotulo,
            command=lambda alvo=pagina: selecionar_pagina(alvo),
            bg=paleta["sidebar"], fg=paleta["sidebar_muted"],
            activebackground=paleta["sidebar_hover"], activeforeground=paleta["sidebar_text"],
            relief="flat", bd=0, padx=12, pady=8, anchor="w",
            font=(design.FONT, 9), cursor="hand2",
        )
        botao.pack(fill="x", padx=5, pady=2)
        botoes_relatorios[chave] = botao

    notebook.bind("<<NotebookTabChanged>>", sincronizar_selecao, add="+")
    if abrir_usuarios:
        tk.Label(
            bar, text="ADMINISTRAÇÃO", bg=paleta["sidebar"],
            fg=paleta["sidebar_muted"], font=(design.FONT, 8, "bold"), anchor="w",
        ).pack(fill="x", padx=18, pady=(22, 7))
        tk.Button(
            bar, text="♙   Usuários", command=abrir_usuarios,
            bg=paleta["sidebar"], fg=paleta["sidebar_muted"],
            activebackground=paleta["sidebar_hover"], activeforeground=paleta["sidebar_text"],
            relief="flat", bd=0, padx=18, pady=11, anchor="w",
            font=(design.FONT, 10, "bold"), cursor="hand2",
        ).pack(fill="x", padx=10)
    footer = tk.Frame(bar, bg=paleta["sidebar"])
    footer.pack(side="bottom", fill="x", padx=13, pady=14)
    tk.Frame(footer, bg=paleta["sidebar_hover"], height=1).pack(fill="x", pady=(0, 12))
    usuario_card = tk.Frame(footer, bg=paleta["sidebar_hover"], padx=10, pady=9)
    usuario_card.pack(fill="x", pady=(0, 10))
    tk.Label(
        usuario_card, text=nome_usuario or "Usuário",
        bg=paleta["sidebar_hover"], fg=paleta["sidebar_text"],
        font=(design.FONT, 9, "bold"), anchor="w",
    ).pack(fill="x")
    tk.Label(
        usuario_card, text=(perfil or "").capitalize(),
        bg=paleta["sidebar_hover"], fg=paleta["sidebar_muted"],
        font=(design.FONT, 8), anchor="w",
    ).pack(fill="x", pady=(2, 0))
    if sync_tracker is not None:
        criar_indicador_sync(footer, sync_tracker).pack(fill="x", pady=(0, 10))
    ttk.Button(footer, text="↩  Voltar ao painel", command=voltar, style="Sidebar.TButton").pack(fill="x")

    try:
        ttk.Style().layout(f"{estilo_notebook}.Tab", [])
    except tk.TclError:
        pass
    notebook.after_idle(lambda: selecionar_pagina(0))
    return bar
