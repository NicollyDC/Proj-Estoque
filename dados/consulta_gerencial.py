"""Leituras do Gerencial. A conexão é do chamador e não é armazenada."""
from dados.estoque import ESTOQUE_SQL


def consultar_gerencial(conexao, ids=()):
    # ids vem da primeira página por nome. Os valores são sempre parâmetros.
    def limitar(coluna):
        if not ids:
            return ""
        return f"{coluna} IN ({','.join('?' for _ in ids)})"

    filtro = " WHERE " + limitar("p.id") if ids else ""
    itens = " AND " + limitar("i.produto_id") if ids else ""
    vinculos = " AND " + limitar("produto_id") if ids else ""
    ajustes_sql = " WHERE " + limitar("produto_id") if ids else ""
    # A ordem das compras define último preço e ordem de acumulação.
    produtos = conexao.execute(ESTOQUE_SQL + filtro + " ORDER BY p.nome COLLATE NOCASE", ids).fetchall()
    compras = conexao.execute(f"""
        SELECT i.produto_id, i.qtd_estoque, i.valor_total, i.valor_unit
        FROM itens i JOIN notas n ON n.id=i.nota_id
        WHERE i.produto_id IS NOT NULL{itens}
        ORDER BY date(n.data), n.id, i.id
    """, ids)
    # transformar já agrupa fornecedores por produto em set. Consumir o cursor
    # sem construir outra coleção nem ordenar as mesmas linhas no SQLite.
    fornecedores = conexao.execute(f"""
        SELECT produto_id, fornecedor FROM vinculos WHERE fornecedor IS NOT NULL{vinculos}
        UNION ALL
        SELECT i.produto_id, n.fornecedor
        FROM itens i JOIN notas n ON n.id=i.nota_id
        WHERE i.produto_id IS NOT NULL AND n.fornecedor IS NOT NULL{itens}
    """, ids + ids)
    ajustes = conexao.execute(f"""
        SELECT produto_id,
               SUM(CASE WHEN valor_unit > 0 THEN 1 ELSE 0 END) AS com_custo,
               (SELECT a2.valor_unit FROM ajustes_estoque a2
                WHERE a2.produto_id=ajustes_estoque.produto_id AND a2.valor_unit > 0
                ORDER BY datetime(a2.data_hora) DESC, a2.id DESC LIMIT 1) AS ultimo_custo_ajuste
        FROM ajustes_estoque{ajustes_sql} GROUP BY produto_id
    """, ids).fetchall()
    return produtos, compras, fornecedores, ajustes


def primeiros_ids(conexao, tamanho):
    # Mesma ordem estável de origem e mesma chave Unicode do filtro por nome.
    nomes = conexao.execute("SELECT id, nome FROM produtos ORDER BY nome COLLATE NOCASE")
    return tuple(row[0] for row in sorted(nomes, key=lambda r: r[1].casefold())[:tamanho])
