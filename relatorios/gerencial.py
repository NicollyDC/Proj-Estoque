"""Consulta, transformação e indicadores do estoque, sem estado entre chamadas."""
from dados.consulta_gerencial import consultar_gerencial
from dados.estoque import normalizar_destinacao, status_estoque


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
    if qtd <= 0:
        return None
    unitario = _numero(valor_unit) if valor_unit is not None else None
    if unitario:
        return unitario
    if valor_total is not None:
        return _numero(valor_total) / qtd
    return unitario


def obter_dados_relatorio(conexao, nome="", destinacao="Todas", fornecedor="Todos",
                          situacao="Todos", ordenacao="Nome"):
    """Retorna dados do relatório usando o mesmo saldo oficial do aplicativo."""
    dados = transformar(*consultar_gerencial(conexao))
    return filtrar_dados_relatorio(dados, nome, destinacao, fornecedor, situacao, ordenacao)


def primeira_pagina(conexao, tamanho=40):
    """Somente a visualização inicial sem filtros, na mesma transação de leitura."""
    from dados.consulta_gerencial import primeiros_ids
    ids = primeiros_ids(conexao, tamanho)
    if not ids:
        return []
    return filtrar_dados_relatorio(transformar(*consultar_gerencial(conexao, ids)))


def transformar(produtos, compras, fornecedores, ajustes):
    por_fornecedor = {}
    for linha in fornecedores:
        por_fornecedor.setdefault(linha["produto_id"], set()).add(linha["fornecedor"])

    compras_por_produto = {}
    for pid, qtd, valor_total, valor_unit in compras:
        if pid not in compras_por_produto:
            compras_por_produto[pid] = {
                "quantidade": 0.0, "valor": 0.0, "incompleto": False, "ultimo_preco": None
            }
        info = compras_por_produto[pid]
        quantidade = _numero(qtd)
        custo = _custo_compra(quantidade, valor_total, valor_unit)
        if quantidade > 0:
            info["quantidade"] += quantidade
            if custo is None:
                info["incompleto"] = True
            else:
                info["valor"] += custo * quantidade
            info["ultimo_preco"] = custo

    custo_ajuste_por_produto = {
        linha["produto_id"]: linha["ultimo_custo_ajuste"]
        for linha in ajustes if linha["ultimo_custo_ajuste"] is not None
    }
    ajustes_com_custo = {linha["produto_id"] for linha in ajustes if linha["com_custo"]}

    dados = []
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

        dados.append(item)

    return dados


def filtrar_dados_relatorio(dados, nome="", destinacao="Todas", fornecedor="Todos",
                            situacao="Todos", ordenacao="Nome"):
    resultado = []
    termo = (nome or "").strip().casefold()
    fornecedor_alvo = (fornecedor or "Todos").casefold()
    for item in dados:
        quantidade = item["quantidade"]
        minimo = _numero(item.get("minimo"))
        if termo and termo not in (item.get("nome") or "").casefold():
            continue
        if destinacao in DESTINACOES and item["destinacao_exibicao"] != destinacao:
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


def filtrar_detalhes_fluxo(detalhes, escopo):
    """Separa detalhes de compras e saídas para impressão individual."""
    if escopo == "compras":
        return [(periodo, item) for periodo, item in detalhes if item.get("tipo") == "Compra"]
    return [
        (periodo, item) for periodo, item in detalhes
        if item.get("tipo") not in {"Compra", "Ajuste de estoque"}
    ]
