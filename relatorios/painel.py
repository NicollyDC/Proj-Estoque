from dados.estoque import status_estoque


def consultar_visao_geral(consultar, estoque_sql):
    produtos = consultar(estoque_sql + " ORDER BY p.nome")
    def prioridade_estoque(produto):
        qtd = float(produto["estoque"] or 0)
        minimo = float(produto["minimo"] or 0)
        situacao, _tag = status_estoque(qtd, minimo)
        rank = 0 if "Sem estoque" in situacao else 1 if "baixo" in situacao.casefold() else 2
        proporcao = qtd / minimo if minimo > 0 else qtd
        return rank, proporcao, str(produto["nome"]).casefold()

    produtos_prioritarios = sorted(produtos, key=prioridade_estoque)[:10]
    total = len(produtos)
    estados = [status_estoque(p["estoque"], p["minimo"])[0] for p in produtos]
    baixos = estados.count("⚠ Estoque baixo")
    zerados = estados.count("✕ Sem estoque")
    valor = sum(float(p["estoque"] or 0) * float(p["valor_unitario"] or 0) for p in produtos)
    notas = consultar("SELECT COUNT(*) AS total FROM notas")[0]["total"]
    eventos = consultar("SELECT 'Nota recebida' AS atividade, numero AS detalhe, data AS data FROM notas ORDER BY id DESC LIMIT 4")
    saidas = consultar("SELECT 'Saída registrada' AS atividade, COALESCE(tipo, '') AS detalhe, data_hora AS data FROM saidas ORDER BY id DESC LIMIT 4")
    atividades = sorted(list(eventos) + list(saidas), key=lambda item: str(item["data"] or ""), reverse=True)[:5]
    return total, baixos, zerados, valor, notas, produtos_prioritarios, atividades
