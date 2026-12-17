def totais_por_periodo(consultar, periodos, tipo_saida):
    """Agrupa compras e saídas no intervalo completo com uma consulta para cada tabela."""
    parametros = (
        len(periodos[0]["chave"]),
        min(periodo["inicio"] for periodo in periodos).isoformat(),
        max(periodo["fim"] for periodo in periodos).isoformat(),
    )
    compras = consultar("""
        SELECT substr(date(n.data), 1, ?) AS periodo, SUM(i.valor_total) AS total
        FROM itens i JOIN notas n ON n.id = i.nota_id
        WHERE date(n.data) BETWEEN ? AND ?
        GROUP BY periodo
    """, parametros)

    filtro = ""
    if tipo_saida is not None:
        filtro = "AND s.tipo = ?"
        parametros += (tipo_saida,)
    saidas = consultar(f"""
        SELECT substr(date(s.data_hora), 1, ?) AS periodo, SUM(i.subtotal) AS total
        FROM itens_saida i JOIN saidas s ON s.id = i.saida_id
        WHERE date(s.data_hora) BETWEEN ? AND ? {filtro}
        GROUP BY periodo
    """, parametros)

    return (
        {linha["periodo"]: linha["total"] or 0 for linha in compras},
        {linha["periodo"]: linha["total"] or 0 for linha in saidas},
    )
