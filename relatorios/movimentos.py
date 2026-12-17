"""Períodos e impressão compartilhados pelos dois clientes."""
from datetime import datetime, date, timedelta
from calendar import monthrange
import html

from dados.movimentacoes import totais_por_periodo
from relatorios.estilo import ESTILO_RELATORIO_HTML
from relatorios.impressao import dinheiro, gerar_html_fluxo_individual
from relatorios.gerencial import filtrar_detalhes_fluxo


def hoje():
    return date.today()


def data_valida(txt):
    try:
        return datetime.strptime(
            txt.strip(),
            "%Y-%m-%d"
        ).date()
    except (ValueError, AttributeError):
        return None


def formatar_data_br(txt):
    data = data_valida(txt)

    if not data:
        return txt

    return data.strftime("%d/%m/%Y")


def numero_br(valor):
    valor = valor or 0
    texto = f"{valor:,.4f}"

    texto = (
        texto
        .replace(",", "X")
        .replace(".", ",")
        .replace("X", ".")
    )

    return texto.rstrip("0").rstrip(",")


def primeiro_dia_mes(data):
    return date(data.year, data.month, 1)


def ultimo_dia_mes(data):
    ultimo = monthrange(data.year, data.month)[1]
    return date(data.year, data.month, ultimo)


def voltar_mes(data):
    if data.month == 1:
        return date(data.year - 1, 12, 1)

    return date(data.year, data.month - 1, 1)


def gerar_periodos(modo, de, ate, atual=None):
    atual = atual or hoje()
    periodos = []

    if modo == "Dia":
        inicio = data_valida(de)
        fim = data_valida(ate)

        if not inicio or not fim or inicio > fim:
            return []

        data = inicio

        while data <= fim:
            periodos.append({
                "chave": data.strftime("%Y-%m-%d"),
                "inicio": data,
                "fim": data,
                "exibicao": data.strftime("%d/%m/%Y")
            })

            data += timedelta(days=1)

        return periodos

    if modo == "Mês":
        data = primeiro_dia_mes(atual)

        for _ in range(24):
            periodos.append({
                "chave": data.strftime("%Y-%m"),
                "inicio": primeiro_dia_mes(data),
                "fim": ultimo_dia_mes(data),
                "exibicao": data.strftime("%m/%Y")
            })

            data = voltar_mes(data)

        return periodos

    if modo == "Ano":
        for i in range(10):
            ano = atual.year - i

            periodos.append({
                "chave": str(ano),
                "inicio": date(ano, 1, 1),
                "fim": date(ano, 12, 31),
                "exibicao": str(ano)
            })

        return periodos

    return []


def buscar_compras(q, inicio, fim):
    rows = q("""
        SELECT
            COALESCE(SUM(i.valor_total), 0) AS total
        FROM itens i
        JOIN notas n
            ON n.id = i.nota_id
        WHERE date(n.data)
              BETWEEN date(?) AND date(?)
    """, (
        inicio.strftime("%Y-%m-%d"),
        fim.strftime("%Y-%m-%d"),
    ))

    if not rows:
        return 0

    return rows[0]["total"] or 0


def buscar_saidas(q, inicio, fim, tipo_filtro):
    inicio_txt = inicio.strftime("%Y-%m-%d")
    fim_txt = fim.strftime("%Y-%m-%d")

    if tipo_filtro is None:
        rows = q("""
            SELECT
                COALESCE(SUM(isd.subtotal), 0) AS total
            FROM itens_saida isd
            JOIN saidas s
                ON s.id = isd.saida_id
            WHERE date(s.data_hora)
                  BETWEEN date(?) AND date(?)
        """, (
            inicio_txt,
            fim_txt,
        ))
    else:
        rows = q("""
            SELECT
                COALESCE(SUM(isd.subtotal), 0) AS total
            FROM itens_saida isd
            JOIN saidas s
                ON s.id = isd.saida_id
            WHERE date(s.data_hora)
                  BETWEEN date(?) AND date(?)
              AND s.tipo=?
        """, (
            inicio_txt,
            fim_txt,
            tipo_filtro,
        ))

    if not rows:
        return 0

    return rows[0]["total"] or 0


def buscar_detalhes(q, inicio, fim, tipo_filtro):
    inicio_txt = inicio.strftime("%Y-%m-%d")
    fim_txt = fim.strftime("%Y-%m-%d")

    compras = q("""
        SELECT
            n.data AS data,
            i.descricao AS produto,
            n.fornecedor AS fornecedor,
            COALESCE(i.qtd_estoque, 0) AS quantidade,
            COALESCE(i.valor_total, 0) AS valor
        FROM itens i
        JOIN notas n
            ON n.id = i.nota_id
        WHERE date(n.data)
              BETWEEN date(?) AND date(?)
        ORDER BY n.data DESC, i.descricao
    """, (
        inicio_txt,
        fim_txt,
    ))

    if tipo_filtro is None:
        saidas = q("""
            SELECT
                date(s.data_hora) AS data,
                p.nome AS produto,
                p.unidade AS unidade_base,
                s.tipo AS tipo,
                isd.qtd AS quantidade,
                COALESCE(
                    isd.subtotal,
                    isd.qtd * isd.valor_unit
                ) AS valor
            FROM itens_saida isd
            JOIN saidas s
                ON s.id = isd.saida_id
            JOIN produtos p
                ON p.id = isd.produto_id
            WHERE date(s.data_hora)
                  BETWEEN date(?) AND date(?)
            ORDER BY s.data_hora DESC, p.nome
        """, (
            inicio_txt,
            fim_txt,
        ))
    else:
        saidas = q("""
            SELECT
                date(s.data_hora) AS data,
                p.nome AS produto,
                p.unidade AS unidade_base,
                s.tipo AS tipo,
                isd.qtd AS quantidade,
                COALESCE(
                    isd.subtotal,
                    isd.qtd * isd.valor_unit
                ) AS valor
            FROM itens_saida isd
            JOIN saidas s
                ON s.id = isd.saida_id
            JOIN produtos p
                ON p.id = isd.produto_id
            WHERE date(s.data_hora)
                  BETWEEN date(?) AND date(?)
              AND s.tipo=?
            ORDER BY s.data_hora DESC, p.nome
        """, (
            inicio_txt,
            fim_txt,
            tipo_filtro,
        ))

    ajustes = q("""
        SELECT date(a.data_hora) AS data, p.nome AS produto,
               a.diferenca AS quantidade,
               a.diferenca * a.valor_unit AS valor,
               a.motivo, a.responsavel, a.observacao
        FROM ajustes_estoque a
        JOIN produtos p ON p.id = a.produto_id
        WHERE date(a.data_hora) BETWEEN date(?) AND date(?)
        ORDER BY a.data_hora DESC, p.nome
    """, (inicio_txt, fim_txt)) if tipo_filtro is None else []

    detalhes = []

    for r in compras:
        detalhes.append({
            "data": r["data"],
            "produto": r["produto"] or "Produto não identificado",
            "origem": r["fornecedor"] or "-",
            "tipo": "Compra",
            "quantidade": r["quantidade"] or 0,
            "valor": r["valor"] or 0,
        })

    for r in saidas:
        detalhes.append({
            "data": r["data"],
            "produto": r["produto"] or "Produto não identificado",
            "origem": "-",
            "tipo": r["tipo"],
            "quantidade": r["quantidade"] or 0,
            "unidade_base": r["unidade_base"] or "unidades-base",
            "valor": r["valor"] or 0,
        })

    for r in ajustes:
        origem = f"{r['motivo']} · {r['responsavel']}"
        if r["observacao"]:
            origem += f" · {r['observacao']}"
        detalhes.append({
            "data": r["data"],
            "produto": r["produto"] or "Produto não identificado",
            "origem": origem,
            "tipo": "Ajuste de estoque",
            "quantidade": r["quantidade"] or 0,
            "valor": r["valor"] or 0,
        })

    detalhes.sort(
        key=lambda x: (
            x["data"] or "",
            x["produto"] or ""
        ),
        reverse=True
    )

    return detalhes


def situacao(compras, saidas):
    compras = compras or 0
    saidas = saidas or 0

    if compras == 0 and saidas == 0:
        return "Sem movimentação"

    if compras > 0 and saidas == 0:
        return "Somente compra"

    if compras == 0 and saidas > 0:
        return "Somente saída"

    if saidas > compras:
        return "Saídas maiores que compras"

    if compras > saidas:
        return "Compras maiores que saídas"

    return "Compras e saídas equilibradas"


def tag_da_linha(compras, saidas):
    if not compras and not saidas:
        return "vazia"

    if saidas > compras:
        return "alerta"

    if compras > saidas:
        return "positivo"

    return "neutra"


def icone_situacao(texto):
    icones = {
        "Sem movimentação": "⚪",
        "Somente compra": "✓",
        "Somente saída": "✕",
        "Saídas maiores que compras": "✕",
        "Compras maiores que saídas": "✓",
        "Compras e saídas equilibradas": "⚠",
    }

    return f"{icones.get(texto, '')} {texto}"


def gerar_html_relatorio(q, nome, modo, de, ate, tipo_saida, detalhar,
                          periodos, tipo_filtro, detalhes):
    linhas_html = []
    total_compras = 0
    total_saidas = 0

    por_compra, por_saida = totais_por_periodo(q, periodos, tipo_filtro)
    for periodo in periodos:
        compras = por_compra.get(periodo["chave"], 0)
        saidas = por_saida.get(periodo["chave"], 0)
        diferenca = compras - saidas
        total_compras += compras
        total_saidas += saidas

        situacao_txt = situacao(compras, saidas)

        if situacao_txt == "Sem movimentação":
            classe = "sem-movimentacao"
        elif saidas > compras:
            classe = "alerta"
        elif compras > saidas:
            classe = "positivo"
        else:
            classe = ""

        linhas_html.append(f"""
            <tr class="{classe}">
                <td>{html.escape(periodo['exibicao'])}</td>
                <td class="numero">{dinheiro(compras)}</td>
                <td class="numero">{dinheiro(saidas)}</td>
                <td class="numero">{dinheiro(diferenca)}</td>
                <td>{html.escape(situacao_txt)}</td>
            </tr>
        """)

    total_diferenca = total_compras - total_saidas

    if modo == "Dia":
        intervalo = (
            f"{formatar_data_br(de)} até "
            f"{formatar_data_br(ate)}"
        )
    elif modo == "Mês":
        intervalo = "Últimos 24 meses"
    else:
        intervalo = "Últimos 10 anos"

    html_texto = f"""
<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8">
<title>Relatório de Movimentação de Estoque{" - Hotel" if nome == "Hotel" else ""}</title>

<style>{ESTILO_RELATORIO_HTML}</style>
</head>

<body>
<div class="cabecalho">
    <div class="titulo">RELATÓRIO DE MOVIMENTAÇÃO DE ESTOQUE</div>
    <div class="subtitulo">Controle de Estoque - {html.escape(nome)}</div>
</div>

<div class="informacoes">
    <div class="info-card">
        <span class="info-label">Agrupamento</span>
        <span class="info-valor">{html.escape(modo)}</span>
    </div>
    <div class="info-card">
        <span class="info-label">Intervalo</span>
        <span class="info-valor">{html.escape(intervalo)}</span>
    </div>
    <div class="info-card">
        <span class="info-label">Tipo de saída</span>
        <span class="info-valor">{html.escape(tipo_saida)}</span>
    </div>
    <div class="info-card">
        <span class="info-label">Detalhamento</span>
        <span class="info-valor">
            {"Por produto" if detalhar else "Resumo"}
        </span>
    </div>
</div>

<div class="resumo">
    <div class="resumo-card">
        <div class="resumo-titulo">Total de compras</div>
        <div class="resumo-valor">{dinheiro(total_compras)}</div>
    </div>
    <div class="resumo-card">
        <div class="resumo-titulo">Total de saídas / consumo</div>
        <div class="resumo-valor">{dinheiro(total_saidas)}</div>
    </div>
    <div class="resumo-card">
        <div class="resumo-titulo">Diferença</div>
        <div class="resumo-valor">{dinheiro(total_diferenca)}</div>
    </div>
</div>

<div class="secao">Movimentação por período</div>

<table>
<thead>
<tr>
    <th>Período</th>
    <th>Compras</th>
    <th>Saídas / Consumo</th>
    <th>Diferença</th>
    <th>Situação</th>
</tr>
</thead>
<tbody>
{''.join(linhas_html)}
<tr class="total">
    <td>TOTAL</td>
    <td class="numero">{dinheiro(total_compras)}</td>
    <td class="numero">{dinheiro(total_saidas)}</td>
    <td class="numero">{dinheiro(total_diferenca)}</td>
    <td>{html.escape(situacao(total_compras, total_saidas))}</td>
</tr>
</tbody>
</table>
"""

    if detalhes:
        html_texto += """
<div class="detalhes">
<div class="secao">Detalhamento por produto</div>
<table>
<thead>
<tr>
    <th>Período</th>
    <th>Tipo</th>
    <th>Produto</th>
    <th>Origem / Fornecedor</th>
    <th>Quantidade (unidade-base nas saídas)</th>
    <th>Valor</th>
</tr>
</thead>
<tbody>
"""

        for periodo_txt, item in detalhes:
            html_texto += f"""
<tr>
    <td>{html.escape(periodo_txt)}</td>
    <td>{html.escape(item['tipo'])}</td>
    <td>{html.escape(item['produto'])}</td>
    <td>{html.escape(item['origem'])}</td>
    <td class="numero">{html.escape((numero_br(item['quantidade']) + ' ' + item.get('unidade_base', '')).strip())}</td>
    <td class="numero">{dinheiro(item['valor'])}</td>
</tr>
"""

        html_texto += """
</tbody>
</table>
</div>
"""

    html_texto += f"""
<div class="rodape">
    Relatório gerado pelo Controle de Estoque - {html.escape(nome)}.
    <br>
    Compras representam valores incorporados ao estoque.
    Saídas representam o custo registrado no momento da retirada.
</div>
</body>
</html>
"""

    return html_texto


def html_fluxo(q, nome, modo, de, ate, tipo_saida, detalhar,
                          periodos, tipo_filtro, detalhes, escopo):
    compras = escopo == "compras"
    titulo = "Relatório de Fluxo de Compras" if compras else "Relatório de Fluxo de Saídas"
    valores = totais_por_periodo(q, periodos, tipo_filtro)[0 if compras else 1]
    totais = [valores.get(p["chave"], 0) for p in periodos]
    linhas = filtrar_detalhes_fluxo(detalhes, "compras" if compras else "saidas")
    intervalo = f"{formatar_data_br(de)} até {formatar_data_br(ate)}" if modo == "Dia" else ("Últimos 24 meses" if modo == "Mês" else "Últimos 10 anos")
    filtro = intervalo + (f"; tipo de saída: {tipo_saida}" if not compras else "")
    documento = gerar_html_fluxo_individual(
        titulo, ("Hotel Lorde Camburi" if nome == "Hotel" else nome), filtro, periodos, totais, linhas,
        dinheiro, numero_br,
    )
    return documento


def consultar(q, nome, modo, de, ate, tipo, detalhar, vazios, escopo=""):
    periodos = gerar_periodos(modo, de, ate)
    if not periodos:
        raise ValueError("Informe um período válido no formato AAAA-MM-DD.")
    filtro = None if tipo == "todos" else tipo
    if escopo:
        detalhes = []
        if detalhar:
            for p in periodos:
                itens = buscar_detalhes(q, p["inicio"], p["fim"], filtro)
                detalhes.extend((p["exibicao"], item) for item in itens)
        args = (q, nome, modo, de, ate, tipo, detalhar, periodos, filtro, detalhes)
        if escopo == "resumo":
            return gerar_html_relatorio(*args)
        return html_fluxo(*args, escopo)
    compras, saidas = totais_por_periodo(q, periodos, filtro)
    linhas = []
    tc = ts = 0
    for p in periodos:
        c, s = compras.get(p["chave"], 0), saidas.get(p["chave"], 0)
        tc += c
        ts += s
        if vazios or c or s:
            linhas.append((p["exibicao"], dinheiro(c), dinheiro(s), dinheiro(c-s),
                           icone_situacao(situacao(c, s)), tag_da_linha(c, s)))
    return linhas, (tc, ts, tc-ts), len(periodos)
