"""Consultas e regras compartilhadas para posição atual do estoque."""

def calcular_quantidade_estoque(quantidade, fator=1):
    """Converte a quantidade informada para a unidade-base do estoque."""
    return float(quantidade or 0) * float(fator)


def calcular_valor_unitario_estoque(valor_total, quantidade_estoque):
    """Converte o custo total informado para custo por unidade-base do estoque."""
    quantidade_estoque = float(quantidade_estoque or 0)
    return round(float(valor_total or 0) / quantidade_estoque, 4) if quantidade_estoque > 0 else 0


def migrar_esquema_destinacao(conexao):
    """Adiciona os campos e históricos da destinação sem classificar dados antigos."""
    # Falha fechada: somente o serviço de negócio registra o contexto de
    # auditoria nesta conexão antes de alterar esses campos ou inserir histórico.
    conexao.create_function("proj_estoque_auditoria_ativa", 0, lambda: 0)
    conexao.create_function("proj_estoque_estabelecimento", 0, lambda: "")
    colunas = {linha[1] for linha in conexao.execute("PRAGMA table_info(produtos)")}
    try:
        if not conexao.in_transaction:
            conexao.execute("BEGIN")
        if "destinacao" not in colunas:
            conexao.execute("ALTER TABLE produtos ADD COLUMN destinacao TEXT")
        if "preco_venda" not in colunas:
            conexao.execute("ALTER TABLE produtos ADD COLUMN preco_venda REAL")
        comandos = (
            """CREATE TABLE IF NOT EXISTS historico_destinacao (
            id INTEGER PRIMARY KEY,
            produto_id INTEGER NOT NULL REFERENCES produtos(id) ON DELETE RESTRICT,
            estabelecimento TEXT NOT NULL,
            destinacao_anterior TEXT,
            destinacao_nova TEXT NOT NULL,
            justificativa TEXT NOT NULL,
            usuario_id INTEGER NOT NULL,
            usuario TEXT NOT NULL,
            responsavel TEXT NOT NULL,
            data_hora TEXT NOT NULL
        )""",
            "CREATE INDEX IF NOT EXISTS idx_historico_destinacao_produto_data ON historico_destinacao(produto_id, data_hora)",
            """CREATE TRIGGER IF NOT EXISTS trg_historico_destinacao_insert_guard
                BEFORE INSERT ON historico_destinacao
                WHEN proj_estoque_auditoria_ativa() != 1
                  OR trim(NEW.justificativa) = ''
                  OR NOT EXISTS (
                      SELECT 1 FROM produtos p
                      WHERE p.id=NEW.produto_id
                        AND p.destinacao IS NEW.destinacao_anterior
                        AND lower(trim(p.destinacao)) IS NOT lower(trim(NEW.destinacao_nova))
                  )
                BEGIN SELECT RAISE(ABORT, 'A alteração de destinação deve ser registrada pelo serviço de negócio.'); END""",
            """CREATE TRIGGER IF NOT EXISTS trg_historico_destinacao_sem_update
                BEFORE UPDATE ON historico_destinacao
                BEGIN SELECT RAISE(ABORT, 'O histórico de destinação é somente para inclusão.'); END""",
            """CREATE TRIGGER IF NOT EXISTS trg_historico_destinacao_sem_delete
                BEFORE DELETE ON historico_destinacao
                BEGIN SELECT RAISE(ABORT, 'O histórico de destinação não pode ser excluído.'); END""",
            """CREATE TABLE IF NOT EXISTS historico_precos_venda (
            id INTEGER PRIMARY KEY,
            produto_id INTEGER NOT NULL REFERENCES produtos(id) ON DELETE RESTRICT,
            estabelecimento TEXT NOT NULL,
            destinacao TEXT NOT NULL,
            preco_anterior REAL,
            preco_novo REAL,
            justificativa TEXT,
            usuario_id INTEGER NOT NULL,
            usuario TEXT NOT NULL,
            responsavel TEXT NOT NULL,
            data_hora TEXT NOT NULL
        )""",
            "CREATE INDEX IF NOT EXISTS idx_historico_precos_produto_data ON historico_precos_venda(produto_id, data_hora)",
            """CREATE TRIGGER IF NOT EXISTS trg_historico_precos_insert_guard
                BEFORE INSERT ON historico_precos_venda
                WHEN proj_estoque_auditoria_ativa() != 1
                  OR trim(COALESCE(NEW.justificativa, '')) = ''
                  OR NOT EXISTS (
                      SELECT 1 FROM produtos p
                      WHERE p.id=NEW.produto_id
                        AND (p.preco_venda IS NEW.preco_anterior OR p.preco_venda IS NEW.preco_novo)
                  )
                BEGIN SELECT RAISE(ABORT, 'A alteração de preço deve ser registrada pelo serviço de negócio.'); END""",
            """CREATE TRIGGER IF NOT EXISTS trg_historico_precos_sem_update
                BEFORE UPDATE ON historico_precos_venda
                BEGIN SELECT RAISE(ABORT, 'O histórico de preços é somente para inclusão.'); END""",
            """CREATE TRIGGER IF NOT EXISTS trg_historico_precos_sem_delete
                BEFORE DELETE ON historico_precos_venda
                BEGIN SELECT RAISE(ABORT, 'O histórico de preços não pode ser excluído.'); END""",
            """CREATE TRIGGER IF NOT EXISTS trg_produtos_destinacao_insert
                BEFORE INSERT ON produtos
                WHEN NEW.destinacao IS NULL
                  OR lower(trim(NEW.destinacao)) NOT IN ('revenda', 'uso e consumo')
                  OR (lower(trim(NEW.destinacao)) = 'revenda'
                      AND (NEW.preco_venda IS NULL OR NEW.preco_venda <= 0))
                  OR (lower(trim(NEW.destinacao)) = 'uso e consumo'
                      AND NEW.preco_venda IS NOT NULL)
                BEGIN SELECT RAISE(ABORT, 'Informe uma destinação válida e um preço de venda para Revenda.'); END""",
            """CREATE TRIGGER IF NOT EXISTS trg_produtos_destinacao_insert_guard
                BEFORE INSERT ON produtos
                WHEN proj_estoque_auditoria_ativa() != 1
                BEGIN SELECT RAISE(ABORT, 'O cadastro do produto deve passar pelo serviço de negócio.'); END""",
            "DROP TRIGGER IF EXISTS trg_produtos_destinacao_update",
            """CREATE TRIGGER trg_produtos_destinacao_update
                BEFORE UPDATE OF destinacao, preco_venda ON produtos
                WHEN NEW.destinacao IS NULL
                  OR lower(trim(NEW.destinacao)) NOT IN ('revenda', 'uso e consumo')
                  OR (lower(trim(NEW.destinacao)) = 'revenda'
                      AND (NEW.preco_venda IS NULL OR NEW.preco_venda <= 0))
                  OR (lower(trim(NEW.destinacao)) = 'uso e consumo'
                      AND NEW.preco_venda IS NOT NULL)
                  OR (
                      (lower(trim(OLD.destinacao)) IS NOT lower(trim(NEW.destinacao))
                       AND NOT EXISTS (
                           SELECT 1 FROM historico_destinacao h
                           WHERE h.produto_id=OLD.id
                             AND h.estabelecimento=proj_estoque_estabelecimento()
                             AND h.destinacao_anterior IS OLD.destinacao
                             AND h.destinacao_nova IS NEW.destinacao
                      ))
                      OR (OLD.preco_venda IS NOT NEW.preco_venda
                       AND NOT EXISTS (
                           SELECT 1 FROM historico_precos_venda hp
                           WHERE hp.produto_id=OLD.id
                             AND hp.estabelecimento=proj_estoque_estabelecimento()
                             AND hp.destinacao IS NEW.destinacao
                             AND hp.preco_anterior IS OLD.preco_venda
                             AND hp.preco_novo IS NEW.preco_venda
                      ))
                  )
                  OR ((lower(trim(OLD.destinacao)) IS NOT lower(trim(NEW.destinacao))
                       OR OLD.preco_venda IS NOT NEW.preco_venda)
                      AND proj_estoque_auditoria_ativa() != 1)
                BEGIN SELECT RAISE(ABORT, 'A alteração de destinação ou preço deve passar pelo serviço de negócio e ter histórico.'); END""",
        )
        for comando in comandos:
            conexao.execute(comando)
        conexao.commit()
    except Exception:
        conexao.rollback()
        raise


def numero_brasileiro(valor, padrao=None):
    """Converte números em formato brasileiro, incluindo valores em reais."""
    texto = "" if valor is None else str(valor)
    texto = texto.strip().replace("R$", "").replace(" ", "").replace("\u00a0", "")
    if not texto:
        return padrao
    if "," in texto:
        texto = texto.replace(".", "").replace(",", ".")
    elif texto.count(".") > 1:
        texto = texto.replace(".", "")
    elif "." in texto:
        inteiro, fracao = texto.rsplit(".", 1)
        if len(fracao) == 3 and inteiro.lstrip("+-").isdigit():
            texto = inteiro + fracao
    return float(texto)


def normalizar_destinacao(valor):
    """Apresenta os valores legados de finalidade com o rótulo de negócio atual."""
    if not valor:
        return None
    texto = str(valor).strip().casefold()
    if texto in {"venda", "revenda"}:
        return "Revenda"
    if texto == "uso e consumo":
        return "Uso e Consumo"
    return None

ESTOQUE_SQL = """
SELECT p.*,
COALESCE(
    (SELECT SUM(qtd_estoque) FROM itens WHERE produto_id=p.id), 0
) - COALESCE(
    (SELECT SUM(isd.qtd) FROM itens_saida isd
     JOIN saidas s ON s.id=isd.saida_id WHERE isd.produto_id=p.id), 0
) + COALESCE(
    (SELECT SUM(a.diferenca) FROM ajustes_estoque a
     WHERE a.produto_id=p.id), 0
) AS estoque,
CASE WHEN (
    COALESCE((SELECT SUM(qtd_estoque) FROM itens WHERE produto_id=p.id), 0)
    - COALESCE((SELECT SUM(isd.qtd) FROM itens_saida isd JOIN saidas s ON s.id=isd.saida_id WHERE isd.produto_id=p.id), 0)
    + COALESCE((SELECT SUM(a.diferenca) FROM ajustes_estoque a WHERE a.produto_id=p.id), 0)
) > 0 THEN (
    -- Legacy rows may have a stored total but no usable unit price.
    COALESCE((SELECT SUM(COALESCE(NULLIF(valor_unit, 0) * qtd_estoque, CASE WHEN qtd_estoque > 0 THEN valor_total END, 0)) FROM itens WHERE produto_id=p.id), 0)
    - COALESCE((SELECT SUM(COALESCE(NULLIF(valor_unit, 0) * qtd, CASE WHEN qtd > 0 THEN subtotal END, 0)) FROM itens_saida WHERE produto_id=p.id), 0)
    + COALESCE((SELECT SUM(a.diferenca * a.valor_unit) FROM ajustes_estoque a WHERE a.produto_id=p.id), 0)
) / (
    COALESCE((SELECT SUM(qtd_estoque) FROM itens WHERE produto_id=p.id), 0)
    - COALESCE((SELECT SUM(isd.qtd) FROM itens_saida isd JOIN saidas s ON s.id=isd.saida_id WHERE isd.produto_id=p.id), 0)
    + COALESCE((SELECT SUM(a.diferenca) FROM ajustes_estoque a WHERE a.produto_id=p.id), 0)
) ELSE 0 END AS valor_unitario
FROM produtos p
"""


def status_estoque(quantidade, minimo):
    quantidade = float(quantidade or 0)
    minimo = float(minimo or 0)
    if quantidade <= 0:
        return "✕ Sem estoque", "zerado"
    if quantidade <= minimo:
        return "⚠ Estoque baixo", "baixo"
    return "✓ Normal", "normal"
