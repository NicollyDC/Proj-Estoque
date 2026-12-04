# Investigação da divergência da tabela `saidas`

## 1. Resumo

A divergência tem origem em uma mudança de modelo presente no histórico do próprio código. No commit inicial `77c44a2` (28/09/2026), a tabela `saidas` armazenava produto e quantidade no mesmo registro. No commit `e73f7ac` (29/09/2026, “versao com valor unit”), o código foi alterado para separar o cabeçalho (`saidas`) das linhas (`itens_saida`). O commit de divisão dos módulos `7bd1db8` (30/09/2026) já continha o modelo normalizado para Hotel e Restaurante.

A alteração de código não migra a tabela existente. Ela altera o DDL de criação para versões futuras e cria `itens_saida` com `CREATE TABLE IF NOT EXISTS`; não há `ALTER TABLE saidas` nem cópia das colunas antigas. Assim, uma base Hotel que já tivesse o esquema antigo pode conservar `produto_id` e `qtd`, enquanto uma base Restaurante criada depois fica com a estrutura nova. Esta é a explicação sustentada pelo histórico e pelo comportamento SQLite. O arquivo físico antigo não está versionado, portanto não é possível provar quando ou como foi colocado no caminho atual.

Na inspeção atual, os dois registros físicos de `saidas` do Hotel têm `produto_id` e `qtd` nulos, e nenhum item correspondente em `itens_saida`. Eles não contêm movimento de produto recuperável por essas colunas. Os valores de responsável foram deliberadamente omitidos.

## 2. Código e histórico relevantes

### Evolução do esquema

- `dados/hotel/database.py:64-78` e `dados/restaurante/database.py:64-78`: os dois arquivos atualmente definem `saidas(id, responsavel, tipo, data_hora)` e `itens_saida(id, saida_id, produto_id, qtd, valor_unit, subtotal)`.
- `dados/hotel/database.py:101-127` e `dados/restaurante/database.py:100-126`: as migrações tratam chave da NF-e, valor unitário de item e criação de `itens_saida` ausente. Não há migração de `saidas` nem transferência de colunas antigas para `itens_saida`.
- Histórico Git: `77c44a2` cria o esquema legado com `produto_id` e `qtd` em `saidas`. Em `e73f7ac`, esses campos saem do cabeçalho e passam a existir em `itens_saida`; a criação da nova tabela é feita sem rotina de migração dos registros existentes. Em `7bd1db8`, o código separado de Hotel/Restaurante já usa o cabeçalho normalizado.

### Gravação, leitura e exclusão atuais

| Arquivo | Uso de `saidas` / `itens_saida` |
|---|---|
| `estoque_hotel/ui/saidas.py:22-34` (mesmo padrão em Restaurante) | Lista cabeçalhos e agrega quantidade de itens e subtotal por `LEFT JOIN itens_saida`. |
| `estoque_hotel/ui/saidas.py:81-91` | Cria cabeçalho em `saidas` com responsável, tipo e data/hora; não grava produto nem quantidade no cabeçalho. |
| `estoque_hotel/ui/saida_detalhes.py:138-145` | Altera responsável e tipo do cabeçalho. |
| `estoque_hotel/ui/saida_detalhes.py:272-281` | Cria linhas em `itens_saida` com `saida_id`, produto, quantidade, valor unitário e subtotal. |
| `estoque_hotel/ui/saida_detalhes.py:293-294` | Exclui linha de `itens_saida`. |
| `estoque_hotel/ui/saida_detalhes.py:300-309` | Ao fechar uma saída vazia, oferece apagar o cabeçalho; excluir o cabeçalho também apaga itens pela FK em cascata. |
| `estoque_hotel/ui/saidas.py:124` | Exclui cabeçalho por ID. |
| `ui/dashboard.py:258` | Atividade recente lê cabeçalhos de `saidas`; pode mostrar uma saída registrada sem linhas. |
| `ui/dashboard.py:335-337` | Relatório de saídas parte de `itens_saida` e junta cabeçalho e produto. |
| `estoque_hotel/ui/relatorios.py:281-320` (equivalente em Restaurante) | Relatórios de saída consultam `itens_saida`, `saidas` e `produtos`; produto e quantidade vêm da linha. |
| `estoque_hotel/ui/produtos.py:215-217, 521-529` (equivalente em Restaurante) | Verificações de histórico e consultas de saídas usam `itens_saida`, não os campos antigos no cabeçalho. |

A busca no código atual não encontrou leitura explícita de `saidas.produto_id` ou `saidas.qtd`. Há usos de `SELECT *`/`s.*` para carregar cabeçalho, mas os campos consumidos pela interface são data, responsável, tipo e contagens/totais agregados das linhas.

### Estoque e sincronização

`dados/estoque.py:34-45` calcula quantidade disponível como entradas (`SUM(itens.qtd_estoque)`) menos saídas (`SUM(itens_saida.qtd)`, juntando `saidas` pelo cabeçalho) mais ajustes (`SUM(ajustes_estoque.diferenca)`). O cálculo do custo também usa `itens_saida`. Não há parcela que leia `saidas.produto_id` ou `saidas.qtd`.

`dados/sync.py:17-25` inclui tanto `saidas` quanto `itens_saida` na lista de tabelas sincronizáveis. `dados/sync.py:176-205` reconhece DML dessas tabelas e registra SQL/parâmetros no payload da operação. A captura é genérica: não converte o formato legado, não migra linhas e não detecta semanticamente uma saída duplicada. Registros existentes também não são automaticamente enfileirados só por estarem no banco.

## 3. Inspeção dos registros físicos

Consulta feita com SQLite `mode=ro`, `PRAGMA query_only=ON` e sem acessar nomes ou valores pessoais. Os campos foram avaliados por presença/contagem, sem reproduzir valores sensíveis.

| Banco / tabela | Linhas | Campos com valores em todos os registros | Campos nulos em todos os registros | Itens correspondentes |
|---|---:|---|---|---:|
| Hotel `saidas` | 2 | `id`, `responsavel`, `data_hora`, `tipo` | `produto_id`, `qtd` | 0 |
| Restaurante `saidas` | 1 | `id`, `responsavel`, `data_hora`, `tipo` | Não aplicável; colunas antigas não existem | 0 linhas em `itens_saida` no banco |

No Hotel, ambos os `produto_id` são nulos, portanto não apontam para produto; ambos os `qtd` são nulos, não numéricos nem quantidades positivas válidas. Não há linha em `itens_saida` com o mesmo `saida_id`; consequentemente não há correspondência de produto/quantidade. Não é exibido qualquer valor de responsável.

Os dois registros do Hotel são cabeçalhos sem detalhe de estoque no estado atual. Isso é compatível com cabeçalhos vazios criados pelo fluxo atual, mas a inspeção somente dos campos disponíveis não determina quem/quando os criou ou se representam rascunhos, tentativas incompletas ou dados legados. Apesar do formato legado da tabela, esses registros específicos não trazem os campos de item preenchidos.

## 4. Impacto no estoque

- **Código atual:** as duas linhas não reduzem saldo porque o cálculo ignora as colunas legadas e não há `itens_saida` associado.
- **Dados observados:** mesmo que algum consumidor antigo tentasse usar `saidas.qtd`, os dois valores observados são `NULL`. Não há quantidade positiva a contabilizar.
- **Histórico em geral:** se existirem cópias antigas de bancos com `produto_id` e `qtd` preenchidos, o cálculo atual também não os contabiliza. Para esta base física examinada, isso não ocorre nas duas linhas presentes.
- **Limite da conclusão:** não calculei nem alterei saldos. A conclusão é sobre as fontes SQL usadas pelo código e a ausência de quantidade/detalhe nos registros examinados.

## 5. Comparação dos modelos e duplicação

| Modelo | Forma | Evidência de uso |
|---|---|---|
| Legado | Um registro em `saidas` contém cabeçalho mais um `produto_id` e uma `qtd`; representa no máximo uma linha de produto por saída. | Esquema no commit inicial `77c44a2`; a base física Hotel ainda tem essas colunas. |
| Atual | Um registro `saidas` representa o cabeçalho; zero ou mais registros `itens_saida` guardam produtos, quantidades e valores. | Código atual dos dois estabelecimentos; introduzido em `e73f7ac` e mantido em `7bd1db8`. |

Os modelos representam o mesmo conceito geral de retirada, mas com granularidade diferente. O formato normalizado suporta vários produtos por saída e é o utilizado pelos fluxos atuais. Não há evidência para apagar colunas/tabela ou descartar histórico.

Não há duplicação física demonstrada nos registros examinados: Hotel tem zero itens e as colunas antigas estão nulas. Há risco em uma futura importação se um registro legado preenchido for copiado como linha em `itens_saida` e, ao mesmo tempo, reaplicado/importado novamente por sua operação sincronizada; ou se uma mesma saída existente for importada pelos dois formatos sem chave idempotente de origem. A fila genérica de SQL não resolve essa deduplicação por conceito de negócio.

## 6. Preservação na futura migração

1. Preservar todos os IDs locais de cabeçalhos e itens como identificadores de origem, associados a estabelecimento e banco/dispositivo de origem.
2. Criar uma relação de mapeamento de cada cabeçalho local para UUID global e, para itens importados, de cada `itens_saida.id` local para UUID global.
3. Para dados legados com produto/quantidade preenchidos, representar cada linha antiga como item da saída somente após validação de produto, quantidade, data e ausência de item equivalente; reter a proveniência do registro original e uma chave de importação idempotente.
4. Para os dois cabeçalhos atuais do Hotel, preservar o cabeçalho e classificá-lo como sem detalhe durante a reconciliação. Não inventar produto/quantidade nem descartá-lo automaticamente.
5. Comparar contagens e saldos antes/depois em cópia de trabalho controlada, sem executar conversão sobre os bancos originais.

## 7. Questões para decisão humana

- Os dois cabeçalhos vazios do Hotel devem permanecer como histórico sem detalhe, ser marcados como rascunhos/incompletos no destino, ou há contexto operacional externo que explique sua origem?
- Existe outro backup/cópia histórica do banco Hotel que contenha `produto_id` e `qtd` preenchidos para esses IDs? O repositório não contém outra base SQLite para comparação.
- O processo de adoção do sistema copiou/moveu o banco antigo para `dados/hotel/estoque.db`? O histórico de código mostra mudança de caminho na divisão do sistema, mas não versiona nem documenta a movimentação do arquivo de dados.
- A migração deve preservar IDs locais como campos de origem permanentes e definir uma política de retenção para cabeçalhos sem itens?

## 8. Integridade, escopo e limitações

Os bancos foram consultados em conexões SQLite `mode=ro` com `PRAGMA query_only=ON`; `PRAGMA foreign_keys=ON` foi definido apenas na conexão de leitura. Nenhuma migração, escrita ou correção foi executada. A consulta não leu nomes pessoais. O escopo dos registros foi limitado às colunas e relações necessárias para a divergência; não foi feita conferência geral de todos os saldos ou do conteúdo das outras tabelas.

A evidência aponta que o formato normalizado é o mais recente e o atualmente usado pela aplicação. A presença das colunas antigas no Hotel decorre de uma base física criada sob o modelo inicial que não foi reconstruída quando o DDL evoluiu com `CREATE TABLE IF NOT EXISTS`; a causa exata da migração/cópia física dessa base não é comprovável apenas pelo histórico Git disponível.
