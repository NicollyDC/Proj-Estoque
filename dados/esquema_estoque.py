"""Esquema vigente comum aos dois arquivos de estoque."""
from dados.estoque import migrar_esquema_destinacao


def preparar_esquema(con):
    con.executescript("""
CREATE TABLE IF NOT EXISTS produtos(
    id INTEGER PRIMARY KEY,
    codigo TEXT UNIQUE NOT NULL,
    nome TEXT NOT NULL,
    unidade TEXT,
    minimo REAL DEFAULT 0,
    finalidade TEXT DEFAULT 'uso e consumo',
    ativo INTEGER DEFAULT 1
);

CREATE TABLE IF NOT EXISTS notas(
    id INTEGER PRIMARY KEY,
    numero TEXT NOT NULL,
    fornecedor TEXT,
    data TEXT,
    faturada INTEGER DEFAULT 0,
    data_faturamento TEXT,
    chave TEXT
);

CREATE TABLE IF NOT EXISTS itens(
    id INTEGER PRIMARY KEY,
    nota_id INTEGER REFERENCES notas(id) ON DELETE CASCADE,
    cod_forn TEXT,
    descricao TEXT,
    qtd REAL,
    unidade TEXT,
    produto_id INTEGER REFERENCES produtos(id),
    fator REAL DEFAULT 1,
    qtd_estoque REAL,
    valor_total REAL,
    valor_unit REAL
);

CREATE TABLE IF NOT EXISTS vinculos(
    fornecedor TEXT,
    cod_forn TEXT,
    produto_id INTEGER REFERENCES produtos(id) ON DELETE CASCADE,
    fator REAL,
    PRIMARY KEY(fornecedor, cod_forn)
);

-- Cabeçalho da saída
CREATE TABLE IF NOT EXISTS saidas(
    id INTEGER PRIMARY KEY,
    responsavel TEXT,
    tipo TEXT,
    data_hora TEXT
);

-- Itens da saída
CREATE TABLE IF NOT EXISTS itens_saida(
    id INTEGER PRIMARY KEY,
    saida_id INTEGER REFERENCES saidas(id) ON DELETE CASCADE,
    produto_id INTEGER REFERENCES produtos(id),
    qtd REAL,
    valor_unit REAL,
    subtotal REAL
);

CREATE TABLE IF NOT EXISTS ajustes_estoque(
    id INTEGER PRIMARY KEY,
    produto_id INTEGER NOT NULL REFERENCES produtos(id),
    estoque_anterior REAL NOT NULL,
    estoque_novo REAL NOT NULL,
    diferenca REAL NOT NULL,
    valor_unit REAL NOT NULL DEFAULT 0,
    data_hora TEXT NOT NULL,
    responsavel TEXT NOT NULL,
    motivo TEXT NOT NULL,
    observacao TEXT
);
""")


    if "chave" not in {row[1] for row in con.execute("PRAGMA table_info(notas)")}:
        con.execute("ALTER TABLE notas ADD COLUMN chave TEXT")
    if "valor_unit" not in {row[1] for row in con.execute("PRAGMA table_info(itens)")}:
        con.execute("ALTER TABLE itens ADD COLUMN valor_unit REAL")

    # Índice para localizar rapidamente NF-e pela chave
    con.execute("""
    CREATE INDEX IF NOT EXISTS idx_notas_chave
    ON notas(chave)
""")

    con.execute("""
    CREATE UNIQUE INDEX IF NOT EXISTS idx_notas_chave_unica
    ON notas(chave)
    WHERE chave IS NOT NULL AND chave != ''
""")

    con.execute("""
    CREATE INDEX IF NOT EXISTS idx_ajustes_estoque_produto_data
    ON ajustes_estoque(produto_id, data_hora)
""")

    con.executescript("""
    CREATE INDEX IF NOT EXISTS idx_itens_nota_produto ON itens(nota_id, produto_id);
    CREATE INDEX IF NOT EXISTS idx_itens_produto ON itens(produto_id);
    CREATE INDEX IF NOT EXISTS idx_itens_saida_saida ON itens_saida(saida_id);
    CREATE INDEX IF NOT EXISTS idx_itens_saida_produto ON itens_saida(produto_id);
""")

    migrar_esquema_destinacao(con)
    con.commit()
