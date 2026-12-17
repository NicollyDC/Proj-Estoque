from datetime import datetime
import html

from dados.estoque import status_estoque
from relatorios.estilo import ESTILO_RELATORIO_HTML


def gerar_html_estoque(rows, estabelecimento, cnpj, dinheiro, numero):
    """Monta uma posição de estoque A4 com os dados já consultados pelo chamador."""
    linhas = []
    estados = [status_estoque(row["estoque"], row["minimo"])[0] for row in rows]
    baixos = estados.count("⚠ Estoque baixo")
    zerados = estados.count("✕ Sem estoque")
    valor_total = sum(float(row["estoque"] or 0) * float(row["valor_unitario"] or 0) for row in rows)
    for row, status in zip(rows, estados):
        qtd = float(row["estoque"] or 0)
        linhas.append(
            "<tr>"
            f"<td>{html.escape(str(row['codigo'] or ''))}</td>"
            f"<td>{html.escape(str(row['nome'] or ''))}</td>"
            f"<td>{html.escape(str(row['unidade'] or ''))}</td>"
            f"<td class='numero'>{html.escape(numero(qtd))}</td>"
            f"<td class='numero'>{html.escape(numero(row['minimo']))}</td>"
            f"<td class='numero'>{html.escape(dinheiro(row['valor_unitario']))}</td>"
            f"<td class='numero'>{html.escape(dinheiro(qtd * float(row['valor_unitario'] or 0)))}</td>"
            f"<td>{html.escape(status)}</td></tr>"
        )
    gerado = datetime.now().strftime("%d/%m/%Y %H:%M")
    linhas_info = (
        ("Estabelecimento", estabelecimento),
        ("CNPJ", cnpj),
        ("Período", "Posição atual"),
        ("Gerado em", gerado),
    )
    info_html = "".join(
        f"<div class='info-card'><span class='info-label'>{html.escape(chave)}</span><span class='info-valor'>{html.escape(str(valor))}</span></div>"
        for chave, valor in linhas_info
    )
    resumo_html = (
        ("Produtos", str(len(rows))),
        ("Baixo / sem estoque", f"{baixos} / {zerados}"),
        ("Valor total", dinheiro(valor_total)),
    )
    resumo_cards = "".join(
        f"<div class='resumo-card'><div class='resumo-titulo'>{html.escape(chave)}</div><div class='resumo-valor'>{html.escape(valor)}</div></div>"
        for chave, valor in resumo_html
    )
    return f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="UTF-8">
<title>Relatório de Estoque - {html.escape(estabelecimento)}</title><style>{ESTILO_RELATORIO_HTML}</style></head><body>
<div class="cabecalho"><div class="titulo">RELATÓRIO DE ESTOQUE</div><div class="subtitulo">Controle de Estoque - {html.escape(estabelecimento)}</div></div>
<div class="informacoes">{info_html}</div><div class="resumo">{resumo_cards}</div>
<div class="secao">Posição por produto</div><table><thead><tr><th>Código</th><th>Produto</th><th>Unidade</th><th>Quantidade em estoque</th><th>Estoque mínimo</th><th>Valor unitário</th><th>Valor total</th><th>Situação</th></tr></thead>
<tbody>{''.join(linhas) if linhas else '<tr class="sem-movimentacao"><td colspan="8">Nenhum produto cadastrado.</td></tr>'}</tbody></table>
<div class="rodape">Relatório gerado pelo Controle de Estoque - {html.escape(estabelecimento)}.</div></body></html>"""


def texto_previa_estoque(rows, estabelecimento, cnpj, dinheiro, numero):
    estados = [status_estoque(row["estoque"], row["minimo"])[0] for row in rows]
    baixos = estados.count("⚠ Estoque baixo")
    zerados = estados.count("✕ Sem estoque")
    valor_total = sum(float(row["estoque"] or 0) * float(row["valor_unitario"] or 0) for row in rows)
    linhas = [
        "RELATÓRIO DE ESTOQUE",
        f"Controle de Estoque - {estabelecimento}",
        f"CNPJ: {cnpj}",
        f"Período: Posição atual    Gerado em: {datetime.now().strftime('%d/%m/%Y %H:%M')}",
        "",
        f"Produtos: {len(rows)}    Estoque baixo: {baixos}    Sem estoque: {zerados}    Valor total: {dinheiro(valor_total)}",
        "",
        f"{'Código':<14}{'Produto':<30}{'Unidade':<10}{'Quantidade em estoque':>23}{'Estoque mínimo':>16}{'Valor unitário':>18}{'Valor total':>16}  Situação",
        "-" * 140,
    ]
    for row, status in zip(rows, estados):
        qtd = float(row["estoque"] or 0)
        linhas.append(
            f"{str(row['codigo'] or '')[:13]:<14}{str(row['nome'] or '')[:29]:<30}"
            f"{str(row['unidade'] or '')[:9]:<10}{numero(qtd):>15}{numero(row['minimo']):>16}"
            f"{dinheiro(row['valor_unitario']):>18}{dinheiro(qtd * float(row['valor_unitario'] or 0)):>16}  {status}"
        )
    if not rows:
        linhas.append("Nenhum produto cadastrado.")
    return "\n".join(linhas)


def consultar_saidas(consultar, fields):
    conditions, params = [], []
    start, end = fields["de"].strip(), fields["ate"].strip()
    if start:
        conditions.append("date(s.data_hora) >= date(?)")
        params.append(start)
    if end:
        conditions.append("date(s.data_hora) <= date(?)")
        params.append(end)
    for key, expr in (("produto", "p.nome"), ("responsavel", "s.responsavel")):
        value = fields[key].strip()
        if value:
            conditions.append(f"{expr} LIKE ?")
            params.append(f"%{value}%")
    tipo = fields["tipo"].strip()
    if tipo and tipo.casefold() != "todos":
        conditions.append("s.tipo LIKE ?")
        params.append(f"%{tipo}%")
    where = (" WHERE " + " AND ".join(conditions)) if conditions else ""
    rows = consultar(f"""SELECT s.id AS saida_id, s.data_hora, p.nome AS produto, p.codigo, p.unidade, s.tipo, s.responsavel,
        isd.qtd, isd.valor_unit, COALESCE(isd.subtotal, isd.qtd * isd.valor_unit) AS total
        FROM itens_saida isd JOIN saidas s ON s.id=isd.saida_id
        JOIN produtos p ON p.id=isd.produto_id{where}
        ORDER BY s.data_hora DESC, s.id DESC, p.nome""", tuple(params))
    return rows


def documento_saidas(rows_cache, fields, estabelecimento, cnpj, dinheiro, numero):
    def filtro(chave, padrao="Todos"):
        valor = fields[chave].strip()
        return valor or padrao

    filtros = (
        ("Data inicial", filtro("de", "Não informada")),
        ("Data final", filtro("ate", "Não informada")),
        ("Produto", filtro("produto")),
        ("Tipo", filtro("tipo")),
        ("Responsável", filtro("responsavel")),
    )
    total_qtd = sum(float(row["qtd"] or 0) for row in rows_cache)
    total_valor = sum(float(row["total"] or 0) for row in rows_cache)
    movimentos = len({row["saida_id"] for row in rows_cache})
    gerado = datetime.now().strftime("%d/%m/%Y %H:%M")

    linhas = []
    linhas_texto = []
    for row in rows_cache:
        data_hora = str(row["data_hora"] or "")
        data, _, hora = data_hora.partition(" ")
        valores = (
            data, hora, str(row["produto"] or ""), numero(row["qtd"]),
            str(row["unidade"] or ""), str(row["tipo"] or ""),
            str(row["responsavel"] or ""), dinheiro(row["valor_unit"]),
            dinheiro(row["total"]),
        )
        linhas.append(
            "<tr>"
            f"<td>{html.escape(data)}</td><td>{html.escape(hora)}</td>"
            f"<td>{html.escape(valores[2])}</td><td class='numero'>{html.escape(valores[3])}</td>"
            f"<td>{html.escape(valores[4])}</td><td>{html.escape(valores[5])}</td>"
            f"<td>{html.escape(valores[6])}</td><td class='numero'>{html.escape(valores[7])}</td>"
            f"<td class='numero'>{html.escape(valores[8])}</td></tr>"
        )
        linhas_texto.append(
            f"{data:<12}{hora:<9}{valores[2][:24]:<25}{valores[3]:>12}"
            f"{valores[4][:8]:<9}{valores[5][:18]:<19}{valores[6][:18]:<19}"
            f"{valores[7]:>14}{valores[8]:>14}"
        )

    info = (
        ("Estabelecimento", f"{estabelecimento}" + (f" · CNPJ {cnpj}" if cnpj else "")),
        ("Período", f"{filtro('de', 'Início não informado')} até {filtro('ate', 'Fim não informado')}"),
        ("Filtros", f"Produto: {filtro('produto')} · Tipo: {filtro('tipo')} · Responsável: {filtro('responsavel')}"),
        ("Gerado em", gerado),
    )
    info_html = "".join(
        f"<div class='info-card'><span class='info-label'>{html.escape(chave)}</span><span class='info-valor'>{html.escape(valor)}</span></div>"
        for chave, valor in info
    )
    resumos = (
        ("Saídas", str(movimentos)),
        ("Quantidade total (unidade-base)", numero(total_qtd)),
        ("Valor total", dinheiro(total_valor)),
    )
    resumo_html = "".join(
        f"<div class='resumo-card'><div class='resumo-titulo'>{html.escape(chave)}</div><div class='resumo-valor'>{html.escape(valor)}</div></div>"
        for chave, valor in resumos
    )
    tabela_total = (
        f"<tr class='total'><td colspan='3'>TOTAL · {movimentos} saídas</td>"
        f"<td class='numero'>{html.escape(numero(total_qtd))}</td><td colspan='4'></td>"
        f"<td class='numero'>{html.escape(dinheiro(total_valor))}</td></tr>"
    )
    documento = f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="UTF-8">
<title>Relatório de Saídas - {html.escape(estabelecimento)}</title><style>{ESTILO_RELATORIO_HTML}</style></head><body>
<div class="cabecalho"><div class="titulo">RELATÓRIO DE SAÍDAS</div><div class="subtitulo">Controle de Estoque - {html.escape(estabelecimento)}</div></div>
<div class="informacoes">{info_html}</div><div class="resumo">{resumo_html}</div>
<div class="secao">Saídas registradas</div><p>As quantidades são registradas na unidade-base de cada produto; embalagens não são convertidas automaticamente.</p><table><thead><tr><th>Data</th><th>Hora</th><th>Produto</th><th>Quantidade (unidade-base)</th><th>Unidade-base</th><th>Tipo de saída</th><th>Responsável</th><th>Valor unitário (unidade-base)</th><th>Valor total</th></tr></thead>
<tbody>{''.join(linhas) if linhas else '<tr class="sem-movimentacao"><td colspan="9">Nenhuma saída encontrada para os filtros utilizados.</td></tr>'}{tabela_total}</tbody></table>
<div class="rodape">Relatório gerado pelo Controle de Estoque - {html.escape(estabelecimento)}.</div></body></html>"""

    texto = [
        "RELATÓRIO DE SAÍDAS",
        f"Controle de Estoque - {estabelecimento}",
        f"CNPJ: {cnpj}" if cnpj else "",
        f"Período: {filtro('de', 'Início não informado')} até {filtro('ate', 'Fim não informado')}",
        f"Filtros: Produto: {filtro('produto')} | Tipo: {filtro('tipo')} | Responsável: {filtro('responsavel')}",
        f"Gerado em: {gerado}",
        "",
        f"Saídas: {movimentos}    Quantidade total (unidade-base): {numero(total_qtd)}    Valor total: {dinheiro(total_valor)}",
        "",
        f"{'Data':<12}{'Hora':<9}{'Produto':<25}{'Quantidade (unidade-base)':>27}{'Unidade-base':<15}{'Tipo':<19}{'Responsável':<19}{'Valor unitário (unidade-base)':>30}{'Valor total':>14}",
        "-" * 170,
        *(linhas_texto or ["Nenhuma saída encontrada para os filtros utilizados."]),
    ]
    return documento, "\n".join(texto)
