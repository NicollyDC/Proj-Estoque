"""Geração de documentos em memória. A interface decide como exibi-los."""
from datetime import datetime
import html

from dados.estoque import normalizar_destinacao
from relatorios.estilo import ESTILO_RELATORIO_HTML
from relatorios.gerencial import _numero, resumir_dados


def dinheiro(valor):
    """Formata valores em reais com separadores brasileiros."""
    texto = f"{float(valor or 0):,.2f}"
    return "R$ " + texto.replace(",", "X").replace(".", ",").replace("X", ".")


def valor_ou_indisponivel(valor):
    return "Indisponível" if valor is None else dinheiro(valor)


def quantidade_br(valor):
    texto = f"{_numero(valor):,.4f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return texto.rstrip("0").rstrip(",")


def _percentual_br(valor):
    texto = f"{_numero(valor) * 100:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{texto}%"


def separar_destinacoes(rows):
    pendente = "Pendente de classificação"
    grupos = {"Revenda": [], "Uso e consumo": [], pendente: []}
    for row in rows:
        destino = normalizar_destinacao(row.get("destinacao"))
        chave = "Uso e consumo" if destino == "Uso e Consumo" else destino or pendente
        grupos[chave].append(row)
    return grupos


def gerar_html_relatorio_gerencial(
    rows, estabelecimento, filtros="", detalhado=False, data_referencia=None
):
    """Gera relatório executivo sem alterar os cálculos que originaram os dados."""
    resumo = resumir_dados(rows)
    grupos = separar_destinacoes(rows)
    emitido = datetime.now().astimezone().strftime("%d/%m/%Y %H:%M")
    referencia = data_referencia or datetime.now().astimezone().strftime("%d/%m/%Y")

    resumos = {chave: resumir_dados(linhas) for chave, linhas in grupos.items()}

    def secao_estoque(titulo, chave, incluir_estimativa_revenda=False, grupo_adicional=None):
        linhas = grupos[chave]
        grupo_adicional = grupo_adicional or ("", None)
        titulo_adicional, chave_adicional = grupo_adicional
        linhas_adicionais = grupos.get(chave_adicional, [])
        if not linhas and not linhas_adicionais:
            return ""
        cabecalho = "<th>Produto</th><th>Unid.</th><th>Qtd. estoque</th><th>Custo unit.</th><th>Valor investido</th>"
        if detalhado:
            cabecalho = "<th>Código</th>" + cabecalho + "<th>Últ. preço compra</th><th>Custo médio pond.</th>"
        if incluir_estimativa_revenda:
            colunas_revenda = "<th>Preço venda</th><th>Venda estimada</th><th>Lucro bruto</th><th>Margem bruta</th>"
            cabecalho += colunas_revenda
        def criar_linhas(itens):
            corpo_grupo = []
            for row in itens:
                campos = []
                if detalhado:
                    campos.append(f"<td>{html.escape(str(row.get('codigo') or ''))}</td>")
                campos.extend((
                    f"<td class='produto'>{html.escape(str(row.get('nome') or ''))}</td>",
                    f"<td class='centro'>{html.escape(str(row.get('unidade') or ''))}</td>",
                    f"<td class='numero'>{html.escape(quantidade_br(row['quantidade']))}</td>",
                    f"<td class='numero custo'>{html.escape(valor_ou_indisponivel(row['valor_unitario_referencia']))}</td>",
                    f"<td class='numero custo'>{html.escape(valor_ou_indisponivel(row['valor_estoque']))}</td>",
                ))
                if detalhado:
                    campos.extend((
                        f"<td class='numero'>{html.escape(valor_ou_indisponivel(row['ultimo_preco']))}</td>",
                        f"<td class='numero'>{html.escape(valor_ou_indisponivel(row['custo_medio']))}</td>",
                    ))
                if incluir_estimativa_revenda:
                    campos.extend((
                        f"<td class='numero'>{html.escape(valor_ou_indisponivel(row['preco_venda_exibicao']))}</td>",
                        f"<td class='numero'>{html.escape(valor_ou_indisponivel(row['valor_potencial']))}</td>",
                        f"<td class='numero {'negativo' if row['lucro_potencial'] is not None and row['lucro_potencial'] < 0 else 'positivo'}'>{html.escape(valor_ou_indisponivel(row['lucro_potencial']))}</td>",
                        f"<td class='numero'>{html.escape(_percentual_br(row['margem_percentual']) if row['margem_percentual'] is not None else 'Indisponível')}</td>",
                    ))
                corpo_grupo.append("<tr>" + "".join(campos) + "</tr>")
            return corpo_grupo

        corpo = criar_linhas(linhas)
        quantidade_colunas = 5 + (3 if detalhado else 0) + (4 if incluir_estimativa_revenda else 0)
        if linhas_adicionais:
            corpo.append(
                f"<tr class='grupo'><td colspan='{quantidade_colunas}'>{html.escape(titulo_adicional)}</td></tr>"
            )
            corpo.extend(criar_linhas(linhas_adicionais))
        total = resumos[chave]
        total_investido = valor_ou_indisponivel(total["valor_total"])
        if incluir_estimativa_revenda:
            colspan_rotulo = 4 + (1 if detalhado else 0)
            celulas_detalhes = "<td></td><td></td>" if detalhado else ""
            total_html = (
                f"<tr class='total'><td colspan='{colspan_rotulo}'>Totais estimados para revenda</td>"
                f"<td class='numero custo'>{html.escape(total_investido)}</td>"
                f"{celulas_detalhes}<td></td>"
                f"<td class='numero'>{html.escape(valor_ou_indisponivel(total['valor_potencial']))}</td>"
                f"<td class='numero positivo'>{html.escape(valor_ou_indisponivel(total['lucro_potencial']))}</td>"
                "<td></td></tr>"
            )
        elif linhas:
            total_html = f"<tr class='total'><td colspan='{quantidade_colunas - 1}'>Subtotal de valor investido</td><td class='numero custo'>{html.escape(total_investido)}</td></tr>"
        else:
            total_html = ""
        if linhas_adicionais:
            total_adicional = resumos[chave_adicional]["valor_total"]
            total_html += (
                f"<tr class='total'><td colspan='{quantidade_colunas - 1}'>Subtotal de valor investido — {html.escape(titulo_adicional.lower())}</td>"
                f"<td class='numero custo'>{html.escape(valor_ou_indisponivel(total_adicional))}</td></tr>"
            )
        return f"""<section class='secao-dados'><h2>{html.escape(titulo)}</h2>
<table><thead><tr>{cabecalho}</tr></thead><tbody>{''.join(corpo)}
{total_html}
</tbody></table></section>"""

    cartoes = (
        ("Valor investido em estoque", valor_ou_indisponivel(resumo["valor_total"]), "Custo estimado dos produtos disponíveis."),
        ("Total de produtos diferentes", str(resumo["quantidade_produtos"]), "Produtos distintos incluídos neste relatório."),
        ("Valor estimado de venda", valor_ou_indisponivel(resumo["valor_potencial"]), "Estimativa se todos os produtos para revenda forem vendidos."),
        ("Lucro bruto estimado", valor_ou_indisponivel(resumo["lucro_potencial"]), "Antes de impostos e despesas do estabelecimento."),
    )
    indicadores = "".join(
        f"<article class='indicador'><h2>{html.escape(titulo)}</h2><strong class='{('negativo' if resumo['lucro_potencial'] is not None and resumo['lucro_potencial'] < 0 else 'positivo') if indice == 3 else ('custo' if indice in (0, 2) else 'neutro')}'>{html.escape(valor)}</strong><p>{html.escape(descricao)}</p></article>"
        for indice, (titulo, valor, descricao) in enumerate(cartoes)
    )
    subtotais = "".join(
        f"<li><strong>{html.escape(titulo)}:</strong> {html.escape(valor_ou_indisponivel(dados['valor_total']))}</li>"
        for titulo, dados in resumos.items() if grupos[titulo]
    )
    secao_revenda_estoque = secao_estoque("Produtos destinados à revenda", "Revenda", incluir_estimativa_revenda=True)
    secao_uso = secao_estoque(
        "Produtos destinados ao uso e consumo",
        "Uso e consumo",
        grupo_adicional=(
            "Produtos pendentes de classificação",
            "Pendente de classificação",
        ),
    )
    escopo = "Relatório detalhado" if detalhado else "Relatório resumido"
    nota_detalhe = """<p class='nota'>O custo médio ponderado é calculado a partir do histórico de compras com custos identificados. O valor investido e o custo unitário usado seguem a valorização atual do estoque, que também considera ajustes de estoque registrados. Por isso, o custo médio pode estar indisponível enquanto o estoque ainda apresenta valor calculado. As regras de cálculo do sistema foram mantidas.</p>""" if detalhado else ""
    return f"""<!DOCTYPE html><html lang='pt-BR'><head><meta charset='utf-8'>
<title>{escopo} - Estoque</title><style>
@page {{ size: A4 landscape; margin: 9mm 10mm 12mm; @bottom-right {{ content: "Página " counter(page) " de " counter(pages); font: 10pt Arial, sans-serif; color: #334155; }} }}
* {{ box-sizing: border-box; }}
body {{ font: 12pt Arial, Helvetica, sans-serif; line-height: 1.0; color: #172033; margin: 0; }}
h1 {{ font-size: 18pt; margin: 0 0 4pt; color: #17365d; }}
h2 {{ font-size: 13pt; margin: 0 0 5pt; color: #17365d; }}
.meta {{ display: grid; grid-template-columns: repeat(2, minmax(0,1fr)); gap: 3pt 12pt; margin: 7pt 0; }}
.meta p {{ margin: 0; }}
.aviso {{ padding: 5pt 7pt; background: #eff6ff; border-left: 3px solid #17365d; margin: 6pt 0; }}
.indicadores {{ display: grid; grid-template-columns: repeat(2, minmax(0,1fr)); gap: 5pt; margin: 7pt 0; }}
.indicador {{ border: 1px solid #94a3b8; padding: 6pt 7pt; break-inside: avoid; }}
.indicador h2 {{ font-size: 12pt; margin: 0 0 2pt; }} .indicador strong {{ color: #17365d; font-size: 16pt; }}
.indicador p {{ margin: 2pt 0 0; font-size: 12pt; }}
.subtotais {{ margin: 5pt 0 7pt; padding: 5pt 8pt; background: #f1f5f9; }}
.subtotais h2 {{ font-size: 12pt; }} .subtotais ul {{ margin: 3pt 0; padding-left: 18pt; }} .subtotais li {{ margin: 1pt 0; }}
.secao-dados {{ margin: 7pt 0; break-inside: auto; }}
.secao-dados h2 {{ break-after: avoid; }}
table {{ width: 100%; border-collapse: collapse; table-layout: auto; font-size: 12pt; }}
thead {{ display: table-header-group; }}
tr {{ break-inside: avoid; }}
th, td {{ border: 1px solid #94a3b8; padding: 1.5pt 4pt; vertical-align: middle; text-align: center; }}
th {{ background: #dbeafe; color: #172033; font-size: 12pt; font-weight: bold; }}
td.produto {{ min-width: 32mm; }}
td.numero {{ white-space: nowrap; }} td.centro {{ text-align: center; }}
td.custo, strong.custo {{ color: #17365d; font-weight: bold; }} td.positivo, strong.positivo {{ color: #166534; font-weight: bold; }}
td.negativo, strong.negativo {{ color: #991B1B; font-weight: bold; }}
strong.neutro {{ color: #172033; }}
tbody tr:nth-child(even) {{ background: #f1f5f9; }}
tr.total {{ background: #dbeafe !important; font-weight: bold; }} tr.total td {{ border-top: 2px solid #17365d; }}
.grupo td {{ background: #e2e8f0; color: #17365d; font-weight: bold; break-after: avoid; }}
.nota {{ margin-top: 6pt; padding: 5pt 7pt; border: 1px solid #94a3b8; }}
@media screen {{ body {{ max-width: 1200px; margin: 24px auto; padding: 24px; background: #fff; box-shadow: 0 2px 14px #0002; }} }}
</style></head><body>
<header><h1>{escopo} do Estoque</h1><div class='meta'>
<p><strong>Estabelecimento:</strong> {html.escape(estabelecimento)}</p><p><strong>Emitido em:</strong> {html.escape(emitido)}</p>
<p><strong>Data de referência do estoque:</strong> {html.escape(referencia)}</p><p><strong>Filtros:</strong> {html.escape(filtros or 'Todos os produtos')}</p>
</div></header>
<section><h2>Resumo financeiro do estoque</h2><div class='indicadores'>{indicadores}</div>
<div class='subtotais'><h2>Valor investido por destinação</h2><ul>{subtotais}</ul></div>
<p class='aviso'>Os valores estimados de venda e de lucro não representam vendas realizadas nem dinheiro já recebido. O lucro bruto estimado ainda não desconta impostos, despesas operacionais ou outros gastos.</p></section>
{secao_revenda_estoque}{secao_uso}{nota_detalhe}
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


def valores_tabela(row):
    return {
        "codigo": row.get("codigo") or "",
        "nome": row.get("nome") or "",
        "fornecedor": ", ".join(sorted(row["fornecedores"], key=str.casefold)) or "—",
        "quantidade": quantidade_br(row["quantidade"]),
        "investimento": valor_ou_indisponivel(row["valor_estoque"]),
        "preco": valor_ou_indisponivel(row["preco_venda_exibicao"]),
        "lucro": valor_ou_indisponivel(row["lucro_potencial"]),
        "ultimo_preco": valor_ou_indisponivel(row["ultimo_preco"]),
        "custo_medio": valor_ou_indisponivel(row["custo_medio"]),
    }
