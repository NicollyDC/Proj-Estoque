# Auditoria física e somente de leitura dos bancos SQLite

Gerado em 2026-11-10T09:08:11-03:00.

## Método e segurança

Os três bancos foram abertos com URI SQLite `mode=ro`; cada conexão usou `PRAGMA query_only=ON` e `PRAGMA foreign_keys=ON`. `foreign_keys` é configuração somente da conexão nesta inspeção, não alteração persistida. Não foram importados módulos do aplicativo nem executados comandos de escrita ou migrações. Hashes, salts, tokens, nomes de usuário e nomes exibidos não foram incluídos.

Versão SQLite: **3.50.4**.

## Arquivos SQLite encontrados

- `dados/hotel/estoque.db` — 69,632 bytes (inspecionado)
- `dados/restaurante/estoque.db` — 69,632 bytes (inspecionado)
- `dados/usuarios/usuarios.db` — 12,288 bytes (inspecionado)

Não foram encontrados arquivos SQLite adicionais.

## Resultado por banco

| Banco | Tamanho | Modificado | Integridade | Journal | FK nesta conexão | Tabelas e contagens | Violações FK | Views | Triggers |
|---|---:|---|---|---|---:|---|---:|---:|---:|
| `dados/hotel/estoque.db` | 69,632 B | 2026-10-19T10:55:41-03:00 | `ok` | `delete` | 1 | ajustes_estoque=0, itens=11, itens_saida=0, notas=3, produtos=5, saidas=2, sync_metadata=1, sync_operations=6, vinculos=5 | 0 | 0 | 0 |
| `dados/restaurante/estoque.db` | 69,632 B | 2026-10-19T10:55:41-03:00 | `ok` | `delete` | 1 | ajustes_estoque=0, itens=0, itens_saida=0, notas=0, produtos=0, saidas=1, sync_metadata=1, sync_operations=0, vinculos=0 | 0 | 0 | 0 |
| `dados/usuarios/usuarios.db` | 12,288 B | 2026-10-21T11:53:33-03:00 | `ok` | `delete` | 1 | usuarios=3 | 0 | 0 | 0 |

### Banco de usuários: resumo sem dados pessoais ou credenciais

- Registros: 3; faixa de IDs: [1, 3].
- Perfis: `admin`=1, `operador`=2.
- Situação: `ativo=0`=2, `ativo=1`=1.
- Valores pessoais e campos de autenticação omitidos.

## Estrutura física detalhada

O SQL é o DDL armazenado em `sqlite_master`; colunas, índices e FKs foram obtidos via PRAGMA. Incluem-se índices automáticos de PK/UNIQUE.

### `dados/hotel/estoque.db`

#### `ajustes_estoque` — 0 registro(s)

```sql
CREATE TABLE ajustes_estoque(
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
)
```

| # | Coluna | Tipo | PK ordem | NOT NULL | DEFAULT |
|---:|---|---|---:|---|---|
| 0 | `id` | `INTEGER` | 1 | não | — |
| 1 | `produto_id` | `INTEGER` | 0 | sim | — |
| 2 | `estoque_anterior` | `REAL` | 0 | sim | — |
| 3 | `estoque_novo` | `REAL` | 0 | sim | — |
| 4 | `diferenca` | `REAL` | 0 | sim | — |
| 5 | `valor_unit` | `REAL` | 0 | sim | `0` |
| 6 | `data_hora` | `TEXT` | 0 | sim | — |
| 7 | `responsavel` | `TEXT` | 0 | sim | — |
| 8 | `motivo` | `TEXT` | 0 | sim | — |
| 9 | `observacao` | `TEXT` | 0 | não | — |

Índices:

| Nome | Único | Parcial | Origem | Colunas | SQL |
|---|---:|---:|---|---|---|
| `idx_ajustes_estoque_produto_data` | 0 | 0 | c | `produto_id`, `data_hora` | `CREATE INDEX idx_ajustes_estoque_produto_data     ON ajustes_estoque(produto_id, data_hora) ` |

Chaves estrangeiras:

| Coluna | Referência | ON UPDATE | ON DELETE |
|---|---|---|---|
| `produto_id` | `produtos.id` | NO ACTION | NO ACTION |

#### `itens` — 11 registro(s)

```sql
CREATE TABLE itens(
    id INTEGER PRIMARY KEY,
    nota_id INTEGER REFERENCES notas(id) ON DELETE CASCADE,
    cod_forn TEXT,
    descricao TEXT,
    qtd REAL,
    unidade TEXT,
    produto_id INTEGER REFERENCES produtos(id),
    fator REAL DEFAULT 1,
    qtd_estoque REAL,
    valor_total REAL
, valor_unit REAL)
```

| # | Coluna | Tipo | PK ordem | NOT NULL | DEFAULT |
|---:|---|---|---:|---|---|
| 0 | `id` | `INTEGER` | 1 | não | — |
| 1 | `nota_id` | `INTEGER` | 0 | não | — |
| 2 | `cod_forn` | `TEXT` | 0 | não | — |
| 3 | `descricao` | `TEXT` | 0 | não | — |
| 4 | `qtd` | `REAL` | 0 | não | — |
| 5 | `unidade` | `TEXT` | 0 | não | — |
| 6 | `produto_id` | `INTEGER` | 0 | não | — |
| 7 | `fator` | `REAL` | 0 | não | `1` |
| 8 | `qtd_estoque` | `REAL` | 0 | não | — |
| 9 | `valor_total` | `REAL` | 0 | não | — |
| 10 | `valor_unit` | `REAL` | 0 | não | — |

Índices:

Nenhum.

Chaves estrangeiras:

| Coluna | Referência | ON UPDATE | ON DELETE |
|---|---|---|---|
| `produto_id` | `produtos.id` | NO ACTION | NO ACTION |
| `nota_id` | `notas.id` | NO ACTION | CASCADE |

#### `itens_saida` — 0 registro(s)

```sql
CREATE TABLE itens_saida(
    id INTEGER PRIMARY KEY,
    saida_id INTEGER REFERENCES saidas(id) ON DELETE CASCADE,
    produto_id INTEGER REFERENCES produtos(id),
    qtd REAL,
    valor_unit REAL,
    subtotal REAL
)
```

| # | Coluna | Tipo | PK ordem | NOT NULL | DEFAULT |
|---:|---|---|---:|---|---|
| 0 | `id` | `INTEGER` | 1 | não | — |
| 1 | `saida_id` | `INTEGER` | 0 | não | — |
| 2 | `produto_id` | `INTEGER` | 0 | não | — |
| 3 | `qtd` | `REAL` | 0 | não | — |
| 4 | `valor_unit` | `REAL` | 0 | não | — |
| 5 | `subtotal` | `REAL` | 0 | não | — |

Índices:

Nenhum.

Chaves estrangeiras:

| Coluna | Referência | ON UPDATE | ON DELETE |
|---|---|---|---|
| `produto_id` | `produtos.id` | NO ACTION | NO ACTION |
| `saida_id` | `saidas.id` | NO ACTION | CASCADE |

#### `notas` — 3 registro(s)

```sql
CREATE TABLE notas(
    id INTEGER PRIMARY KEY,
    numero TEXT NOT NULL,
    fornecedor TEXT,
    data TEXT,
    faturada INTEGER DEFAULT 0,
    data_faturamento TEXT,
    chave TEXT
)
```

| # | Coluna | Tipo | PK ordem | NOT NULL | DEFAULT |
|---:|---|---|---:|---|---|
| 0 | `id` | `INTEGER` | 1 | não | — |
| 1 | `numero` | `TEXT` | 0 | sim | — |
| 2 | `fornecedor` | `TEXT` | 0 | não | — |
| 3 | `data` | `TEXT` | 0 | não | — |
| 4 | `faturada` | `INTEGER` | 0 | não | `0` |
| 5 | `data_faturamento` | `TEXT` | 0 | não | — |
| 6 | `chave` | `TEXT` | 0 | não | — |

Índices:

| Nome | Único | Parcial | Origem | Colunas | SQL |
|---|---:|---:|---|---|---|
| `idx_notas_chave_unica` | 1 | 1 | c | `chave` | `CREATE UNIQUE INDEX idx_notas_chave_unica     ON notas(chave)     WHERE chave IS NOT NULL AND chave != '' ` |
| `idx_notas_chave` | 0 | 0 | c | `chave` | `CREATE INDEX idx_notas_chave     ON notas(chave) ` |

Chaves estrangeiras:

Nenhuma.

#### `produtos` — 5 registro(s)

```sql
CREATE TABLE produtos(
    id INTEGER PRIMARY KEY,
    codigo TEXT UNIQUE NOT NULL,
    nome TEXT NOT NULL,
    unidade TEXT,
    minimo REAL DEFAULT 0,
    finalidade TEXT DEFAULT 'uso e consumo',
    ativo INTEGER DEFAULT 1
)
```

| # | Coluna | Tipo | PK ordem | NOT NULL | DEFAULT |
|---:|---|---|---:|---|---|
| 0 | `id` | `INTEGER` | 1 | não | — |
| 1 | `codigo` | `TEXT` | 0 | sim | — |
| 2 | `nome` | `TEXT` | 0 | sim | — |
| 3 | `unidade` | `TEXT` | 0 | não | — |
| 4 | `minimo` | `REAL` | 0 | não | `0` |
| 5 | `finalidade` | `TEXT` | 0 | não | `'uso e consumo'` |
| 6 | `ativo` | `INTEGER` | 0 | não | `1` |

Índices:

| Nome | Único | Parcial | Origem | Colunas | SQL |
|---|---:|---:|---|---|---|
| `sqlite_autoindex_produtos_1` | 1 | 0 | u | `codigo` | `automático (PK/UNIQUE)` |

Chaves estrangeiras:

Nenhuma.

#### `saidas` — 2 registro(s)

```sql
CREATE TABLE saidas(
    id INTEGER PRIMARY KEY,
    produto_id INTEGER REFERENCES produtos(id),
    qtd REAL,
    responsavel TEXT,
    data_hora TEXT,
    tipo TEXT
)
```

| # | Coluna | Tipo | PK ordem | NOT NULL | DEFAULT |
|---:|---|---|---:|---|---|
| 0 | `id` | `INTEGER` | 1 | não | — |
| 1 | `produto_id` | `INTEGER` | 0 | não | — |
| 2 | `qtd` | `REAL` | 0 | não | — |
| 3 | `responsavel` | `TEXT` | 0 | não | — |
| 4 | `data_hora` | `TEXT` | 0 | não | — |
| 5 | `tipo` | `TEXT` | 0 | não | — |

Índices:

Nenhum.

Chaves estrangeiras:

| Coluna | Referência | ON UPDATE | ON DELETE |
|---|---|---|---|
| `produto_id` | `produtos.id` | NO ACTION | NO ACTION |

#### `sync_metadata` — 1 registro(s)

```sql
CREATE TABLE sync_metadata (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                state TEXT NOT NULL DEFAULT 'local_only'
                    CHECK (state IN ('local_only', 'pending', 'syncing', 'synced', 'failed')),
                last_sync_at TEXT,
                last_error TEXT
            )
```

| # | Coluna | Tipo | PK ordem | NOT NULL | DEFAULT |
|---:|---|---|---:|---|---|
| 0 | `id` | `INTEGER` | 1 | não | — |
| 1 | `state` | `TEXT` | 0 | sim | `'local_only'` |
| 2 | `last_sync_at` | `TEXT` | 0 | não | — |
| 3 | `last_error` | `TEXT` | 0 | não | — |

Índices:

Nenhum.

Chaves estrangeiras:

Nenhuma.

#### `sync_operations` — 6 registro(s)

```sql
CREATE TABLE sync_operations (
                operation_id TEXT PRIMARY KEY,
                entity TEXT NOT NULL,
                action TEXT NOT NULL,
                payload TEXT NOT NULL,
                created_at TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending'
                    CHECK (status IN ('pending', 'synced'))
            )
```

| # | Coluna | Tipo | PK ordem | NOT NULL | DEFAULT |
|---:|---|---|---:|---|---|
| 0 | `operation_id` | `TEXT` | 1 | não | — |
| 1 | `entity` | `TEXT` | 0 | sim | — |
| 2 | `action` | `TEXT` | 0 | sim | — |
| 3 | `payload` | `TEXT` | 0 | sim | — |
| 4 | `created_at` | `TEXT` | 0 | sim | — |
| 5 | `status` | `TEXT` | 0 | sim | `'pending'` |

Índices:

| Nome | Único | Parcial | Origem | Colunas | SQL |
|---|---:|---:|---|---|---|
| `idx_sync_operations_status_created` | 0 | 0 | c | `status`, `created_at`, `operation_id` | `CREATE INDEX idx_sync_operations_status_created                 ON sync_operations(status, created_at, operation_id)` |
| `sqlite_autoindex_sync_operations_1` | 1 | 0 | pk | `operation_id` | `automático (PK/UNIQUE)` |

Chaves estrangeiras:

Nenhuma.

#### `vinculos` — 5 registro(s)

```sql
CREATE TABLE vinculos(
    fornecedor TEXT,
    cod_forn TEXT,
    produto_id INTEGER REFERENCES produtos(id) ON DELETE CASCADE,
    fator REAL,
    PRIMARY KEY(fornecedor, cod_forn)
)
```

| # | Coluna | Tipo | PK ordem | NOT NULL | DEFAULT |
|---:|---|---|---:|---|---|
| 0 | `fornecedor` | `TEXT` | 1 | não | — |
| 1 | `cod_forn` | `TEXT` | 2 | não | — |
| 2 | `produto_id` | `INTEGER` | 0 | não | — |
| 3 | `fator` | `REAL` | 0 | não | — |

Índices:

| Nome | Único | Parcial | Origem | Colunas | SQL |
|---|---:|---:|---|---|---|
| `sqlite_autoindex_vinculos_1` | 1 | 0 | pk | `fornecedor`, `cod_forn` | `automático (PK/UNIQUE)` |

Chaves estrangeiras:

| Coluna | Referência | ON UPDATE | ON DELETE |
|---|---|---|---|
| `produto_id` | `produtos.id` | NO ACTION | CASCADE |

Views: nenhuma.
Triggers: nenhum.

### `dados/restaurante/estoque.db`

#### `ajustes_estoque` — 0 registro(s)

```sql
CREATE TABLE ajustes_estoque(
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
)
```

| # | Coluna | Tipo | PK ordem | NOT NULL | DEFAULT |
|---:|---|---|---:|---|---|
| 0 | `id` | `INTEGER` | 1 | não | — |
| 1 | `produto_id` | `INTEGER` | 0 | sim | — |
| 2 | `estoque_anterior` | `REAL` | 0 | sim | — |
| 3 | `estoque_novo` | `REAL` | 0 | sim | — |
| 4 | `diferenca` | `REAL` | 0 | sim | — |
| 5 | `valor_unit` | `REAL` | 0 | sim | `0` |
| 6 | `data_hora` | `TEXT` | 0 | sim | — |
| 7 | `responsavel` | `TEXT` | 0 | sim | — |
| 8 | `motivo` | `TEXT` | 0 | sim | — |
| 9 | `observacao` | `TEXT` | 0 | não | — |

Índices:

| Nome | Único | Parcial | Origem | Colunas | SQL |
|---|---:|---:|---|---|---|
| `idx_ajustes_estoque_produto_data` | 0 | 0 | c | `produto_id`, `data_hora` | `CREATE INDEX idx_ajustes_estoque_produto_data     ON ajustes_estoque(produto_id, data_hora) ` |

Chaves estrangeiras:

| Coluna | Referência | ON UPDATE | ON DELETE |
|---|---|---|---|
| `produto_id` | `produtos.id` | NO ACTION | NO ACTION |

#### `itens` — 0 registro(s)

```sql
CREATE TABLE itens(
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
)
```

| # | Coluna | Tipo | PK ordem | NOT NULL | DEFAULT |
|---:|---|---|---:|---|---|
| 0 | `id` | `INTEGER` | 1 | não | — |
| 1 | `nota_id` | `INTEGER` | 0 | não | — |
| 2 | `cod_forn` | `TEXT` | 0 | não | — |
| 3 | `descricao` | `TEXT` | 0 | não | — |
| 4 | `qtd` | `REAL` | 0 | não | — |
| 5 | `unidade` | `TEXT` | 0 | não | — |
| 6 | `produto_id` | `INTEGER` | 0 | não | — |
| 7 | `fator` | `REAL` | 0 | não | `1` |
| 8 | `qtd_estoque` | `REAL` | 0 | não | — |
| 9 | `valor_total` | `REAL` | 0 | não | — |
| 10 | `valor_unit` | `REAL` | 0 | não | — |

Índices:

Nenhum.

Chaves estrangeiras:

| Coluna | Referência | ON UPDATE | ON DELETE |
|---|---|---|---|
| `produto_id` | `produtos.id` | NO ACTION | NO ACTION |
| `nota_id` | `notas.id` | NO ACTION | CASCADE |

#### `itens_saida` — 0 registro(s)

```sql
CREATE TABLE itens_saida(
    id INTEGER PRIMARY KEY,
    saida_id INTEGER REFERENCES saidas(id) ON DELETE CASCADE,
    produto_id INTEGER REFERENCES produtos(id),
    qtd REAL,
    valor_unit REAL,
    subtotal REAL
)
```

| # | Coluna | Tipo | PK ordem | NOT NULL | DEFAULT |
|---:|---|---|---:|---|---|
| 0 | `id` | `INTEGER` | 1 | não | — |
| 1 | `saida_id` | `INTEGER` | 0 | não | — |
| 2 | `produto_id` | `INTEGER` | 0 | não | — |
| 3 | `qtd` | `REAL` | 0 | não | — |
| 4 | `valor_unit` | `REAL` | 0 | não | — |
| 5 | `subtotal` | `REAL` | 0 | não | — |

Índices:

Nenhum.

Chaves estrangeiras:

| Coluna | Referência | ON UPDATE | ON DELETE |
|---|---|---|---|
| `produto_id` | `produtos.id` | NO ACTION | NO ACTION |
| `saida_id` | `saidas.id` | NO ACTION | CASCADE |

#### `notas` — 0 registro(s)

```sql
CREATE TABLE notas(
    id INTEGER PRIMARY KEY,
    numero TEXT NOT NULL,
    fornecedor TEXT,
    data TEXT,
    faturada INTEGER DEFAULT 0,
    data_faturamento TEXT,
    chave TEXT
)
```

| # | Coluna | Tipo | PK ordem | NOT NULL | DEFAULT |
|---:|---|---|---:|---|---|
| 0 | `id` | `INTEGER` | 1 | não | — |
| 1 | `numero` | `TEXT` | 0 | sim | — |
| 2 | `fornecedor` | `TEXT` | 0 | não | — |
| 3 | `data` | `TEXT` | 0 | não | — |
| 4 | `faturada` | `INTEGER` | 0 | não | `0` |
| 5 | `data_faturamento` | `TEXT` | 0 | não | — |
| 6 | `chave` | `TEXT` | 0 | não | — |

Índices:

| Nome | Único | Parcial | Origem | Colunas | SQL |
|---|---:|---:|---|---|---|
| `idx_notas_chave_unica` | 1 | 1 | c | `chave` | `CREATE UNIQUE INDEX idx_notas_chave_unica     ON notas(chave)     WHERE chave IS NOT NULL AND chave != '' ` |
| `idx_notas_chave` | 0 | 0 | c | `chave` | `CREATE INDEX idx_notas_chave     ON notas(chave) ` |

Chaves estrangeiras:

Nenhuma.

#### `produtos` — 0 registro(s)

```sql
CREATE TABLE produtos(
    id INTEGER PRIMARY KEY,
    codigo TEXT UNIQUE NOT NULL,
    nome TEXT NOT NULL,
    unidade TEXT,
    minimo REAL DEFAULT 0,
    finalidade TEXT DEFAULT 'uso e consumo',
    ativo INTEGER DEFAULT 1
)
```

| # | Coluna | Tipo | PK ordem | NOT NULL | DEFAULT |
|---:|---|---|---:|---|---|
| 0 | `id` | `INTEGER` | 1 | não | — |
| 1 | `codigo` | `TEXT` | 0 | sim | — |
| 2 | `nome` | `TEXT` | 0 | sim | — |
| 3 | `unidade` | `TEXT` | 0 | não | — |
| 4 | `minimo` | `REAL` | 0 | não | `0` |
| 5 | `finalidade` | `TEXT` | 0 | não | `'uso e consumo'` |
| 6 | `ativo` | `INTEGER` | 0 | não | `1` |

Índices:

| Nome | Único | Parcial | Origem | Colunas | SQL |
|---|---:|---:|---|---|---|
| `sqlite_autoindex_produtos_1` | 1 | 0 | u | `codigo` | `automático (PK/UNIQUE)` |

Chaves estrangeiras:

Nenhuma.

#### `saidas` — 1 registro(s)

```sql
CREATE TABLE saidas(
    id INTEGER PRIMARY KEY,
    responsavel TEXT,
    tipo TEXT,
    data_hora TEXT
)
```

| # | Coluna | Tipo | PK ordem | NOT NULL | DEFAULT |
|---:|---|---|---:|---|---|
| 0 | `id` | `INTEGER` | 1 | não | — |
| 1 | `responsavel` | `TEXT` | 0 | não | — |
| 2 | `tipo` | `TEXT` | 0 | não | — |
| 3 | `data_hora` | `TEXT` | 0 | não | — |

Índices:

Nenhum.

Chaves estrangeiras:

Nenhuma.

#### `sync_metadata` — 1 registro(s)

```sql
CREATE TABLE sync_metadata (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                state TEXT NOT NULL DEFAULT 'local_only'
                    CHECK (state IN ('local_only', 'pending', 'syncing', 'synced', 'failed')),
                last_sync_at TEXT,
                last_error TEXT
            )
```

| # | Coluna | Tipo | PK ordem | NOT NULL | DEFAULT |
|---:|---|---|---:|---|---|
| 0 | `id` | `INTEGER` | 1 | não | — |
| 1 | `state` | `TEXT` | 0 | sim | `'local_only'` |
| 2 | `last_sync_at` | `TEXT` | 0 | não | — |
| 3 | `last_error` | `TEXT` | 0 | não | — |

Índices:

Nenhum.

Chaves estrangeiras:

Nenhuma.

#### `sync_operations` — 0 registro(s)

```sql
CREATE TABLE sync_operations (
                operation_id TEXT PRIMARY KEY,
                entity TEXT NOT NULL,
                action TEXT NOT NULL,
                payload TEXT NOT NULL,
                created_at TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending'
                    CHECK (status IN ('pending', 'synced'))
            )
```

| # | Coluna | Tipo | PK ordem | NOT NULL | DEFAULT |
|---:|---|---|---:|---|---|
| 0 | `operation_id` | `TEXT` | 1 | não | — |
| 1 | `entity` | `TEXT` | 0 | sim | — |
| 2 | `action` | `TEXT` | 0 | sim | — |
| 3 | `payload` | `TEXT` | 0 | sim | — |
| 4 | `created_at` | `TEXT` | 0 | sim | — |
| 5 | `status` | `TEXT` | 0 | sim | `'pending'` |

Índices:

| Nome | Único | Parcial | Origem | Colunas | SQL |
|---|---:|---:|---|---|---|
| `idx_sync_operations_status_created` | 0 | 0 | c | `status`, `created_at`, `operation_id` | `CREATE INDEX idx_sync_operations_status_created                 ON sync_operations(status, created_at, operation_id)` |
| `sqlite_autoindex_sync_operations_1` | 1 | 0 | pk | `operation_id` | `automático (PK/UNIQUE)` |

Chaves estrangeiras:

Nenhuma.

#### `vinculos` — 0 registro(s)

```sql
CREATE TABLE vinculos(
    fornecedor TEXT,
    cod_forn TEXT,
    produto_id INTEGER REFERENCES produtos(id) ON DELETE CASCADE,
    fator REAL,
    PRIMARY KEY(fornecedor, cod_forn)
)
```

| # | Coluna | Tipo | PK ordem | NOT NULL | DEFAULT |
|---:|---|---|---:|---|---|
| 0 | `fornecedor` | `TEXT` | 1 | não | — |
| 1 | `cod_forn` | `TEXT` | 2 | não | — |
| 2 | `produto_id` | `INTEGER` | 0 | não | — |
| 3 | `fator` | `REAL` | 0 | não | — |

Índices:

| Nome | Único | Parcial | Origem | Colunas | SQL |
|---|---:|---:|---|---|---|
| `sqlite_autoindex_vinculos_1` | 1 | 0 | pk | `fornecedor`, `cod_forn` | `automático (PK/UNIQUE)` |

Chaves estrangeiras:

| Coluna | Referência | ON UPDATE | ON DELETE |
|---|---|---|---|
| `produto_id` | `produtos.id` | NO ACTION | CASCADE |

Views: nenhuma.
Triggers: nenhum.

### `dados/usuarios/usuarios.db`

#### `usuarios` — 3 registro(s)

```sql
CREATE TABLE usuarios(
                id INTEGER PRIMARY KEY,
                usuario TEXT UNIQUE NOT NULL,
                nome TEXT NOT NULL,
                senha_hash TEXT NOT NULL,
                salt TEXT NOT NULL,
                perfil TEXT NOT NULL DEFAULT 'operador',
                ativo INTEGER NOT NULL DEFAULT 1
            )
```

| # | Coluna | Tipo | PK ordem | NOT NULL | DEFAULT |
|---:|---|---|---:|---|---|
| 0 | `id` | `INTEGER` | 1 | não | — |
| 1 | `usuario` | `TEXT` | 0 | sim | — |
| 2 | `nome` | `TEXT` | 0 | sim | — |
| 3 | `senha_hash` | `TEXT` | 0 | sim | — |
| 4 | `salt` | `TEXT` | 0 | sim | — |
| 5 | `perfil` | `TEXT` | 0 | sim | `'operador'` |
| 6 | `ativo` | `INTEGER` | 0 | sim | `1` |

Índices:

| Nome | Único | Parcial | Origem | Colunas | SQL |
|---|---:|---:|---|---|---|
| `sqlite_autoindex_usuarios_1` | 1 | 0 | u | `usuario` | `automático (PK/UNIQUE)` |

Chaves estrangeiras:

Nenhuma.

Views: nenhuma.
Triggers: nenhum.

## Comparação Hotel x Restaurante

| Tabela | Hotel | Restaurante | Resultado de esquema |
|---|---:|---:|---|
| `ajustes_estoque` | 0 registros | 0 registros | equivalente |
| `itens` | 11 registros | 0 registros | equivalente |
| `itens_saida` | 0 registros | 0 registros | equivalente |
| `notas` | 3 registros | 0 registros | equivalente |
| `produtos` | 5 registros | 0 registros | equivalente |
| `saidas` | 2 registros | 1 registros | DIVERGENTE |
| `sync_metadata` | 1 registros | 1 registros | equivalente |
| `sync_operations` | 6 registros | 0 registros | equivalente |
| `vinculos` | 5 registros | 0 registros | equivalente |

Diferenças físicas: a tabela `saidas` do Hotel contém também `produto_id INTEGER` e `qtd REAL`, com FK de `produto_id` para `produtos(id)`; Restaurante contém somente `id`, `responsavel`, `tipo` e `data_hora`. No Hotel foram contados 2 registros em `saidas` e 0 em `itens_saida`; isso sugere histórico no formato antigo, mas os valores não foram lidos. `itens.valor_unit` tem mesma estrutura efetiva, embora o DDL do Hotel reflita alteração histórica.

## Integridade e recomendações

- `integrity_check`: `ok` nos três arquivos. `foreign_key_check`: zero violações em cada arquivo. Isso não prova regras de negócio nem validação feita quando conexões estavam com FK desativada.
- A conexão read-only iniciou com `foreign_keys=0` (padrão SQLite) e foi habilitada para a inspeção; a flag é por conexão. O código do aplicativo habilita FKs nos bancos Hotel/Restaurante; o conector de usuários não.
- A divergência de `saidas` do Hotel precisa ser reconciliada antes da migração. Confirmar se o histórico legado afeta o saldo requer investigação de valores autorizada separadamente.
- IDs `INTEGER PRIMARY KEY` são locais e podem colidir entre computadores. Adotar UUIDs globais e preservar IDs de origem para mapeamento/compatibilidade; remapear relacionamentos usando UUIDs.
- A chave NF-e é única localmente por banco para valores não vazios. Definir unicidade no escopo do estabelecimento e deduplicação central.
- `vinculos` usa PK composta `(fornecedor,cod_forn)`; ambas as colunas aparecem nullable em `table_info`. Validar/normalizar antes de impor constraints no PostgreSQL.
- Cascatas: `notas → itens`, `saidas → itens_saida` e `produtos → vinculos` em DELETE. Avaliar retenção histórica e auditoria antes de reproduzir exclusão física.
- Muitas colunas relacionais, quantidades e valores aceitam NULL. Revisar constraints após validação dos dados e das regras.
- Não há tabelas de auditoria, dispositivos, permissões ou associações usuário-estabelecimento. Planejar essas estruturas no banco central.
- A tabela local `usuarios` tem 3 registros (1 `admin`, 2 `operador`; 1 ativo, 2 inativos), sem FKs. Preservar IDs como legado; não copiar hash/salt diretamente para Supabase Auth sem estratégia segura e suportada. Considerar convite/reset ou migração controlada.
- Para operação local-first, usar UUIDs estáveis de entidades e operações, escopo explícito de estabelecimento, envio idempotente, cursor por fluxo, recebimento idempotente e trilha de exclusões/conflitos.
- Antes de importar: snapshot, validação relacional, reconciliação do formato antigo de `saidas` do Hotel, mapeamento de IDs e comparação de contagens/saldos. Nada disso foi executado nesta auditoria.

## Limitações e confirmação

Foram inspecionados estrutura, contagens, metadados e integridade; não foram lidos valores de negócio, nomes de usuário ou credenciais. Nenhum arquivo SQLite adicional foi encontrado. Os três bancos mantiveram tamanho e timestamp de modificação durante a inspeção. Nenhum banco foi escrito, migrado ou corrigido. O único arquivo criado é este relatório.
