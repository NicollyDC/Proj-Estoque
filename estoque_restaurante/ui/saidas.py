import tkinter as tk
from tkinter import ttk, messagebox

from dados.restaurante.database import q, run
from estoque_restaurante.utils import fmt, now, TIPOS
from estoque_restaurante.config import CNPJ_ESTABELECIMENTO
from ui.design_system import dinheiro
from ui.dashboard import abrir_relatorio_saidas
from estoque_restaurante.front import tree, buttons, form, sel, safe
from estoque_restaurante.ui.saida_detalhes import saida_win

st = None
root_ref = None


# ---------------- REFRESH ---------------- #

def sai_refresh():
    """Atualiza a lista de saídas."""

    st.delete(*st.get_children())

    for s in q("""
        SELECT s.*,
               COUNT(i.id) AS itens,
               COALESCE(SUM(i.subtotal), 0) AS total
        FROM saidas s
        LEFT JOIN itens_saida i
            ON i.saida_id = s.id
        GROUP BY s.id
        ORDER BY s.data_hora DESC, s.id DESC
    """):

        st.insert(
            "",
            "end",
            iid=str(s["id"]),
            values=(
                s["data_hora"],
                s["responsavel"] or "-",
                s["tipo"],
                s["itens"],
                f"R$ {s['total']:.2f}",
            ),
        )


# ---------------- CRUD ---------------- #

@safe
def nova_saida():
    r = form(
        root_ref,
        "Nova saída",
        [
            ("responsavel", "Responsável pela retirada", "entry", None),
            ("tipo", "Tipo da saída", "combo_ro", TIPOS),
        ],
        {"tipo": "uso e consumo"},
    )

    if not r:
        return

    responsavel = (r.get("responsavel") or "").strip()
    tipo = r.get("tipo") or "uso e consumo"

    if not responsavel:
        messagebox.showwarning(
            "Nova saída",
            "Informe o responsável pela retirada."
        )
        return

    if tipo not in TIPOS:
        messagebox.showwarning("Nova saída", "Selecione o tipo da saída.")
        return

    cur = run("""
        INSERT INTO saidas(
            responsavel,
            tipo,
            data_hora
        )
        VALUES (?, ?, ?)
    """, (
        responsavel,
        tipo,
        now(),
    ))

    sai_refresh()
    saida_win(root_ref, cur.lastrowid)
    sai_refresh()


@safe
def editar_saida():
    sid = sel(st)

    if not sid:
        messagebox.showwarning(
            "Atenção",
            "Selecione uma saída."
        )
        return

    saida_win(root_ref, int(sid))
    sai_refresh()


@safe
def excluir_saida():
    sid = sel(st)

    if not sid:
        return

    if messagebox.askyesno(
        "Excluir",
        "Excluir esta saída e todos os seus itens?"
    ):
        run("DELETE FROM saidas WHERE id=?", (sid,))
        sai_refresh()


# ---------------- ABA ---------------- #

def criar_aba_saidas(notebook, root):
    global st, root_ref

    root_ref = root

    aba = ttk.Frame(notebook)
    notebook.add(aba, text="↗  Controle de Saídas")

    st = tree(
        aba,
        [
            ("data", "Data e hora", 150),
            ("resp", "Responsável", 180),
            ("tipo", "Tipo", 120),
            ("itens", "Itens", 70),
            ("total", "Valor total", 120),
        ],
    )

    buttons(
        aba,
        [
            ("Nova saída", nova_saida),
            ("Abrir saída", editar_saida),
            ("Excluir saída", excluir_saida),
            ("📋 Controle de Saídas", lambda: abrir_relatorio_saidas(root, q, dinheiro, fmt, "Restaurante", CNPJ_ESTABELECIMENTO)),
            ("Atualizar", sai_refresh),
        ],
    )

    st.bind("<Double-1>", lambda e: editar_saida())

    def atualizar_ao_selecionar(_event=None):
        if str(notebook.select()) == str(aba):
            sai_refresh()

    notebook.bind("<<NotebookTabChanged>>", atualizar_ao_selecionar, add="+")

    sai_refresh()

    return aba
