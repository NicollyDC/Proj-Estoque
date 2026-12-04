"""Consultas e interface compartilhadas do Relatório Gerencial de Estoque."""

import html
import tempfile
import webbrowser
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox

from dados.estoque import ESTOQUE_SQL, normalizar_destinacao, status_estoque
from ui.dashboard import ESTILO_RELATORIO_HTML
from ui.design_system import dinheiro
from ui import design_system as design


DESTINACOES = ("Revenda", "Uso e Consumo")
ORDENACOES = {
    "Nome": "nome",
    "Quantidade em estoque": "quantidade",
    "Valor unitário": "valor_unitario_referencia",
    "Último preço de compra": "ultimo_preco",
    "Custo médio ponderado": "custo_medio",
    "Valor financeiro do estoque": "valor_estoque",
    "Valor potencial de venda": "valor_potencial",
    "Lucro bruto potencial": "lucro_potencial",
    "Margem (%)": "margem_percentual",
}


def _numero(valor):
    try:
        return float(valor)
    except (TypeError, ValueError):
        return 0.0


def _custo_compra(qtd, valor_total, valor_unit):
    qtd = _numero(qtd)
    if qtd <= 0:
        return None
    if valor_unit is not None and _numero(valor_unit) != 0:
        return _numero(valor_unit)
    if valor_total is not None:
        return _numero(valor_total) / qtd
    if valor_unit is not None:
        return _numero(valor_unit)
    return None


def obter_dados_relatorio(conexao, nome="", destinacao="Todas", fornecedor="Todos",
                          situacao="Todos", ordenacao="Nome"):
    """Retorna dados do relatório usando o mesmo saldo oficial do aplicativo."""
    produtos = conexao.execute(ESTOQUE_SQL + " ORDER BY p.nome COLLATE NOCASE").fetchall()
    compras = conexao.execute("""
        SELECT i.produto_id, i.qtd_estoque, i.valor_total, i.valor_unit,
               n.data, n.id AS nota_id, i.id AS item_id
        FROM itens i JOIN notas n ON n.id=i.nota_id
        WHERE i.produto_id IS NOT NULL
        ORDER BY date(n.data), n.id, i.id
    """).fetchall()
    fornecedores = conexao.execute("""
        SELECT produto_id, fornecedor FROM vinculos WHERE fornecedor IS NOT NULL
        UNION
        SELECT i.produto_id, n.fornecedor
        FROM itens i JOIN notas n ON n.id=i.nota_id
        WHERE i.produto_id IS NOT NULL AND n.fornecedor IS NOT NULL
    """).fetchall()
    por_fornecedor = {}
    for linha in fornecedores:
        por_fornecedor.setdefault(linha["produto_id"], set()).add(linha["fornecedor"])

    compras_por_produto = {}
    for linha in compras:
        pid = linha["produto_id"]
        info = compras_por_produto.setdefault(pid, {
            "quantidade": 0.0, "valor": 0.0, "incompleto": False, "ultimo_preco": None
        })
        quantidade = _numero(linha["qtd_estoque"])
        custo = _custo_compra(quantidade, linha["valor_total"], linha["valor_unit"])
        if quantidade > 0:
            info["quantidade"] += quantidade
            if custo is None:
                info["incompleto"] = True
            else:
                info["valor"] += custo * quantidade
        if quantidade > 0:
            info["ultimo_preco"] = custo

    ajustes = conexao.execute("""
        SELECT produto_id,
               SUM(CASE WHEN valor_unit > 0 THEN 1 ELSE 0 END) AS com_custo,
               (SELECT a2.valor_unit FROM ajustes_estoque a2
                WHERE a2.produto_id=ajustes_estoque.produto_id AND a2.valor_unit > 0
                ORDER BY datetime(a2.data_hora) DESC, a2.id DESC LIMIT 1) AS ultimo_custo_ajuste
        FROM ajustes_estoque GROUP BY produto_id
    """).fetchall()
    custo_ajuste_por_produto = {
        linha["produto_id"]: linha["ultimo_custo_ajuste"]
        for linha in ajustes if linha["ultimo_custo_ajuste"] is not None
    }
    ajustes_com_custo = {linha["produto_id"] for linha in ajustes if linha["com_custo"]}

    resultado = []
    termo = (nome or "").strip().casefold()
    fornecedor_alvo = (fornecedor or "Todos").casefold()
    for produto in produtos:
        item = dict(produto)
        quantidade = _numero(item.get("estoque"))
        minimo = _numero(item.get("minimo"))
        destino = normalizar_destinacao(item.get("destinacao"))
        compra = compras_por_produto.get(item["id"], {
            "quantidade": 0.0, "valor": 0.0, "incompleto": False, "ultimo_preco": None
        })
        custo_medio = None
        if compra["quantidade"] > 0 and not compra["incompleto"]:
            custo_medio = compra["valor"] / compra["quantidade"]
        item["quantidade"] = quantidade
        item["destinacao_exibicao"] = destino or "Pendente de classificação"
        item["ultimo_preco"] = compra["ultimo_preco"]
        item["custo_medio"] = custo_medio
        tem_custo = not compra["incompleto"] and (
            custo_medio is not None or item["id"] in ajustes_com_custo
        )
        if quantidade < 0:
            item["valor_estoque"] = None
        elif quantidade == 0:
            item["valor_estoque"] = 0.0
        elif tem_custo:
            item["valor_estoque"] = quantidade * _numero(item.get("valor_unitario"))
        else:
            item["valor_estoque"] = None
        if quantidade > 0:
            custo_referencia = _numero(item.get("valor_unitario")) if tem_custo else None
        elif quantidade == 0:
            custo_referencia = (
                compra["ultimo_preco"] if compra["ultimo_preco"] is not None
                else custo_medio if custo_medio is not None
                else custo_ajuste_por_produto.get(item["id"])
            )
        else:
            custo_referencia = None
        item["valor_unitario_referencia"] = custo_referencia
        preco_venda = item.get("preco_venda") if destino == "Revenda" else None
        item["preco_venda_exibicao"] = preco_venda
        item["valor_potencial"] = (
            quantidade * _numero(preco_venda)
            if preco_venda is not None and quantidade >= 0 else None
        )
        if preco_venda is not None and custo_referencia is not None:
            item["margem_percentual"] = (
                (float(preco_venda) - _numero(custo_referencia)) / float(preco_venda)
            )
            item["lucro_potencial"] = (
                (float(preco_venda) - _numero(custo_referencia)) * quantidade
                if quantidade >= 0 else None
            )
        else:
            item["margem_percentual"] = None
            item["lucro_potencial"] = None
        item["status_estoque"] = status_estoque(quantidade, minimo)[0]
        item["fornecedores"] = por_fornecedor.get(item["id"], set())

        if termo and termo not in (item.get("nome") or "").casefold():
            continue
        if destinacao in DESTINACOES and destino != destinacao:
            continue
        if fornecedor_alvo != "todos" and not any(
            fornecedor_alvo in nome_forn.casefold() for nome_forn in item["fornecedores"]
        ):
            continue
        if situacao == "Com estoque" and quantidade <= 0:
            continue
        if situacao == "Estoque baixo ou zerado" and quantidade > minimo:
            continue
        resultado.append(item)

    chave = ORDENACOES.get(ordenacao, "nome")
    if chave == "nome":
        resultado.sort(key=lambda item: (item.get("nome") or "").casefold())
    else:
        preenchidos = [item for item in resultado if item.get(chave) is not None]
        indisponiveis = [item for item in resultado if item.get(chave) is None]
        preenchidos.sort(key=lambda item: _numero(item.get(chave)), reverse=True)
        resultado = preenchidos + indisponiveis
    return resultado


def resumir_dados(rows):
    quantidade_produtos = len(rows)
    quantidade_total = sum(_numero(row["quantidade"]) for row in rows)
    valor_disponivel = all(row["valor_estoque"] is not None for row in rows if row["quantidade"] != 0)
    valor_total = sum(_numero(row["valor_estoque"]) for row in rows) if valor_disponivel else None
    custo_medio = valor_total / quantidade_total if valor_total is not None and quantidade_total > 0 else None
    revenda = [
        row for row in rows
        if normalizar_destinacao(row.get("destinacao")) == "Revenda"
    ]
    valor_potencial_indisponivel = any(
        _numero(row.get("quantidade")) < 0 for row in revenda
    )
    valor_potencial = None if valor_potencial_indisponivel else sum(
        _numero(row["valor_potencial"])
        for row in revenda if row.get("valor_potencial") is not None
    )
    lucro_indisponivel = any(
        _numero(row.get("quantidade")) != 0 and row.get("lucro_potencial") is None
        for row in revenda
    )
    lucro_potencial = None if lucro_indisponivel else sum(
        _numero(row["lucro_potencial"])
        for row in revenda if row.get("lucro_potencial") is not None
    )
    return {
        "quantidade_produtos": quantidade_produtos,
        "quantidade_total": quantidade_total,
        "valor_total": valor_total,
        "custo_medio": custo_medio,
        "valor_potencial": valor_potencial,
        "lucro_potencial": lucro_potencial,
    }


def _valor_ou_indisponivel(valor):
    return "Indisponível" if valor is None else dinheiro(valor)


def _quantidade_br(valor):
    texto = f"{_numero(valor):,.4f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return texto.rstrip("0").rstrip(",")


def _percentual_br(valor):
    texto = f"{_numero(valor) * 100:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{texto}%"


def _separar_destinacoes(rows):
    return {
        "Revenda": [row for row in rows if normalizar_destinacao(row.get("destinacao")) == "Revenda"],
        "Uso e consumo": [row for row in rows if normalizar_destinacao(row.get("destinacao")) == "Uso e Consumo"],
        "Pendente de classificação": [row for row in rows if not normalizar_destinacao(row.get("destinacao"))],
    }


def gerar_html_relatorio_gerencial(
    rows, estabelecimento, filtros="", detalhado=False, data_referencia=None
):
    """Gera relatório executivo sem alterar os cálculos que originaram os dados."""
    resumo = resumir_dados(rows)
    grupos = _separar_destinacoes(rows)
    emitido = datetime.now().astimezone().strftime("%d/%m/%Y %H:%M")
    referencia = data_referencia or datetime.now().astimezone().strftime("%d/%m/%Y")

    def secao_estoque(titulo, linhas):
        if not linhas:
            return ""
        cabecalho = "<th>Produto</th><th>Unidade</th><th>Quantidade em estoque</th><th>Custo unitário usado</th><th>Valor investido</th>"
        if detalhado:
            cabecalho = "<th>Código</th>" + cabecalho + "<th>Último preço de compra</th><th>Custo médio ponderado</th>"
        corpo = []
        for row in linhas:
            campos = []
            if detalhado:
                campos.append(f"<td>{html.escape(str(row.get('codigo') or ''))}</td>")
            campos.extend((
                f"<td class='produto'>{html.escape(str(row.get('nome') or ''))}</td>",
                f"<td class='centro'>{html.escape(str(row.get('unidade') or ''))}</td>",
                f"<td class='numero'>{html.escape(_quantidade_br(row['quantidade']))}</td>",
                f"<td class='numero custo'>{html.escape(_valor_ou_indisponivel(row['valor_unitario_referencia']))}</td>",
                f"<td class='numero custo'>{html.escape(_valor_ou_indisponivel(row['valor_estoque']))}</td>",
            ))
            if detalhado:
                campos.extend((
                    f"<td class='numero'>{html.escape(_valor_ou_indisponivel(row['ultimo_preco']))}</td>",
                    f"<td class='numero'>{html.escape(_valor_ou_indisponivel(row['custo_medio']))}</td>",
                ))
            corpo.append("<tr>" + "".join(campos) + "</tr>")
        total = resumir_dados(linhas)["valor_total"]
        total_investido = _valor_ou_indisponivel(total)
        quantidade_colunas = 5 + (3 if detalhado else 0)
        return f"""<section class='secao-dados'><h2>{html.escape(titulo)}</h2>
<table><thead><tr>{cabecalho}</tr></thead><tbody>{''.join(corpo)}
<tr class='total'><td colspan='{quantidade_colunas - 1}'>Subtotal de valor investido</td><td class='numero custo'>{html.escape(total_investido)}</td></tr>
</tbody></table></section>"""

    def secao_revenda(linhas):
        if not linhas:
            return ""
        cabecalho = "<th>Produto</th><th>Unidade</th><th>Preço de venda unitário</th><th>Valor estimado de venda</th><th>Lucro bruto estimado</th><th>Margem bruta estimada</th>"
        if detalhado:
            cabecalho = "<th>Código</th>" + cabecalho
        corpo = []
        for row in linhas:
            campos = []
            if detalhado:
                campos.append(f"<td>{html.escape(str(row.get('codigo') or ''))}</td>")
            campos.extend((
                f"<td class='produto'>{html.escape(str(row.get('nome') or ''))}</td>",
                f"<td class='centro'>{html.escape(str(row.get('unidade') or ''))}</td>",
                f"<td class='numero'>{html.escape(_valor_ou_indisponivel(row['preco_venda_exibicao']))}</td>",
                f"<td class='numero'>{html.escape(_valor_ou_indisponivel(row['valor_potencial']))}</td>",
                f"<td class='numero {'negativo' if row['lucro_potencial'] is not None and row['lucro_potencial'] < 0 else 'positivo'}'>{html.escape(_valor_ou_indisponivel(row['lucro_potencial']))}</td>",
                f"<td class='numero'>{html.escape(_percentual_br(row['margem_percentual']) if row['margem_percentual'] is not None else 'Indisponível')}</td>",
            ))
            corpo.append("<tr>" + "".join(campos) + "</tr>")
        total = resumir_dados(linhas)
        colspan = 4 if detalhado else 3
        return f"""<section class='secao-dados'><h2>Estimativa de venda dos produtos para revenda</h2>
<table><thead><tr>{cabecalho}</tr></thead><tbody>{''.join(corpo)}
<tr class='total'><td colspan='{colspan}'>Totais estimados para revenda</td><td class='numero'>{html.escape(_valor_ou_indisponivel(total['valor_potencial']))}</td><td class='numero positivo'>{html.escape(_valor_ou_indisponivel(total['lucro_potencial']))}</td><td></td></tr>
</tbody></table></section>"""

    investido_por_destinacao = {
        titulo: resumir_dados(linhas)["valor_total"]
        for titulo, linhas in grupos.items()
    }
    cartoes = (
        ("Valor investido em estoque", _valor_ou_indisponivel(resumo["valor_total"]), "Custo estimado dos produtos disponíveis."),
        ("Total de produtos diferentes", str(resumo["quantidade_produtos"]), "Produtos distintos incluídos neste relatório."),
        ("Valor estimado de venda", _valor_ou_indisponivel(resumo["valor_potencial"]), "Estimativa se todos os produtos para revenda forem vendidos."),
        ("Lucro bruto estimado", _valor_ou_indisponivel(resumo["lucro_potencial"]), "Antes de impostos e despesas do estabelecimento."),
    )
    indicadores = "".join(
        f"<article class='indicador'><h2>{html.escape(titulo)}</h2><strong class='{('negativo' if resumo['lucro_potencial'] is not None and resumo['lucro_potencial'] < 0 else 'positivo') if indice == 3 else ('custo' if indice in (0, 2) else 'neutro')}'>{html.escape(valor)}</strong><p>{html.escape(descricao)}</p></article>"
        for indice, (titulo, valor, descricao) in enumerate(cartoes)
    )
    subtotais = "".join(
        f"<li><strong>{html.escape(titulo)}:</strong> {html.escape(_valor_ou_indisponivel(valor))}</li>"
        for titulo, valor in investido_por_destinacao.items() if grupos[titulo]
    )
    secao_revenda_estoque = secao_estoque("Produtos destinados à revenda", grupos["Revenda"])
    secao_uso = secao_estoque("Produtos destinados ao uso e consumo", grupos["Uso e consumo"])
    secao_pendentes = secao_estoque("Produtos pendentes de classificação", grupos["Pendente de classificação"])
    escopo = "Relatório detalhado" if detalhado else "Relatório resumido"
    nota_detalhe = """<p class='nota'>O custo médio ponderado é calculado a partir do histórico de compras com custos identificados. O valor investido e o custo unitário usado seguem a valorização atual do estoque, que também considera ajustes de estoque registrados. Por isso, o custo médio pode estar indisponível enquanto o estoque ainda apresenta valor calculado. As regras de cálculo do sistema foram mantidas.</p>""" if detalhado else ""
    return f"""<!DOCTYPE html><html lang='pt-BR'><head><meta charset='utf-8'>
<title>{escopo} - Estoque</title><style>
@page {{ size: A4 landscape; margin: 14mm; @bottom-right {{ content: "Página " counter(page) " de " counter(pages); font: 10pt Arial, sans-serif; color: #334155; }} }}
* {{ box-sizing: border-box; }}
body {{ font: 12pt Arial, Helvetica, sans-serif; line-height: 1.4; color: #172033; margin: 0; }}
h1 {{ font-size: 20pt; margin: 0 0 5pt; color: #17365d; }}
h2 {{ font-size: 15pt; margin: 0 0 9pt; color: #17365d; }}
.meta {{ display: grid; grid-template-columns: repeat(2, minmax(0,1fr)); gap: 6pt 18pt; margin: 12pt 0; }}
.meta p {{ margin: 0; }}
.aviso {{ padding: 9pt 11pt; background: #eff6ff; border-left: 4px solid #17365d; margin: 12pt 0; }}
.indicadores {{ display: grid; grid-template-columns: repeat(2, minmax(0,1fr)); gap: 9pt; margin: 14pt 0; }}
.indicador {{ border: 1px solid #94a3b8; padding: 10pt; break-inside: avoid; }}
.indicador h2 {{ font-size: 12pt; margin: 0 0 4pt; }} .indicador strong {{ color: #17365d; font-size: 20pt; }}
.indicador p {{ margin: 4pt 0 0; font-size: 12pt; }}
.subtotais {{ margin: 8pt 0 14pt; padding: 10pt 14pt; background: #f1f5f9; }}
.subtotais h2 {{ font-size: 14pt; }} .subtotais li {{ margin: 3pt 0; }}
.secao-dados {{ margin: 18pt 0; break-inside: auto; }}
.secao-dados h2 {{ break-after: avoid; }}
table {{ width: 100%; border-collapse: collapse; table-layout: auto; font-size: 12pt; }}
thead {{ display: table-header-group; }}
tr {{ break-inside: avoid; }}
th, td {{ border: 1px solid #94a3b8; padding: 7pt 8pt; vertical-align: top; }}
th {{ background: #dbeafe; color: #172033; font-size: 12pt; font-weight: bold; text-align: left; }}
td.produto {{ text-align: left; min-width: 32mm; }}
td.numero {{ text-align: right; white-space: nowrap; }} td.centro {{ text-align: center; }}
td.custo, strong.custo {{ color: #17365d; font-weight: bold; }} td.positivo, strong.positivo {{ color: #166534; font-weight: bold; }}
td.negativo, strong.negativo {{ color: #991B1B; font-weight: bold; }}
strong.neutro {{ color: #172033; }}
tbody tr:nth-child(even) {{ background: #f1f5f9; }}
tr.total {{ background: #dbeafe !important; font-weight: bold; }} tr.total td {{ border-top: 2px solid #17365d; }}
.nota {{ margin-top: 12pt; padding: 9pt; border: 1px solid #94a3b8; }}
@media screen {{ body {{ max-width: 1200px; margin: 24px auto; padding: 24px; background: #fff; box-shadow: 0 2px 14px #0002; }} }}
</style></head><body>
<header><h1>{escopo} do Estoque</h1><div class='meta'>
<p><strong>Estabelecimento:</strong> {html.escape(estabelecimento)}</p><p><strong>Emitido em:</strong> {html.escape(emitido)}</p>
<p><strong>Data de referência do estoque:</strong> {html.escape(referencia)}</p><p><strong>Filtros:</strong> {html.escape(filtros or 'Todos os produtos')}</p>
</div></header>
<section><h2>Resumo financeiro do estoque</h2><div class='indicadores'>{indicadores}</div>
<div class='subtotais'><h2>Valor investido por destinação</h2><ul>{subtotais}</ul></div>
<p class='aviso'>Os valores estimados de venda e de lucro não representam vendas realizadas nem dinheiro já recebido. O lucro bruto estimado ainda não desconta impostos, despesas operacionais ou outros gastos.</p></section>
{secao_revenda_estoque}{secao_revenda(grupos['Revenda'])}{secao_uso}{secao_pendentes}{nota_detalhe}
</body></html>"""


def gerar_html_fluxo_individual(titulo, estabelecimento, filtro_periodo, periodos,
                                totais, detalhes, formatar_dinheiro, formatar_numero):
    """Gera somente compras ou somente saídas para impressão independente."""
    linhas = "".join(
        f"<tr><td>{html.escape(periodo['exibicao'])}</td><td class='num'>{html.escape(formatar_dinheiro(valor))}</td></tr>"
        for periodo, valor in zip(periodos, totais)
    )
    total = sum(float(valor or 0) for valor in totais)
    detalhamento = ""
    if detalhes:
        itens = []
        for periodo, item in detalhes:
            qtd = f"{formatar_numero(item.get('quantidade', 0))} {item.get('unidade_base', '')}".strip()
            itens.append(
                "<tr>" +
                f"<td>{html.escape(periodo)}</td><td>{html.escape(str(item.get('produto') or ''))}</td>"+
                f"<td>{html.escape(str(item.get('origem') or ''))}</td><td class='num'>{html.escape(qtd)}</td>"+
                f"<td class='num'>{html.escape(formatar_dinheiro(item.get('valor', 0)))}</td></tr>"
            )
        detalhamento = "<h2>Detalhamento por produto</h2><table><thead><tr><th>Período</th><th>Produto</th><th>Origem</th><th>Quantidade</th><th>Valor</th></tr></thead><tbody>" + "".join(itens) + "</tbody></table>"
    emitido = datetime.now().astimezone().strftime("%d/%m/%Y %H:%M")
    return f"""<!DOCTYPE html><html lang='pt-BR'><head><meta charset='utf-8'><title>{html.escape(titulo)}</title>
<style>{ESTILO_RELATORIO_HTML}
.num {{ text-align: right; white-space: nowrap; }}
.detalhamento {{ margin-top: 18pt; }}
</style></head><body>
<div class='cabecalho'><div class='titulo'>{html.escape(titulo)}</div><div class='subtitulo'>Relatório de movimentações do estoque</div></div>
<div class='informacoes'><div class='info-card'><span class='info-label'>Estabelecimento</span><span class='info-valor'>{html.escape(estabelecimento)}</span></div>
<div class='info-card'><span class='info-label'>Período e filtros</span><span class='info-valor'>{html.escape(filtro_periodo)}</span></div>
<div class='info-card'><span class='info-label'>Emitido em</span><span class='info-valor'>{html.escape(emitido)}</span></div></div>
<div class='secao'>Valores por período</div><table><thead><tr><th>Período</th><th>Valor</th></tr></thead><tbody>{linhas}
<tr class='total'><td>TOTAL</td><td class='num'>{html.escape(formatar_dinheiro(total))}</td></tr></tbody></table>
{f"<div class='detalhamento'>{detalhamento}</div>" if detalhamento else ""}
</body></html>"""


def filtrar_detalhes_fluxo(detalhes, escopo):
    """Separa detalhes de compras e saídas para impressão individual."""
    if escopo == "compras":
        return [(periodo, item) for periodo, item in detalhes if item.get("tipo") == "Compra"]
    return [
        (periodo, item) for periodo, item in detalhes
        if item.get("tipo") not in {"Compra", "Ajuste de estoque"}
    ]


def abrir_html_para_impressao(html_texto, parent):
    try:
        arquivo = tempfile.NamedTemporaryFile(delete=False, suffix=".html", mode="w", encoding="utf-8")
        arquivo.write(html_texto)
        arquivo.close()
        webbrowser.open_new_tab(Path(arquivo.name).as_uri())
        messagebox.showinfo(
            "Relatório aberto",
            "O relatório foi aberto no navegador. Use Ctrl + P para escolher a impressora.",
            parent=parent,
        )
    except Exception:
        messagebox.showerror(
            "Erro ao abrir relatório",
            "Não foi possível abrir o relatório para impressão. Tente novamente.",
            parent=parent,
        )


def criar_conteudo_rolavel(parent, cor_fundo=None):
    """Monta o conteúdo vertical rolável da aba de relatórios."""
    hospedeiro = ttk.Frame(parent)
    hospedeiro.pack(fill="both", expand=True)
    canvas = tk.Canvas(hospedeiro, highlightthickness=0, background=cor_fundo or design.PALETA["bg"])
    barra = ttk.Scrollbar(hospedeiro, orient="vertical", command=canvas.yview)
    conteudo = tk.Frame(canvas, background=cor_fundo or design.PALETA["bg"])
    janela = canvas.create_window((0, 0), window=conteudo, anchor="nw")
    canvas.configure(yscrollcommand=barra.set)
    conteudo.bind("<Configure>", lambda _evento: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.bind("<Configure>", lambda evento: canvas.itemconfigure(janela, width=evento.width))
    canvas.pack(side="left", fill="both", expand=True)
    barra.pack(side="right", fill="y")
    return conteudo


def criar_pagina_inicial_relatorios(
    notebook, pagina_gerencial, pagina_movimentacoes, pagina=None
):
    """Cria a página inicial que encaminha para cada relatório."""
    if pagina is None:
        pagina = ttk.Frame(notebook)
        notebook.add(pagina, text="Relatórios")
    cores = design.PALETA

    conteudo = tk.Frame(pagina, bg=cores["bg"])
    conteudo.pack(fill="both", expand=True, padx=28, pady=26)

    tk.Label(
        conteudo, text="Relatórios", bg=cores["bg"], fg=cores["text"],
        font=(design.FONT, 23, "bold"), anchor="w",
    ).pack(fill="x")
    tk.Label(
        conteudo, text="Selecione o relatório que deseja consultar.",
        bg=cores["bg"], fg=cores["muted"], font=(design.FONT, 10), anchor="w",
    ).pack(fill="x", pady=(4, 18))

    cartoes = (
        (
            "◷", "Relatório Gerencial",
            "Análise financeira, valorização do estoque, custos e preços de venda.",
            pagina_gerencial,
        ),
        (
            "↔", "Compras e Saídas",
            "Acompanhe o fluxo de movimentações do estoque por período.",
            pagina_movimentacoes,
        ),
    )

    for icone, titulo, descricao, destino in cartoes:
        fundo_normal = cores["surface"]
        cartao = tk.Frame(
            conteudo, bg=fundo_normal, highlightthickness=1,
            highlightbackground=cores["border"], cursor="hand2", padx=16, pady=14,
        )
        cartao.pack(fill="x", pady=6)
        linha_titulo = tk.Frame(cartao, bg=fundo_normal)
        linha_titulo.pack(fill="x")
        tk.Label(
            linha_titulo, text=icone, bg=fundo_normal, fg=cores["muted"],
            font=(design.FONT, 16),
        ).pack(side="left", padx=(0, 10))
        tk.Label(
            linha_titulo, text=titulo, bg=fundo_normal, fg=cores["text"],
            font=(design.FONT, 11, "bold"), anchor="w",
        ).pack(side="left", fill="x", expand=True)
        tk.Label(
            cartao, text=descricao, bg=fundo_normal, fg=cores["muted"],
            font=(design.FONT, 9), anchor="w", justify="left", wraplength=760,
        ).pack(fill="x", padx=(29, 0), pady=(4, 0))

        def vincular_clique(widget, alvo=destino):
            widget.configure(cursor="hand2")
            widget.bind(
                "<Button-1>",
                lambda _event, destino=alvo: notebook.select(destino),
            )
            for filho in widget.winfo_children():
                vincular_clique(filho, alvo)

        vincular_clique(cartao)

    return pagina


def criar_relatorio_gerencial(parent, conexao, estabelecimento):
    """Cria a página acessível do relatório gerencial sem alterar seus cálculos."""
    paleta = design.PALETA
    area = ttk.Frame(parent, padding=(18, 14))
    area.pack(fill="both", expand=True)
    estilo = ttk.Style(parent)
    estilo.configure(
        "Gerencial.Treeview", background=paleta["surface"],
        fieldbackground=paleta["surface"], foreground=paleta["text"],
        rowheight=42, font=("Arial", 12), borderwidth=0,
    )
    estilo.configure(
        "Gerencial.Treeview.Heading", background=paleta["surface2"],
        foreground=paleta["text"], font=("Arial", 12, "bold"),
        padding=(10, 10), relief="flat",
    )
    estilo.map("Gerencial.Treeview", background=[("selected", paleta["selection"])])
    estilo.configure("Gerencial.TNotebook.Tab", font=("Arial", 12, "bold"), padding=(16, 11))

    cabecalho = ttk.Frame(area)
    cabecalho.pack(fill="x", pady=(0, 10))
    ttk.Label(cabecalho, text="Relatório Gerencial", font=("Arial", 21, "bold")).pack(side="left", anchor="w")
    dados_atuais = [[]]

    nome_var = tk.StringVar()
    destino_var = tk.StringVar(value="Todas")
    fornecedor_var = tk.StringVar(value="Todos")
    situacao_var = tk.StringVar(value="Todos")
    ordem_var = tk.StringVar(value="Nome")
    detalhado_var = tk.BooleanVar(value=False)

    controles = ttk.LabelFrame(area, text="Filtros", padding=12)
    controles.pack(fill="x", pady=(0, 10))
    ttk.Label(controles, text="Buscar produto:", font=("Arial", 12)).grid(row=0, column=0, sticky="w", padx=(0, 6), pady=5)
    busca = ttk.Entry(controles, textvariable=nome_var, width=24, font=("Arial", 12))
    busca.grid(row=0, column=1, sticky="ew", padx=(0, 18), pady=5, ipady=4)
    ttk.Label(controles, text="Destinação:", font=("Arial", 12)).grid(row=0, column=2, sticky="w", padx=(0, 6), pady=5)
    destino = ttk.Combobox(controles, textvariable=destino_var, values=("Todas", *DESTINACOES), state="readonly", width=20, font=("Arial", 12))
    destino.grid(row=0, column=3, sticky="ew", padx=(0, 18), pady=5, ipady=3)
    ttk.Label(controles, text="Fornecedor:", font=("Arial", 12)).grid(row=1, column=0, sticky="w", padx=(0, 6), pady=5)
    fornecedor = ttk.Combobox(controles, textvariable=fornecedor_var, state="readonly", width=24, font=("Arial", 12))
    fornecedor.grid(row=1, column=1, sticky="ew", padx=(0, 18), pady=5, ipady=3)
    ttk.Label(controles, text="Situação do estoque:", font=("Arial", 12)).grid(row=1, column=2, sticky="w", padx=(0, 6), pady=5)
    situacao = ttk.Combobox(controles, textvariable=situacao_var, values=("Todos", "Com estoque", "Estoque baixo ou zerado"), state="readonly", width=22, font=("Arial", 12))
    situacao.grid(row=1, column=3, sticky="ew", padx=(0, 18), pady=5, ipady=3)
    ttk.Label(controles, text="Ordenar por:", font=("Arial", 12)).grid(row=2, column=0, sticky="w", padx=(0, 6), pady=5)
    ordenacao = ttk.Combobox(controles, textvariable=ordem_var, values=tuple(ORDENACOES), state="readonly", width=24, font=("Arial", 12))
    ordenacao.grid(row=2, column=1, sticky="ew", padx=(0, 18), pady=5, ipady=3)
    ttk.Checkbutton(
        controles, text="Mostrar dados técnicos: código, último preço e custo médio",
        variable=detalhado_var, style="App.TCheckbutton",
    ).grid(row=2, column=2, columnspan=2, sticky="w", pady=5)
    controles.columnconfigure(1, weight=1)
    controles.columnconfigure(3, weight=1)

    indicadores = ttk.Frame(area)
    indicadores.pack(fill="x", pady=(0, 8))
    indicadores_vars = [tk.StringVar(value="—") for _ in range(4)]
    indicador_info = (
        ("Valor investido em estoque", "Custo estimado dos produtos disponíveis."),
        ("Total de produtos diferentes", "Produtos distintos incluídos neste relatório."),
        ("Valor estimado de venda", "Se todos os itens para revenda forem vendidos."),
        ("Lucro bruto estimado", "Antes de impostos e despesas do estabelecimento."),
    )
    cores_indicador = ("#17365D", "#172033", "#17365D", "#166534")
    rotulos_indicador = []
    for indice, ((titulo, descricao), var) in enumerate(zip(indicador_info, indicadores_vars)):
        linha, coluna = divmod(indice, 2)
        card = tk.Frame(indicadores, bg=paleta["surface"], highlightthickness=1,
                        highlightbackground=paleta["border"], padx=14, pady=10)
        card.grid(row=linha, column=coluna, sticky="nsew", padx=5, pady=5)
        tk.Label(card, text=titulo, bg=paleta["surface"], fg=paleta["text"],
                 font=("Arial", 12, "bold"), anchor="w").pack(fill="x")
        valor_rotulo = tk.Label(card, textvariable=var, bg=paleta["surface"], fg=cores_indicador[indice],
                                font=("Arial", 19, "bold"), anchor="w")
        valor_rotulo.pack(fill="x", pady=(3, 2))
        rotulos_indicador.append(valor_rotulo)
        tk.Label(card, text=descricao, bg=paleta["surface"], fg=paleta["muted"],
                 font=("Arial", 12), anchor="w", justify="left", wraplength=460).pack(fill="x")
        indicadores.columnconfigure(coluna, weight=1, uniform="indicadores")

    ttk.Label(
        area,
        text="Valores estimados de venda e lucro não são vendas realizadas nem dinheiro já recebido.",
        font=("Arial", 12, "bold"), foreground=paleta["text"],
    ).pack(anchor="w", pady=(0, 8))

    abas = ttk.Notebook(area, style="Gerencial.TNotebook")
    abas.pack(fill="both", expand=True)
    definicoes = {
        "Revenda": {
            "base": ("nome", "unidade", "quantidade", "custo", "investimento", "preco", "venda", "lucro", "margem"),
            "detalhes": ("codigo", "ultimo_preco", "custo_medio"),
            "titulos": {
                "codigo": ("Código", 105, "center", 85), "nome": ("Produto", 260, "w", 190),
                "unidade": ("Unidade", 100, "center", 80), "quantidade": ("Quantidade em estoque", 170, "e", 140),
                "custo": ("Custo unitário usado", 180, "e", 150), "investimento": ("Valor investido", 180, "e", 150),
                "preco": ("Preço de venda unitário", 190, "e", 155), "venda": ("Valor estimado de venda", 200, "e", 165),
                "lucro": ("Lucro bruto estimado", 190, "e", 155), "margem": ("Margem estimada", 155, "e", 130),
                "ultimo_preco": ("Último preço de compra", 190, "e", 160), "custo_medio": ("Custo médio ponderado", 200, "e", 165),
            },
        },
        "Uso e consumo": {
            "base": ("nome", "unidade", "quantidade", "custo", "investimento"),
            "detalhes": ("codigo", "ultimo_preco", "custo_medio"),
            "titulos": {
                "codigo": ("Código", 105, "center", 85), "nome": ("Produto", 310, "w", 210),
                "unidade": ("Unidade", 110, "center", 85), "quantidade": ("Quantidade em estoque", 185, "e", 150),
                "custo": ("Custo unitário usado", 195, "e", 155), "investimento": ("Valor investido", 205, "e", 165),
                "ultimo_preco": ("Último preço de compra", 195, "e", 160), "custo_medio": ("Custo médio ponderado", 205, "e", 165),
            },
        },
        "Pendente de classificação": {
            "base": ("nome", "unidade", "quantidade", "custo", "investimento"),
            "detalhes": ("codigo", "ultimo_preco", "custo_medio"),
            "titulos": {
                "codigo": ("Código", 105, "center", 85), "nome": ("Produto", 310, "w", 210),
                "unidade": ("Unidade", 110, "center", 85), "quantidade": ("Quantidade em estoque", 185, "e", 150),
                "custo": ("Custo unitário usado", 195, "e", 155), "investimento": ("Valor investido", 205, "e", 165),
                "ultimo_preco": ("Último preço de compra", 195, "e", 160), "custo_medio": ("Custo médio ponderado", 205, "e", 165),
            },
        },
    }
    tabelas = {}
    ajustadores = {}
    textos_subtotais = {}
    for grupo, definicao in definicoes.items():
        pagina = ttk.Frame(abas, padding=(10, 9))
        abas.add(pagina, text=grupo)
        resumo_grupo = tk.StringVar(value="Carregando dados do grupo…")
        textos_subtotais[grupo] = resumo_grupo
        tk.Label(pagina, textvariable=resumo_grupo, bg=paleta["bg"], fg=paleta["text"],
                 font=("Arial", 12, "bold"), anchor="w").pack(fill="x", pady=(0, 8))
        quadro = ttk.Frame(pagina)
        quadro.pack(fill="both", expand=True)
        colunas = definicao["base"] + definicao["detalhes"]
        tabela = ttk.Treeview(quadro, columns=colunas, show="headings",
                              style="Gerencial.Treeview", selectmode="browse")
        for chave in colunas:
            titulo, largura, ancora, minimo = definicao["titulos"][chave]
            tabela.heading(chave, text=titulo, anchor=ancora)
            tabela.column(chave, width=largura, minwidth=minimo, stretch=False, anchor=ancora)
        tabela.tag_configure("par", background="#F1F5F9")
        tabela.tag_configure("impar", background="#FFFFFF")
        tabela.tag_configure("lucro_positivo", foreground="#166534")
        tabela.tag_configure("lucro_negativo", foreground="#991B1B")
        barra_y = ttk.Scrollbar(quadro, orient="vertical", command=tabela.yview)
        barra_x = ttk.Scrollbar(quadro, orient="horizontal", command=tabela.xview)
        tabela.configure(yscrollcommand=barra_y.set, xscrollcommand=barra_x.set)
        tabela.grid(row=0, column=0, sticky="nsew")
        barra_y.grid(row=0, column=1, sticky="ns")
        barra_x.grid(row=1, column=0, sticky="ew")
        quadro.rowconfigure(0, weight=1)
        quadro.columnconfigure(0, weight=1)
        tabelas[grupo] = (tabela, definicao)

        def ajustar_colunas(event, tree=tabela, defs=definicao, barra=barra_x):
            disponivel = max(0, event.width - 24)
            cols = defs["base"] + (defs["detalhes"] if detalhado_var.get() else ())
            bases = [defs["titulos"][col][1] for col in cols]
            minimos = [defs["titulos"][col][3] for col in cols]
            if sum(bases) > disponivel:
                larguras = bases
                barra.grid()
            else:
                barra.grid_remove()
                sobra = disponivel - sum(bases)
                larguras = list(bases)
                indice_nome = cols.index("nome") if "nome" in cols else 0
                proporcao_nome = int(sobra * 0.60)
                larguras[indice_nome] += proporcao_nome
                outras = [i for i in range(len(cols)) if i != indice_nome]
                if outras:
                    incremento = (sobra - proporcao_nome) // len(outras)
                    for indice in outras:
                        larguras[indice] += incremento
            for col, largura, minimo in zip(cols, larguras, minimos):
                tree.column(col, width=max(minimo, largura))

        quadro.bind("<Configure>", ajustar_colunas, add="+")
        ajustadores[grupo] = ajustar_colunas

    def mostrar_ajuda():
        janela = tk.Toplevel(parent.winfo_toplevel())
        janela.title("Ajuda do Relatório Gerencial")
        design.configurar_janela(janela, 900, 720, 700, 540)
        janela.transient(parent.winfo_toplevel())
        titulo = ttk.Frame(janela, padding=(22, 18, 22, 8))
        titulo.pack(fill="x")
        ttk.Label(titulo, text="Como entender este relatório",
                  font=("Arial", 20, "bold")).pack(anchor="w")
        corpo = ttk.Frame(janela, padding=(22, 0, 22, 12))
        corpo.pack(fill="both", expand=True)
        texto = tk.Text(corpo, wrap="word", font=("Arial", 12), spacing1=3,
                        spacing3=7, padx=14, pady=14, bg=paleta["surface"],
                        fg=paleta["text"], relief="solid", borderwidth=1)
        barra = ttk.Scrollbar(corpo, orient="vertical", command=texto.yview)
        texto.configure(yscrollcommand=barra.set)
        texto.pack(side="left", fill="both", expand=True)
        barra.pack(side="right", fill="y")
        texto.insert("1.0", (
            "Quantidade em estoque: quantas unidades estão disponíveis agora.\n"
            "Valor unitário: custo por unidade usado na valorização atual do estoque.\n"
            "Último preço de compra: custo da compra mais recente com valor identificado.\n"
            "Custo médio ponderado: média dos custos das compras, considerando as quantidades compradas.\n"
            "Valor investido em estoque: custo estimado dos produtos que permanecem disponíveis.\n"
            "Preço de venda: preço por unidade cadastrado para produtos destinados à revenda.\n"
            "Valor estimado de venda: quanto seria recebido se todo o estoque para revenda fosse vendido pelo preço cadastrado.\n"
            "Lucro bruto estimado: diferença entre o valor estimado de venda e o custo dos produtos para revenda. Não é uma venda realizada e ainda não desconta impostos, despesas ou outros gastos.\n"
            "Margem bruta estimada: parte do preço de venda que corresponde ao lucro bruto.\n\n"
            "Exemplo: 10 unidades custaram R$ 5,00 cada e serão vendidas por R$ 8,00 cada. O valor investido é R$ 50,00; o valor estimado de venda é R$ 80,00; o lucro bruto estimado é R$ 30,00; e a margem bruta estimada é 37,5%.\n\n"
            "Revenda: produtos que podem ser vendidos ao cliente. Uso e consumo: produtos utilizados pelo estabelecimento e sem estimativa de venda. Pendente de classificação: produtos cujo uso ainda não foi definido.\n\n"
            "Por que o custo médio pode estar indisponível enquanto existe valor no estoque? O custo médio usa o histórico de compras com custos identificados. O custo unitário usado e o valor investido seguem a valorização atual do estoque, que também pode incluir ajuste de estoque com custo informado, como o estoque inicial. As regras atuais foram mantidas."
        ))
        texto.configure(state="disabled")
        ttk.Button(janela, text="Fechar", command=janela.destroy,
                   style="Padrao.TButton").pack(anchor="e", padx=22, pady=(0, 18), ipady=4)

    ttk.Button(cabecalho, text="❓ Ajuda: entenda este relatório", command=mostrar_ajuda,
               style="Padrao.TButton").pack(side="right", padx=(8, 0), ipady=4)

    def abrir_selecao_impressao():
        janela = tk.Toplevel(parent.winfo_toplevel())
        janela.title("Imprimir relatório gerencial")
        design.configurar_janela(janela, 620, 440, 540, 400)
        janela.transient(parent.winfo_toplevel())
        janela.grab_set()
        quadro = ttk.Frame(janela, padding=24)
        quadro.pack(fill="both", expand=True)
        ttk.Label(quadro, text="Escolha a versão do relatório",
                  font=("Arial", 18, "bold")).pack(anchor="w", pady=(0, 12))
        versao = tk.StringVar(value="resumido")
        ttk.Radiobutton(quadro, text="Relatório gerencial resumido", value="resumido", variable=versao).pack(anchor="w", pady=(8, 2))
        ttk.Label(quadro, text="Indicadores, produtos, custos e estimativas essenciais.",
                  wraplength=520, font=("Arial", 12)).pack(anchor="w", padx=(28, 0))
        ttk.Radiobutton(quadro, text="Relatório gerencial detalhado", value="detalhado", variable=versao).pack(anchor="w", pady=(18, 2))
        ttk.Label(quadro, text="Inclui código, último preço de compra e custo médio ponderado.",
                  wraplength=520, font=("Arial", 12)).pack(anchor="w", padx=(28, 0))

        def visualizar():
            filtros = (
                f"Busca: {nome_var.get() or 'todas'}; destinação: {destino_var.get()}; "
                f"fornecedor: {fornecedor_var.get()}; estoque: {situacao_var.get()}; "
                f"ordenação: {ordem_var.get()}"
            )
            documento = gerar_html_relatorio_gerencial(
                dados_atuais[0], estabelecimento, filtros,
                detalhado=versao.get() == "detalhado",
            )
            janela.destroy()
            abrir_html_para_impressao(documento, parent.winfo_toplevel())

        botoes = ttk.Frame(quadro)
        botoes.pack(side="bottom", fill="x", pady=(20, 0))
        ttk.Button(botoes, text="Fechar", command=janela.destroy,
                   style="Padrao.TButton").pack(side="right", padx=(8, 0), ipady=4)
        ttk.Button(botoes, text="Pré-visualizar e imprimir", command=visualizar,
                   style="Primario.TButton").pack(side="right", ipady=4)

    ttk.Button(cabecalho, text="🖨 Imprimir relatório gerencial",
               command=abrir_selecao_impressao, style="Primario.TButton").pack(side="right", padx=(8, 0), ipady=4)

    def atualizar(*_):
        fornecedores_disponiveis = sorted({
            nome_forn for row in obter_dados_relatorio(conexao)
            for nome_forn in row["fornecedores"]
        }, key=str.casefold)
        fornecedor.configure(values=("Todos", *fornecedores_disponiveis))
        if fornecedor_var.get() not in ("Todos", *fornecedores_disponiveis):
            fornecedor_var.set("Todos")
        rows = obter_dados_relatorio(
            conexao, nome_var.get(), destino_var.get(), fornecedor_var.get(),
            situacao_var.get(), ordem_var.get()
        )
        dados_atuais[0] = rows
        grupos = _separar_destinacoes(rows)
        for grupo, (tabela, definicao) in tabelas.items():
            linhas = grupos[grupo]
            tabela.delete(*tabela.get_children())
            colunas_exibidas = definicao["base"] + (
                definicao["detalhes"] if detalhado_var.get() else ()
            )
            for indice, row in enumerate(linhas):
                revenda = grupo == "Revenda"
                valores = {
                    "codigo": row.get("codigo") or "",
                    "nome": row.get("nome") or "",
                    "unidade": row.get("unidade") or "",
                    "quantidade": _quantidade_br(row["quantidade"]),
                    "custo": _valor_ou_indisponivel(row["valor_unitario_referencia"]),
                    "investimento": _valor_ou_indisponivel(row["valor_estoque"]),
                    "preco": _valor_ou_indisponivel(row["preco_venda_exibicao"]) if revenda else "",
                    "venda": _valor_ou_indisponivel(row["valor_potencial"]) if revenda else "",
                    "lucro": _valor_ou_indisponivel(row["lucro_potencial"]) if revenda else "",
                    "margem": _percentual_br(row["margem_percentual"]) if revenda and row["margem_percentual"] is not None else ("Indisponível" if revenda else ""),
                    "ultimo_preco": _valor_ou_indisponivel(row["ultimo_preco"]),
                    "custo_medio": _valor_ou_indisponivel(row["custo_medio"]),
                }
                tags = ["par" if indice % 2 else "impar"]
                lucro = row.get("lucro_potencial")
                if revenda and lucro is not None:
                    tags.append("lucro_negativo" if lucro < 0 else "lucro_positivo")
                tabela.insert(
                    "", "end", values=tuple(valores[chave] for chave in colunas_exibidas),
                    tags=tuple(tags),
                )
            tabela.configure(displaycolumns=colunas_exibidas)
            tabela.after_idle(
                lambda q=tabela.master, ajustar=ajustadores[grupo]:
                ajustar(type("Evento", (), {"width": q.winfo_width()})())
            )
            resumo_grupo = resumir_dados(linhas)
            textos_subtotais[grupo].set(
                f"{len(linhas)} produto(s)  •  Valor investido: {_valor_ou_indisponivel(resumo_grupo['valor_total'])}"
                + (f"  •  Valor estimado de venda: {_valor_ou_indisponivel(resumo_grupo['valor_potencial'])}"
                   f"  •  Lucro bruto estimado: {_valor_ou_indisponivel(resumo_grupo['lucro_potencial'])}"
                   if grupo == "Revenda" else "")
            )
        resumo = resumir_dados(rows)
        indicadores_vars[0].set(_valor_ou_indisponivel(resumo["valor_total"]))
        indicadores_vars[1].set(str(resumo["quantidade_produtos"]))
        indicadores_vars[2].set(_valor_ou_indisponivel(resumo["valor_potencial"]))
        indicadores_vars[3].set(_valor_ou_indisponivel(resumo["lucro_potencial"]))
        lucro = resumo["lucro_potencial"]
        rotulos_indicador[3].configure(
            fg="#991B1B" if lucro is not None and lucro < 0 else
            "#166534" if lucro is not None else paleta["text"]
        )

    for var in (nome_var, destino_var, fornecedor_var, situacao_var, ordem_var, detalhado_var):
        var.trace_add("write", atualizar)
    atualizar()
    return area
