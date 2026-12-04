# Arquitetura Supabase do Proj-Estoque — revisão técnica

**Tipo de entrega:** análise estática e proposta revisada. Nenhum código, banco SQLite, serviço Supabase ou R2 foi alterado ou acessado nesta etapa.

**Base da análise:** código-fonte existente e retrato físico dos bancos documentado em `AUDITORIA_FISICA_SQLITE.md` (10/11/2026, 09:08, horário local), além da investigação de `saidas` em `INVESTIGACAO_DIVERGENCIA_SAIDAS.md` e das especificações anteriores de sincronização. O retrato físico é uma fotografia: não significa que os bancos foram reabertos nesta etapa.

## 1. Síntese

O aplicativo hoje é local-first de fato: cada instalação trabalha com SQLite e salva alterações localmente. Há uma fila local de instruções SQL e uma camada de coordenação que prevê estados de sincronização e conflitos. Não há transporte remoto configurado, esquema central Supabase, recebimento de alterações de outros computadores, identidade global de registros ou autorização central por estabelecimento. Portanto, a sincronização bidirecional ainda não está implementada de ponta a ponta.

A proposta revisada mantém as decisões já estabelecidas: SQLite local por computador, PostgreSQL no Supabase como autoridade central, R2 apenas para cópias de segurança criptografadas, isolamento estrito entre Hotel Lorde Camburi e Restaurante, três níveis de acesso, cadastro público desativado, provisionamento seguro do primeiro administrador geral, permissões individuais por usuário e estabelecimento, bloqueio de usuários, dispositivos e auditoria.

O modelo central deve tratar operações de negócio como unidade idempotente, aplicar movimentos de estoque em transação por estabelecimento e produto, manter histórico imutável e devolver confirmação ou conflito persistidos. A fila SQL existente pode ser fonte para uma migração assistida, mas não deve ser reproduzida cegamente no servidor: é acoplada ao esquema local, tem operações por comando SQL e não possui dependências, protocolo ou versionamento suficientes.

### Ajustes técnicos incorporados

| Ajuste na arquitetura revisada | Motivo e evidência |
|---|---|
| Separar UUID global da entidade, ID inteiro local e UUID da operação | O SQLite usa IDs inteiros e a fila usa UUID por instrução. UUID de operação não identifica produto, nota ou saída. Sem UUID global de entidade, IDs de computadores diferentes podem colidir. |
| Definir o escopo da empresa/estabelecimento na operação e validá-lo no servidor | O coordenador local recebe `hotel`/`restaurante`, mas essa etiqueta não é prova de autorização. As filas atuais ficam em bancos separados e não carregam `tenant_id` por linha da fila. |
| Modelar uma operação como evento de negócio com payload estruturado, versão de protocolo, dependências e IDs globais | A fila atual armazena SQL e parâmetros por DML. Uma ação funcional pode gerar várias linhas/commits; SQL local não é contrato remoto estável. |
| Fazer push e pull incrementais com recibos duráveis e cursor por estabelecimento/dispositivo | Não existem transporte configurado, mudanças recebidas nem cursor remoto. Recibos idempotentes e cursor permitem retomar chamadas interrompidas sem duplicar aplicação. |
| Fazer do livro de movimentos a fonte de verdade do estoque; saldo como projeção | Há cálculo local a partir de itens de nota, itens de saída e ajustes. Uma tabela de saldo escrita independentemente criaria uma segunda fonte de verdade. Se necessária por desempenho, a projeção deve ser transacional e reconstruível. |
| Manter conflito comercial distinto de falha de transporte | Erro de conexão é transitório; divergência de saldo requer decisão. Misturá-los pode marcar operação como resolvida sem confirmação do servidor. |
| Preservar a saída original em conflito e registrar resolução como nova operação/UUID | Especificação anterior exige histórico auditável. A nova operação referencia o conflito e só sai de pendente após recibo do servidor. |
| Serializar validação/aplicação de movimentos por estabelecimento e produto no servidor | Duas vendas offline podem passar individualmente pela validação local e exceder o saldo agregado. “Última gravação vence” não é segura para estoque. |
| Não criar linha de movimento para cabeçalho de saída vazio sem decisão de negócio | O banco Restaurante contém cabeçalho sem itens; a estrutura antiga do Hotel também contém cabeçalhos sem correspondência em `itens_saida`. Inventar quantidade alteraria histórico. |
| Trocar a proposta de unicidade de mudanças por operação | Uma operação de negócio pode mudar vários registros. A relação operação → alterações precisa ser um-para-muitos; unicidade por operação impediria representar corretamente a alteração composta. |
| Substituir FK polimórfica ambígua do movimento por origem tipada e integridade explícita | Um movimento deve apontar para exatamente uma origem conhecida (nota/saída/ajuste/estorno), sempre no mesmo estabelecimento. A proposta precisa assegurar exclusividade e escopo, em vez de aceitar referências ambíguas. |
| Adicionar versionamento explícito do esquema local e migração controlada da fila antiga | A inicialização atual faz `CREATE TABLE IF NOT EXISTS` e adições pontuais de colunas; isso não corrige a forma antiga de `saidas` nem registra versão/aplicação de migração. |
| Distinguir autorização de interface da autorização no serviço | Os guards atuais são limitados às telas de usuários; a interface não pode ser a única barreira. Toda operação remota deve validar sessão, vínculo ativo, estabelecimento, permissão e dispositivo no servidor. |
| Não importar automaticamente hashes locais para Auth | O cadastro local usa PBKDF2 com hash/salt próprios. Não foi comprovada compatibilidade/portabilidade segura para Auth; a migração de contas exige fluxo explícito de redefinição/convite. |

## 2. Estado comprovado do código e dos bancos

### 2.1 Código e fluxo atual

- `dados/hotel/database.py` e `dados/restaurante/database.py` definem o esquema operacional. Entidades de negócio têm IDs `INTEGER`; não há UUID global de produto, nota, saída ou ajuste.
- Entidades locais: `produtos`, `notas`, `itens`, `vinculos`, `saidas`, `itens_saida`, `ajustes_estoque`. A separação atual decorre de arquivos SQLite diferentes, não de coluna tenant ou autorização central.
- `dados/usuarios/database.py` mantém `usuarios` em outro SQLite compartilhado localmente, com identificador inteiro, nome de usuário único, hash/salt, perfil `operador` e estado ativo. Não há tabela local de vínculos por estabelecimento.
- `sessao.py` define permissões para administração de usuários: `usuarios.visualizar`, `usuarios.criar`, `usuarios.ativar`, `usuarios.desativar` e `usuarios.redefinir_senha`. Os guards de negócio são escassos; ajuste de produto verifica que há usuário autenticado, mas não uma permissão granular.
- Produtos: criação, edição, desativação ou exclusão conforme existência de histórico. Estoque inicial e ajuste manual geram registro em `ajustes_estoque`. Criação de produto e ajuste inicial usam transação local explícita.
- NF-e/notas: criação manual, importação, edição do cabeçalho, administração das linhas, criação de produto a partir de item e exclusão da nota. O vínculo fornecedor/código é atualizado como consequência de edição/importação de itens. A importação tem transação explícita local.
- Saídas: `saidas.py` cria cabeçalho; `saida_detalhes.py` administra cabeçalho e linhas de `itens_saida`. A gravação de cabeçalho e as linhas pode ocorrer em commits distintos. Não foi identificado estado formal de rascunho/postagem; existe confirmação para apagar cabeçalho vazio ao sair do fluxo.
- O saldo atual em `dados/estoque.py` é calculado por itens de notas menos itens de saídas mais diferenças de ajustes. A consulta não filtra por `notas.faturada`; essa semântica deve ser preservada até aprovação de mudança.
- `dados/sync.py` acompanha DML em tabelas sincronizáveis usando UUID por operação, SQL bruto, parâmetros e ID retornado. O payload depende do esquema local; não contém contrato versionado completo nem dependências entre ações de negócio.
- Há implementação local de persistência de conflito e resolução em `SyncTracker`, mas não existe transporte Supabase configurado. A resolução cria UUID novo, mantém o conflito original e aguarda confirmação. As opções existentes incluem confirmar saldo negativo, corrigir quantidade, repor e reavaliar, ou cancelar.
- O coordenador implementa janela de repouso de 30 minutos, tentativas com espera crescente, lote e limite de encerramento, em thread de fundo. Esses mecanismos não comprovam sincronização remota efetiva.
- `ui/sidebar.py` exibe indicadores locais da fila. O rótulo visual deve depender de recibo real; estado local não deve ser apresentado como confirmação central.

### 2.2 Retrato físico do SQLite

| Banco | Tabelas e contagens registradas no retrato | Observação estrutural |
|---|---|---|
| Hotel | `produtos` 5; `notas` 3; `itens` 11; `vinculos` 5; `saidas` 2; `itens_saida` 0; `ajustes_estoque` 0; `sync_metadata` 1; `sync_operations` 6 | `saidas` tem colunas legadas `produto_id` e `qtd`, nulas nos dois registros, além de colunas do cabeçalho. Não há linha correspondente em `itens_saida`. |
| Restaurante | `produtos` 0; `notas` 0; `itens` 0; `vinculos` 0; `saidas` 1; `itens_saida` 0; `ajustes_estoque` 0; `sync_metadata` 1; `sync_operations` 0 | `saidas` apresenta estrutura normalizada de cabeçalho; existe um cabeçalho sem item no retrato. |
| Usuários | `usuarios` 3 | IDs locais; não há associação por estabelecimento. Nenhum dado pessoal ou credencial é reproduzido aqui. |

O relatório físico registrou `integrity_check` e `foreign_key_check` sem problemas. Não encontrou `sync_operation_conflicts` no retrato. O código atual cria essa tabela no runtime e adiciona campos de retry a `sync_metadata`; isso é divergência entre estado físico observado e estado que a inicialização atual pretende alcançar. Não executei inicialização nem migração nesta revisão.

## 3. Matriz de cruzamento: proposta versus SQLite e código

Legenda: **Existe** = equivalente físico atual; **Parcial** = precursor local ou forma incompleta; **Nova** = não existe como estrutura central/local comprovada; **Alterar** = exige mudança/migração para o papel proposto. “Existente no código” não implica que a tabela já esteja no arquivo SQLite físico.

| Tabela proposta | Estrutura SQLite / uso encontrado | Estado para a arquitetura | Lacunas e operações relevantes |
|---|---|---|---|
| `establishments` | Não há tabela; os dois contextos são separados por arquivo e rótulo de coordenador | Nova | Criar catálogo fixo para Hotel Lorde Camburi e Restaurante; identidade/slug estável; não aceitar tenant enviado pelo cliente sem validar vínculo. |
| `profiles` | `usuarios` local em `dados/usuarios/database.py` | Parcial | Perfil atual `admin`/`operador` não equivale a perfil Auth central nem aos três níveis definidos. Mapear identidade por processo de convite/redefinição, sem assumir reutilização de hash. |
| `establishment_memberships` | Sem equivalente; usuário local não está associado a um estabelecimento no banco de usuários | Nova | Necessário para escopo por pessoa, vínculo ativo/bloqueado e papel local. Definir comportamento do usuário comum em um ou nos dois estabelecimentos. |
| `user_permissions` | Só permissões codificadas em `sessao.py`; sem tabela/permissões individuais por estabelecimento | Parcial | A arquitetura pede permissões individuais. Definir catálogo fechado e concessões/negações por membership, inclusive precedência e limite dos papéis. |
| `devices` | Sem identidade/registro persistente de dispositivo comprovado | Nova | Registrar identidade/revogação e associação com usuário; definir instalação, renovação de credencial e funcionamento offline após revogação. |
| `device_establishments` | Coordenadores separados por banco recebem `hotel`/`restaurante`; sem vínculo persistido | Nova | Restringir cada instalação/identidade a estabelecimento autorizado. A etiqueta do cliente não autoriza acesso. |
| `audit_logs` | Sem livro central de auditoria identificado | Nova | Eventos de autenticação, concessões, bloqueios, operações críticas e decisões de conflito; definir campos, retenção e quem consulta. A fila atual não substitui trilha de auditoria. |
| `products` | `produtos` nos dois bancos; lido por cadastro, estoque e relatórios | Existe localmente; alterar para central | IDs inteiros locais e sem UUID; produto tem ciclo de ativação/remoção condicionado a histórico. Precisa escopo de estabelecimento, UUID global, versão e estado de arquivamento; operações create/update/deactivate/delete. |
| `invoices` | `notas`; criação manual/importação NF-e, edição e exclusão | Existe localmente; alterar | UUID e escopo ausentes. Chave de acesso duplicada é verificada localmente; a proteção deve ser por estabelecimento no servidor. `faturada` não é filtro do cálculo atual; semântica precisa ser confirmada. |
| `invoice_items` | `itens` ligados a `notas` e possivelmente `produtos`; itens não correspondentes podem ter `produto_id` nulo | Existe localmente; alterar | Preservar linhas sem produto e relação; dados de item não necessariamente geram estoque até estarem vinculados conforme regra atual. Precisão de quantidade/valores a confirmar. |
| `supplier_product_links` | `vinculos`, PK composta observada com `fornecedor` e `cod_forn` | Existe localmente; alterar | São nomes/códigos, não entidade de fornecedor. Componentes podem aceitar nulo no SQLite observado; proposta com NOT NULL exigiria saneamento/decisão. Vínculo é atualizado ao salvar/importar item. |
| `stock_exits` | `saidas`; cabeçalho normalizado no Restaurante e em DDL atual; Hotel físico ainda tem colunas legadas | Existe com divergência; alterar | UUID/tenant/versão e estado formal ausentes. Cabeçalho pode existir vazio. No código, criar/editar/excluir cabeçalho; itens são tabela separada. Não descartar colunas/dados legados sem política de migração validada. |
| `stock_exit_items` | `itens_saida`, referência a `saidas`/`produtos`; código cria e exclui linhas | Existe localmente; alterar | Físico do Hotel tem zero linhas; não há UUID global. Persistir quantidade, unidade/valor conforme esquema real e vínculo de produto; confirmar se uma saída composta é uma operação atômica. |
| `stock_adjustments` | `ajustes_estoque`, criado por estoque inicial e ajuste manual; zero linhas no retrato | Existe localmente; alterar | Tem base anterior, quantidade alvo, diferença, custo unitário, ator, data, motivo/observação. Tornar evento imutável e idempotente, com UUID e revisão/base esperada; conflito de base não pode sobrescrever. |
| `stock_movements` | Não existe como tabela física/código central | Nova | Recomendado como livro unificado de eventos derivados de nota/saída/ajuste/estorno, com origem tipada e referência válida. Evitar contar simultaneamente movimento e tabela de origem no saldo. A regra de faturamento permanece pendente. |
| `stock_balances` | Não existe como tabela central; saldo é calculado em `dados/estoque.py` | Nova / preferir projeção | Começar como consulta/projeção derivável. Se for cache persistido, atualizar na mesma transação e garantir reconstrução. Não permitir edição independente. |
| `sync_operations` (central) | Local `sync_operations` em cada banco, seis registros Hotel e zero Restaurante no retrato; fila armazena SQL por DML | Parcial no propósito, nova no contrato central | Não reutilizar schema/payload diretamente. Central deve guardar envelope validado, tenant, device, actor, UUID operação, protocolo, tipo, payload estruturado, hash/recibo, estado e resultado; retenção suficiente para idempotência. |
| `sync_operation_dependencies` | Não existe | Nova | Dependências explícitas para produto antes de nota/saída e operações relacionadas. Definir referência a operação e regra de bloqueio/reordenação. |
| `sync_changes` | Não existe | Nova | Histórico incremental de alterações confirmadas para pull. Um operation pode gerar muitas mudanças; não impor unicidade que limite a uma linha por operação. Cursor ordenável e filtro por tenant. |
| `sync_cursors` | `sync_metadata` local contém estado/timestamp/erro e runtime adiciona retry; sem cursor de pull confirmado | Parcial, mas semântica diferente | Cursor de servidor por estabelecimento e dispositivo é novo. Manter metadata local para agendamento/retry; não tratá-la como cursor remoto nem confirmação. |
| `sync_conflicts` | Conflitos persistidos pelo código em `sync_operation_conflicts`; ausente do retrato físico observado | Parcial no código, tabela física/central nova | Persistir no servidor de forma idempotente com operação original, versão/saldo disponível, produto, dispositivo/ator, detecção e decisão. Cliente deve manter cópia local e estado distinto de erro de transporte. |
| `legacy_import_batches` | Sem equivalente | Nova | Registrar lote e resultado da importação/mapeamento; guardar rastreabilidade, não substituir IDs originais. Não importar fila legada automaticamente sem triagem. |
| `legacy_id_map` | IDs locais numéricos sem tabela de mapeamento | Nova | Mapear banco/instalação + tabela + ID local para UUID global de entidade. Precisa ser permanente e único por origem; evitar colisão entre Hotel, Restaurante e dispositivos. |
| `backup_artifacts` | Nenhum catálogo de backup central identificado; decisão é R2 apenas para backups criptografados | Nova | Metadados de artefato, tenant, versão, hash, chave/versão de criptografia, retenção e resultado. R2 não deve conter dados de sincronização em uso nem substituir PostgreSQL. |
| `local_schema_migrations` | Sem versionador local identificado; inicialização cria tabelas e aplica alterações pontuais | Nova | Necessário para evolução reproduzível dos bancos e conversão segura das estruturas físicas divergentes. Não executar na etapa atual. |
| `usuarios` (local) | Banco separado com usuários locais e credenciais | Existe, destino/transição pendente | Definir período de compatibilidade e corte para Auth. Não sincronizar hashes/salts sem avaliação; preservar mapeamento de usuário histórico/ator de auditoria. |
| `sync_metadata` (local) | Presente em ambos os bancos; runtime acrescenta retry | Existe, alterar com cuidado | Continuar como estado de cliente (retry, agenda, último contato/erro), sem virar fonte da verdade central. Versão de esquema e cursor central devem ter campos/propósitos distintos. |

### 3.1 Estruturas não propostas que a análise exige explicitar

- **Unidade de origem da operação:** cadastro de produto com estoque inicial e criação de nota são fluxos compostos; a fila atual registra DML separado. O protocolo precisa definir se um envelope representa o caso de uso inteiro e como valida/aplica todos os efeitos atomicamente.
- **Cancelamento/estorno:** não foi identificado fluxo geral formal de estorno/cancelamento de movimentos. Exclusão de nota pode remover itens e verificar saldo; exclusão/alteração de saída também apaga ou modifica linhas. O futuro ledger precisa representar compensação auditável, mas a regra legal/operacional para cada tipo depende de aprovação.
- **Revisão de entidade:** produtos/cabeçalhos podem ser editados. A arquitetura precisa de versão/base esperada ou política de conflito por campo. Não aplicar “última gravação vence” para movimentos; para campos descritivos, escolher política explicitamente.
- **Origem do dispositivo local:** uma instalação pode ser restaurada/copied; precisa ID persistente e política para clone. O UUID de operação sozinho não resolve duas cópias da mesma fila.
- **Precisão e unidade:** o esquema e operações tratam quantidades, preço/custo e unidade, mas o contrato central precisa especificar precisão, arredondamento e unidade canônica sem alterar cálculos atuais nesta fase.
- **Estados de saída:** não há estados formais de draft/posted/cancelled comprovados. A proposta não deve supor postagem irreversível até decisão sobre edição, saída vazia e cancelamento.

## 4. Modelo recomendado para estoque e sincronização

### 4.1 Modelo local e central

1. O cliente salva primeiro no SQLite, de forma local e responsiva. A operação local e seu envelope de sincronização precisam pertencer à mesma transação sempre que o caso de uso puder ser expresso como uma unidade.
2. O envelope contém, no mínimo: versão do protocolo; UUID imutável da operação; estabelecimento; dispositivo; usuário autenticado; tipo de operação; IDs globais das entidades afetadas; payload tipado; instante local; versão/base observada; dependências; chave/hash de integridade.
3. IDs inteiros continuam como chaves locais/compatibilidade. Cada entidade sincronizável recebe UUID global. Um mapa permanente associa `(origem local, tabela, id inteiro)` ao UUID; não se substituem IDs históricos sem plano de compatibilidade.
4. Push envia operações em ordem de dependência em lotes. O servidor confere autorização e integridade, aplica cada operação atomicamente, registra resultado durável/idempotente e devolve aceite, rejeição técnica ou conflito de negócio.
5. Pull retorna mudanças confirmadas após cursor por estabelecimento/dispositivo. Cliente aplica em transação e guarda cursor apenas junto com as mudanças aplicadas. Repetição de página/resposta não duplica entidades nem efeitos.
6. Falha de transporte mantém operação pendente, com retentativa progressiva e jitter, sem converter para conflito comercial nem mostrar sincronização confirmada. A rotina de encerramento faz apenas tentativa limitada. Interface permanece não bloqueante.
7. Manter banco e fila separados por tenant como hoje, mas validar tenant no servidor por membership e dispositivo. Segregação local não substitui RLS/autorizações centrais.

### 4.2 Estoque e divergências offline

- O saldo central é calculado por movimentos confirmados originados de entradas/itens vinculados, saídas e ajustes; eventos de compensação não apagam o evento original.
- A validação de uma saída deve bloquear/serializar por tenant+produto enquanto lê o saldo e grava movimento/recibo. O mesmo UUID de operação repetido retorna o resultado original sem nova baixa.
- O saldo exibido offline deve identificar que é **projeção local** e pode divergir do saldo central. A confirmação visual “sincronizado” só pode aparecer depois do recibo central correspondente.
- Em conflito, reter a saída e detalhes originais, persistir os dados de divergência e impedir reenvio automático como nova tentativa normal. Resolução explícita gera novo UUID, aponta para o conflito original e permanece pendente até confirmação.
- Não permitir resolução por simples alteração destrutiva da operação original. Registrar autor, dispositivo, motivo, opção e resultado central.
- Sem política aprovada de reserva/limite offline, o sistema não pode garantir que dois computadores sem comunicação não excedam o saldo agregado. A política de disponibilidade versus prevenção de saldo negativo está pendente (ver seção 7).

### 4.3 Saídas legadas

A evidência do Git indica que a primeira versão de `saidas` tinha `produto_id`/`qtd`; a versão normalizada posterior passou a usar `saidas` como cabeçalho e `itens_saida` como linhas. A criação atual com `CREATE TABLE IF NOT EXISTS` não transforma bancos já existentes. No retrato, as colunas legadas do Hotel estão nulas e os registros não têm itens correspondentes, enquanto o Restaurante apresenta forma normalizada e um cabeçalho vazio.

O código de telas atual grava e consulta itens em `itens_saida`; o cálculo de estoque também usa essa tabela. Não há evidência de consumo das colunas antigas `saidas.produto_id/qtd` no código atual. Elas parecem legado estrutural, mas não devem ser removidas sem cópia/mapeamento validado. A importação central deve preservar ID, cabeçalho, datas, tipo e referência local. Cabeçalhos vazios devem ser importados como cabeçalhos vazios ou ficar em quarentena para revisão; não criar quantidade ou movimento artificial.

## 5. Isolamento, autenticação e autorização

- Cada registro de negócio central precisa pertencer explicitamente a um dos dois estabelecimentos. Toda leitura/escrita deve aplicar RLS por vínculo ativo; toda operação de sincronização também valida usuário e dispositivo no servidor.
- Hotel e Restaurante podem compartilhar catálogo técnico de estabelecimentos, perfis e definições de permissão, mas dados de negócio, cursores, conflitos, operações, auditoria e backups devem ser sempre escopados por estabelecimento. Compartilhamento de usuários não implica compartilhamento de dados.
- Cadastro público permanece desativado. O administrador geral inicial deve ser criado via provisionamento seguro, fora de endpoint público e sem senha padrão exposta. A conta não pode ser promovida por administrador de estabelecimento.
- Três níveis definidos: administrador geral; administrador do estabelecimento; usuário comum. O nível é teto de capacidade e permissões individuais limitam ações. O mecanismo de precedência (papel concede conjunto-base versus permissões explícitas como lista de concessões) deve ser definido antes do desenho de autorização.
- Bloquear usuário deve impedir novas sessões e novas chamadas de sync; decidir prazo/efeito sobre fila offline já armazenada no computador. Revogar dispositivo deve impedir novas confirmações e exigir recuperação/migração da fila pendente, sem apagá-la.
- Segredos Auth ficam no serviço; cliente desktop nunca recebe service-role key. RLS deve cobrir todas as tabelas acessíveis pelo cliente. Funções privilegiadas precisam validar tenant e usuário internamente.
- R2 é exclusivamente para backup criptografado. Chaves não devem ser armazenadas ao lado do artefato; desenhar versionamento/rotação, restore testado, retenção e isolamento de objetos por tenant. R2 não é fila de sync nem fonte ativa de dados.

## 6. Inventário de permissões derivado

O código atual tem cinco permissões verificáveis em `sessao.py`, associadas à administração de usuários. As demais abaixo são **proposta de catálogo futuro**, justificada por ações já disponíveis nas telas/serviços ou por requisitos explícitos de bloqueio, dispositivo, conflito e auditoria. Não há indicação de que estejam implementadas como guards hoje.

| Permissão proposta | Ação autorizada | Funcionalidade/código correspondente | Situação atual |
|---|---|---|---|
| `dashboard.read` | Consultar indicadores e resumo operacional | Dashboard (`ui/dashboard.py`) | Tela existe; guard granular não identificado. |
| `products.read` | Listar e consultar produtos/estoque | `estoque_hotel/ui/produtos.py`, `estoque_restaurante/ui/produtos.py` | Funcionalidade existe; guard granular não identificado. |
| `products.create` | Cadastrar produto | Telas de produtos | Existe; guard granular não identificado. |
| `products.update` | Alterar dados do produto | Telas de produtos | Existe; guard granular não identificado. |
| `products.archive` | Desativar produto com histórico | Fluxo de exclusão/desativação de produto | Existe; guard granular não identificado. |
| `products.delete_without_history` | Apagar produto sem histórico | Mesmo fluxo, quando não há histórico | A exclusão física existe; separar da desativação é necessário para atribuir risco distinto. |
| `stock.read` | Consultar quantidade calculada | `dados/estoque.py`, dashboard, produtos e relatórios | Cálculo existe; sem autorização funcional granular identificada. |
| `stock.initialize` | Definir estoque inicial ao cadastrar produto | Produto + registro em `ajustes_estoque` | Existe como ajuste inicial; atualmente sem permissão específica. |
| `stock.adjust` | Definir estoque atual por ajuste manual, registrar motivo/observação | Fluxo de ajuste de produtos | Existe; há verificação de sessão, mas não permissionamento granular observado. |
| `invoices.read` | Consultar notas e detalhes | Telas de notas e relatórios | Existe; guard granular não identificado. |
| `invoices.create_manual` | Criar nota manual | `ui/notas.py` | Existe; guard granular não identificado. |
| `invoices.import` | Importar XML/consultar dados fiscais e criar nota | `consulta_nfe.py`, `ui/notas.py` | Existe; guard granular não identificado. |
| `invoices.update_header` | Editar dados do cabeçalho | `notas_detalhes.py` | Existe; guard granular não identificado. |
| `invoices.manage_items` | Adicionar, alterar, remover itens e criar produto a partir do item | `notas_detalhes.py` | Existe; inclui atualização consequente de vínculo fornecedor/código. |
| `invoices.delete` | Excluir nota e linhas sujeita às validações existentes | `ui/notas.py` | Existe; guard granular não identificado. |
| `stock_exits.read` | Consultar saídas e itens | `ui/saidas.py`, `saida_detalhes.py`, relatórios | Existe; guard granular não identificado. |
| `stock_exits.create` | Criar cabeçalho de saída | `ui/saidas.py` | Existe; guard granular não identificado. |
| `stock_exits.update` | Editar cabeçalho/itens | `saida_detalhes.py` | Existe; guard granular não identificado. |
| `stock_exits.delete` | Excluir saída/cabeçalho e itens conforme fluxo | `ui/saidas.py`, `saida_detalhes.py` | Existe; guard granular não identificado. |
| `reports.read` | Consultar, filtrar e exportar/imprimir relatórios | `ui/relatorios.py` | Existe; exportação não precisa de permissão separada sem distinção de risco aprovada. |
| `users.read` | Consultar lista e situação de usuários | `ui/usuarios.py` | Atual `usuarios.visualizar`, usada para proteger a tela. |
| `users.create` | Criar usuário de estabelecimento | `ui/usuarios.py` | Atual `usuarios.criar`; precisa impedir concessão de nível global. |
| `users.block` | Bloquear/desativar usuário | Ação de desativação na tela de usuários | Atual `usuarios.desativar`; “bloquear” é o termo futuro alinhado ao requisito. |
| `users.unblock` | Reativar usuário | Ação de ativação | Atual `usuarios.ativar`. |
| `users.reset_credentials` | Iniciar redefinição de credenciais | Ação de redefinição | Atual `usuarios.redefinir_senha`; futuro deve usar fluxo Auth seguro. |
| `memberships.manage` | Criar/remover/alterar vínculo e papel no estabelecimento | Requisito futuro de memberships | Nova; não existe tela/CRUD atual. Escopo limitado ao estabelecimento, sem promover administrador geral. |
| `permissions.manage` | Conceder/revogar permissões individuais dentro do limite do papel | Requisito futuro de permissões individuais | Nova; sem tela atual. Exigir auditoria. |
| `devices.read` | Consultar dispositivos vinculados | Requisito futuro de controle de dispositivos | Nova; não existe inventário atual. |
| `devices.approve` | Aprovar vínculo de dispositivo | Requisito futuro de controle de dispositivos | Nova; decisão de fluxo de cadastro pendente. |
| `devices.revoke` | Revogar dispositivo | Requisito futuro; necessário após perda/comprometimento | Nova; definir tratamento de fila offline pendente. |
| `sync.status.read` | Consultar estado de fila, último recibo e erros compreensíveis | Sidebar e fila local | Indicador local existe; permissão remota/compartilhada não. Não deve permitir acesso a dados de outro tenant. |
| `sync_conflicts.read` | Ver conflitos e detalhes necessários à decisão | `SyncTracker` e requisito de resolução | Persistência local parcial; UI/capacidade central não confirmada. |
| `sync_conflicts.resolve` | Escolher resolução permitida e gerar nova operação | Opções de resolução no `dados/sync.py` | Lógica de fila local existe; autorização central e UI completa precisam ser confirmadas. |
| `audit.read` | Consultar trilha de auditoria | Requisito de auditoria, sem tela atual | Nova e ainda sem justificativa operacional suficiente para delegação; recomendação: acesso restrito a administradores até aprovação. |
| `global.users.manage` | Provisionar/gerir identidades globais e bloquear administradores de estabelecimento | Administrador geral e requisitos de bloqueio | Nova; exclusiva do administrador geral por política de sistema, não concedível por permissionamento local. |
| `global.memberships.manage` | Administrar vínculos entre identidades e estabelecimentos | Administrador geral | Nova; escopo cross-tenant altamente restrito e auditado. |
| `global.devices.manage` | Consultar/revogar dispositivos cross-tenant | Administrador geral | Nova; necessária se controle de dispositivo for central e transversal. |
| `global.audit.read` | Consultar auditoria cross-tenant | Administrador geral | Nova; aprovar necessidade, visibilidade e retenção. |

**Não recomendado como permissão separada sem nova funcionalidade:** gerenciamento de fornecedor, pois hoje `vinculos` é atualizado como efeito de importação/edição de item; login/acesso ao estabelecimento é uma condição de membership, não uma ação comercial; push/pull são funções técnicas do cliente, mas cada operação continua autorizada por escopo/ação no servidor. Se for necessário editar vínculo fornecedor-código de forma independente, criar ação e permissão explícitas.

## 7. Decisões técnicas e decisões que exigem aprovação

### 7.1 Decisões técnicas recomendadas pela análise

Estas são recomendações de arquitetura, não implementação executada:

1. Usar UUID global em todas as entidades de negócio sincronizadas; preservar IDs inteiros como referências locais e usar mapa de IDs legado.
2. Usar envelopes de operação estruturados e versionados; não enviar SQL bruto do cliente como protocolo central.
3. Fazer mutação local + registro de operação na mesma transação do SQLite sempre que componham um caso de uso; definir operações agregadas para NF-e, produto com estoque inicial e saída com seus itens.
4. Tornar histórico de movimentos e decisões de conflito imutável; correções são eventos compensatórios/resoluções com novas identidades.
5. Implementar idempotência durável no servidor e no cliente; operação repetida retorna o primeiro resultado. Incrementar cursor de pull na mesma transação em que alterações recebidas são aplicadas.
6. Isolar por estabelecimento via escopo em cada registro e RLS, além de checagem na camada de serviço; nunca confiar no identificador de tenant enviado pelo desktop.
7. Separar status: pendente local, enviando, confirmado pelo servidor, falha de transporte, conflito de negócio, resolução pendente. Mostrar sincronização concluída só após confirmação central.
8. Criar versionamento de esquema local antes de migração operacional; testar migração em cópias temporárias e validar contagens, IDs, chaves e hashes antes de qualquer adoção.
9. Migrar a fila preexistente com ferramenta de pré-visualização, classificação por operação e preservação de originais; itens sem conversão segura ficam em quarentena recuperável, não são descartados nem marcados como enviados.
10. Construir testes de integração com PostgreSQL/RLS e testes de recuperação de interrupção, além de testes locais com bancos temporários. Testes atuais de sync não cobrem Auth/RLS, pull remoto ou migração de esquema.

### 7.2 Decisões que dependem de aprovação

| Decisão/pergunta objetiva | Opções e impacto |
|---|---|
| **1. Qual política deve valer para saídas feitas offline quando o saldo central já foi consumido?** | **A. Bloquear saídas offline**: evita excesso, reduz disponibilidade sem internet. **B. Permitir e colocar em conflito se insuficiente no servidor**: preserva trabalho local, exige resolução e pode manter projeção negativa/divergente. **C. Reservar cotas offline por dispositivo/produto**: limita conflitos, mas exige alocação e reconciliação de cotas. Sem escolha, não é possível prometer prevenção de saldo negativo global. |
| **2. Uma saída pode ser salva como cabeçalho vazio ou rascunho? O que significa “confirmar/postar”?** | **A. Proibir cabeçalho vazio**: simplifica consistência, pode mudar fluxo atual. **B. Permitir rascunho explícito sem movimento**: exige estados e edição/publicação. **C. Preservar cabeçalho vazio histórico, mas impedir novos**: exige migração com regra temporal. O banco atual contém cabeçalho sem itens. |
| **3. O campo `notas.faturada` deve alterar o saldo?** | Código atual não o usa como filtro. **A. Preservar regra atual**: toda linha vinculada de nota entra na conta. **B. Só movimentar ao faturar/confirmar**: muda cálculo e requer evento de postagem/estorno. O significado operacional atual do campo precisa ser confirmado. |
| **4. Como migrar usuários locais para Supabase Auth?** | **A. Convite/redefinição de senha na primeira entrada**: seguro e simples, exige comunicação/recuperação. **B. Validar credencial antiga uma vez e migrar**: experiência mais contínua, requer análise da implementação PBKDF2 e prova de segurança. **C. Manter login local temporariamente**: compatibilidade, amplia período de dois sistemas de identidade. Não copiar hash/salt sem aprovação técnica de segurança. |
| **5. Qual é a política de saldo offline: disponibilidade ou não permitir saldo negativo?** | Mesmo usando opção B da pergunta 1, decidir se o cliente aceita negativo projetado localmente, impede localmente com saldo possivelmente desatualizado ou mostra alerta e permite exceção autorizada. Cada opção altera fluxo e risco de operação. |
| **6. Um administrador de estabelecimento pode conceder permissões individuais livremente dentro de seu teto?** | **A. Sim, catálogo fechado limitado pelo papel**: flexível, requer UI e auditoria. **B. Não, conjuntos fixos por perfil**: mais simples, não satisfaz granularidade individual plena. Definir também se permissões explícitas podem negar capacidades-base do papel. |
| **7. Quem pode consultar auditoria e por quanto tempo?** | **A. Só administrador geral**: menor exposição, pouca autonomia local. **B. Administrador geral e administrador do estabelecimento dentro do tenant**: facilita operação local. Definir retenção, exportação e registro da própria consulta. |
| **8. Como bloquear conta/dispositivo quando há operações pendentes offline?** | **A. Bloqueio imediato no servidor e fila local em quarentena recuperável**: revogação forte, requer processo de recuperação. **B. Permitir sincronizar operações já criadas durante período de tolerância**: preserva trabalho, deixa credencial válida por mais tempo. **C. Exigir revisão administrativa por operação**: controle maior, custo operacional. |
| **9. Os arquivos Hotel/Restaurante atuais representam bancos independentes que serão carregados separadamente ou existem cópias em diversos computadores que precisam ser mescladas?** | **A. Uma origem local por estabelecimento**: mapeamento inicial direto. **B. Várias instalações com dados históricos divergentes**: exige identificar origem/dispositivo e resolver colisões/duplicatas antes de importar. O retrato de dois arquivos não prova o número de cópias distribuídas. |
| **10. Qual precisão e regra de arredondamento valem para quantidade e valores?** | Preservar exatamente as regras locais reduz diferenças; padronizar escala central pode exigir conversão e validação de totais. Confirmar unidades fracionárias, casas decimais e representação monetária antes de definir contrato. |
| **11. O vínculo fornecedor/código deve ter permissão de edição independente?** | **A. Não**: continua subordinado à permissão de administrar itens de nota. **B. Sim**: requer ação/tela, permissão própria, conflito e auditoria. Hoje a atualização é consequencial. |
| **12. Qual política de backup criptografado no R2?** | Definir quem guarda/rotaciona chave, frequência, retenção, região/tenant, teste de restauração e objetivo de recuperação. Sem isso, “criptografado” não garante que backup possa ser restaurado nem que esteja isolado. |

## 8. Plano de implementação dependente das decisões

1. **Fechar decisões de negócio:** responder questões 1–3, 5, 9–11; aprovar migração de usuários, autoridade de permissões, auditoria e backup. Documentar invariantes de saldo e estados de saída.
2. **Especificar contratos e catálogo:** envelope versionado, identidade de dispositivo/entidade/operação, dependências, resultado/recibo, estados, modelo de resolução e catálogo de permissões. Completar dicionário de campos baseado nos DDLs físicos de cada versão.
3. **Preparar migração local sem tocar originais:** versionador local, adaptadores para forma legada/normalizada de `saidas`, mapas estáveis de IDs, inventário e relatório de diferenças. Ensaiar em cópias descartáveis e validar cópias antes/depois.
4. **Construir autenticação e autorização central:** Auth privado, provisionamento seguro do administrador geral, memberships, permissões, dispositivos, RLS e testes de isolamento tenant. Não habilitar dados de negócio enquanto essas barreiras não passarem.
5. **Implementar operações centrais e livro de estoque:** idempotência, transações por produto/tenant, movimentos/compensações, recibos, conflitos e projeção de saldo. Testar duplicação, concorrência e baixa fora de ordem.
6. **Implementar cliente local:** UUIDs e mapa local, envelope e fila com dependências, gravação atômica, push/pull incremental com cursor, retentativas, recuperação e UI de estado/conflito sem bloquear Tk.
7. **Migrar dados e fila por estabelecimento:** primeiro ensaio controlado; preservar IDs e histórico; reconciliação manual para ambiguidades; nunca reenviar SQL legado sem revisão. Obter aceite explícito da validação de contagens e amostras antes de produção.
8. **Habilitar backups R2 separados:** criptografia, metadados, retenção e restauração verificadas. R2 permanece fora do protocolo de sync.
9. **Operação gradual:** piloto em um estabelecimento/dispositivo, monitorar reconciliação e auditoria, depois habilitar o segundo tenant e demais dispositivos. Ter plano de rollback que não descarta operações locais pendentes.

## 9. Riscos e pontos que não podem ser presumidos

| Criticidade | Risco | Evidência/mitigação requerida |
|---|---|---|
| Crítica | Fila SQL local repetida pode duplicar ou quebrar dados no central | Payload atual é DML por instrução, sem protocolo ou dependências suficientes. Converter/validar cada operação; idempotência no banco central. |
| Crítica | Operações de dois estabelecimentos podem vazar por autorização baseada em rótulo do cliente | Tenant local não é credencial; exigir membership, RLS e validação do escopo em operações e funções. |
| Crítica | Duas saídas offline podem exceder saldo agregado | Validação central serializada detecta, mas disponibilidade permite conflito. Aprovação de política offline obrigatória. |
| Alta | Banco Hotel tem forma legada de `saidas` apesar do código normalizado | `CREATE IF NOT EXISTS` não migra coluna. Ferramenta explícita, cópia, mapeamento e reconciliação antes da centralização. |
| Alta | Entidades sem UUID global e IDs inteiros colidem | IDs locais devem permanecer com namespace de origem e mapa para UUID, sem tratar IDs numéricos como globais. |
| Alta | Caso de uso gera commits/ops parciais | Saída divide cabeçalho/itens; certas edições de nota usam várias chamadas. Agrupar operação ou modelar estados parciais antes do sync. |
| Alta | Bloqueio de usuário/dispositivo pode deixar fila local sem caminho de recuperação | Definir janela/tolerância, quarentena e processo administrativo; nunca apagar operações pendentes automaticamente. |
| Média | Semântica de faturada, saída vazia, precisão e exclusão não estão completamente especificadas | Decisão de negócio e testes de caracterização antes de alterar saldo/estados. |
| Média | DDL/runtime diverge do retrato físico para retry e conflito | Fazer migração versionada e não assumir que inicialização implícita ocorreu em todas as cópias. |
| Média | Cópias locais de um mesmo tenant podem conter duplicatas e IDs divergentes | Descobrir número/origem de instalações e reconciliar antes do backfill. |
| Média | Auditoria de quem alterou/resolveu pode não sobreviver ao processo atual | Registrar ator/dispositivo e decisão no evento central, com retenção e permissão de consulta aprovadas. |

## 10. Perguntas objetivas pendentes

Para fechar o desenho, preciso destas respostas (as opções completas e impactos constam na seção 7.2):

1. Para saídas offline sem saldo central disponível, qual política escolhe: bloquear, permitir conflito posterior ou distribuir cotas offline?
2. Saída vazia deve ser permitida como rascunho, proibida, ou permitida apenas como histórico legado? Quando uma saída passa a movimentar estoque?
3. `faturada` deve alterar o cálculo do saldo ou deve permanecer sem efeito, como no código atual?
4. Na migração de usuários, prefere convite/redefinição de senha, migração após validação da senha antiga, ou período temporário de login local?
5. Administradores de estabelecimento podem conceder permissões individuais dentro do próprio limite? Permissões explícitas negam ou apenas concedem ações do papel?
6. Quem consulta auditoria (geral, administrador local, ambos) e por qual período?
7. Ao bloquear dispositivo/usuário com fila pendente, bloqueio é imediato com quarentena, há tolerância para drenar operações anteriores, ou revisão operação a operação?
8. Existem várias cópias distribuídas dos bancos Hotel/Restaurante que precisam ser unificadas, ou cada arquivo auditado é a única origem histórica do estabelecimento?
9. Quais casas decimais/unidades e regras de arredondamento são exigidas para quantidade, preço e custo?
10. O vínculo fornecedor/código precisa de administração independente dos itens de nota?
11. Qual frequência, retenção, gestão de chaves e objetivo de restauração dos backups criptografados no R2?

## 11. Escopo efetivamente revisado e limitações

Foram cruzados os documentos de auditoria física e divergência, a arquitetura anterior, especificações técnicas anteriores e os principais módulos fonte citados neste relatório: bancos Hotel/Restaurante/usuários, sincronização, estoque, sessão, navegação, produtos, notas, detalhes de notas, saídas, detalhes de saídas, dashboard, relatórios e inicialização. A revisão foi estática do código e usou as contagens/estruturas já registradas no retrato físico mencionado.

Não houve inspeção visual executada de cada tela nem análise de todos os caminhos de execução em interface; portanto, este documento não afirma revisão visual completa. Não foram abertos/alterados bancos nesta etapa, não houve conexão com Supabase/R2, execução SQL, migração ou testes. As permissões comerciais listadas são requisitos recomendados derivados de funcionalidades encontradas, e não afirmação de que já são aplicadas. A especificação física detalhada de cada coluna/índice permanece nos relatórios de auditoria citados; esta revisão concentra-se no cruzamento arquitetural e nas lacunas que afetam o desenho central.
