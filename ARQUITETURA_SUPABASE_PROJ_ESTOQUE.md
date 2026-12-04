# Arquitetura proposta para Supabase — Proj-Estoque

**Status:** proposta de planejamento para revisão. Nenhuma migração, tabela, política ou integração foi implementada. O documento cruza o código atual, os relatórios de auditoria e a estrutura física SQLite previamente inspecionada.

## 1. Resumo e decisões

### Definido

- SQLite local-first por computador; continua operando sem internet.
- Supabase PostgreSQL é o repositório central compartilhado. Supabase Auth autentica pessoas.
- Cloudflare R2 guarda somente backups cifrados; não serve consultas ou operações.
- Hotel Lorde Camburi e Restaurante são escopos isolados. Um usuário pode ter membership em um ou em ambos.
- Há administrador global, administrador do estabelecimento e usuário comum; permissões funcionais são configuráveis por usuário e estabelecimento.
- Cadastro público desativado; primeiro administrador global provisionado por procedimento seguro.
- Nenhuma chave service_role ou outra credencial administrativa vai no desktop.

### Recomendado

Desktop com SQLite e fila durável de operações de domínio → Edge Function/RPC autenticada → Postgres com RLS. Escritas de estoque e administração passam por operações transacionais estreitas. O cliente não envia SQL bruto. R2 armazena arquivos cifrados e não pesquisáveis.

Hoje não há UUID global para entidades de negócio, membership, dispositivo, auditoria ou autorização central. A fila existente cria UUIDs para operações e registra SQL. O banco de usuários é local e compartilhado na instalação. A tabela física Hotel saidas ainda possui colunas do modelo antigo, embora o código atual use cabeçalho + itens_saida.

## 2. Arquitetura geral

~~~mermaid
flowchart LR
  subgraph PC[Computador autorizado]
    UI[Aplicativo]
    DB[(SQLite local)]
    Q[Fila local: operações UUID]
    UI --> DB --> Q
  end
  A[Supabase Auth]
  API[Edge Functions / RPC autenticadas]
  PG[(PostgreSQL com RLS)]
  FEED[Feed de mudanças e cursores]
  BK[Serviço de backup]
  R2[(Cloudflare R2 cifrado)]
  UI -->|token de usuário| A
  Q -->|push idempotente| API --> PG
  PG --> FEED
  FEED -->|pull por cursor| Q
  DB -->|snapshot cifrado| BK --> R2
  PG --> BK
~~~

Auth fornece subject do usuário. API valida token, membership, permissão e dispositivo; nunca confia somente no estabelecimento/usuário informado pelo cliente. PostgreSQL é a fonte compartilhada; SQLite é cópia local e outbox. Aplicação de mudanças recebidas não pode reenfileirá-las. RLS controla cada linha, mas não substitui validação de domínio na API.

## 3. Convenções e isolamento

- Cada entidade sincronizada usa PK UUID global. Para criação offline, o cliente gera UUID antes de gravar; não renumera IDs locais existentes.
- Todas as linhas operacionais carregam establishment_id UUID NOT NULL. FKs compostas (establishment_id, parent_id) impedem relacionamento cruzado entre empresas; cada tabela referenciada declara UNIQUE(establishment_id,id).
- IDs INTEGER antigos ficam somente no mapa de legado, junto da origem do banco/lote. Um ID local não é ID global.
- Datas com horário são timestamptz UTC; datas fiscais são date. Valores monetários NUMERIC; quantidades NUMERIC com escala aprovada após validar dados.
- Para products, invoices e supplier_product_links, “metadados comuns” significa exatamente created_at timestamptz NOT NULL DEFAULT now(), created_by uuid NULL, updated_at timestamptz NOT NULL DEFAULT now(), updated_by uuid NULL, device_id uuid NULL, version bigint NOT NULL DEFAULT 1 e deleted_at timestamptz NULL. created_by/updated_by referenciam profiles ON DELETE SET NULL; device_id referencia devices ON DELETE SET NULL. Documentos já postados e movimentos não usam tombstone; corrigem-se com evento de reversão auditado.
- Não usar exclusão física em documentos/movimentos referenciados. Usar tombstone/arquivamento e manter histórico.
- Os dois estabelecimentos podem ter nomes/códigos de produto iguais sem compartilhar entidade ou saldo.

## 4. Diagrama proposto

~~~mermaid
erDiagram
  establishments ||--o{ establishment_memberships : grants
  profiles ||--o{ establishment_memberships : joins
  establishment_memberships ||--o{ user_permissions : has
  permission_definitions ||--o{ user_permissions : defines
  profiles ||--o{ devices : owns
  devices ||--o{ device_establishments : authorized
  establishments ||--o{ products : scopes
  establishments ||--o{ invoices : scopes
  invoices ||--o{ invoice_items : contains
  products ||--o{ invoice_items : receives
  products ||--o{ supplier_product_links : maps
  establishments ||--o{ stock_exits : scopes
  stock_exits ||--o{ stock_exit_items : contains
  products ||--o{ stock_exit_items : reduces
  products ||--o{ stock_adjustments : adjusts
  products ||--o{ stock_movements : records
  products ||--|| stock_balances : totals
  establishments ||--o{ sync_operations : accepts
  sync_operations ||--o{ sync_operation_dependencies : depends
  sync_operations ||--o{ sync_conflicts : conflicts
  establishments ||--o{ sync_changes : publishes
  devices ||--o{ sync_cursors : advances
  legacy_import_batches ||--o{ legacy_id_map : maps
  establishments ||--o{ backup_artifacts : backs_up
~~~

audit_logs referencia o alvo por target_type + target_id (polimórfico); o escritor transacional valida o alvo, pois uma FK genérica não existe.

## 5. Dicionário de dados proposto

Tipos e constraints são recomendações para discussão, não DDL aprovado. Toda tabela com establishment_id tem índice/constraint que preserva escopo. Onde FK de usuário/dispositivo aparece, evitar apagar a identidade física; reter auditoria com SET NULL apenas quando necessário.

### Administração e segurança

| Tabela | Colunas e finalidade | PK / UNIQUE / CHECK | FKs, exclusão e índices |
|---|---|---|---|
| establishments | id uuid, code text, name text, active boolean, created_at/updated_at timestamptz. Cadastro dos dois escopos. | PK id; UNIQUE code; CHECK code limitado aos códigos provisionados. | Seed de IDs estáveis. Desativar, não excluir. |
| profiles | user_id uuid, display_name text, global_role text, status text, created_at/updated_at. Perfil de aplicação ligado ao Auth. | PK user_id; CHECK global_role user/global_admin; CHECK status active/blocked. | user_id → auth.users(id) ON DELETE CASCADE apenas em exclusão formal. Papel global não editável pelo cliente/local admin. |
| establishment_memberships | id uuid, establishment_id uuid, user_id uuid, scope_role text, status text, granted_by uuid, created_at/updated_at/revoked_at timestamptz. | PK id; UNIQUE(establishment_id,user_id); CHECK role establishment_admin/common_user; CHECK status invited/active/blocked/revoked. | estab → RESTRICT; user → profiles; concedente → profiles SET NULL. Índices user/status e estab/status. |
| permission_definitions | permission_key text, description text, scope text, sensitive boolean, active boolean. Catálogo controlado por migrations. | PK permission_key; CHECK scope global/establishment. | Sem escrita pelo cliente; autenticação pode ler catálogo ativo. |
| user_permissions | id uuid, membership_id uuid, permission_key text, effect text, granted_by uuid, created_at/updated_at. | PK id; UNIQUE(membership_id,permission_key); CHECK effect allow/deny. Sem linha = negar; deny prevalece. | membership e catálogo ON DELETE RESTRICT; concedente SET NULL. Índices membership e chave. RPC limita concessão ao teto do concedente. |
| devices | id uuid, owner_user_id uuid, device_name text, public_key text, key_fingerprint text, status text, created_at/last_seen_at/revoked_at timestamptz. | PK id; UNIQUE fingerprint; CHECK pending/active/revoked/blocked. | owner → profiles RESTRICT. Índice owner/status. Segredo privado fica só no dispositivo. |
| device_establishments | device_id uuid, establishment_id uuid, status text, approved_by uuid, created_at/revoked_at. Associação de autorização por empresa. | PK composta(device_id,establishment_id); CHECK active/revoked/blocked. | device/estab RESTRICT; aprovador SET NULL. Admin de uma empresa não revoga a outra. |
| audit_logs | id uuid, establishment_id uuid NULL, actor_user_id uuid NULL, device_id uuid NULL, action text, target_type text, target_id uuid NULL, before_data/after_data jsonb NULL, request_id uuid, created_at timestamptz. | PK id; evento operacional exige estab; global pode ter estab NULL. | estab RESTRICT; actor/device SET NULL. Índices estab/data, actor/data, alvo. Append-only; redigir segredos do JSON. |

O papel global é privilégio especial provisionado por operador seguro. Papel local limita teto administrativo; permissões individuais descrevem ações. UI não é autoridade, e nenhuma RPC local pode alterar global_role ou associar usuário ao outro estabelecimento.

### Operação por estabelecimento

Para registros com edição, considerar version, timestamps, autor, device e tombstone conforme necessário. Restringir exclusão quando há referência histórica.

| Tabela | Colunas propostas | PK / UNIQUE / CHECK | FKs, exclusão e índices |
|---|---|---|---|
| products | id uuid, establishment_id uuid, code text, name text, unit text NULL, minimum_stock numeric(18,4) NOT NULL DEFAULT 0, purpose text NULL, active boolean NOT NULL DEFAULT true, created_at timestamptz NOT NULL DEFAULT now(), created_by uuid NULL, updated_at timestamptz NOT NULL DEFAULT now(), updated_by uuid NULL, device_id uuid NULL, version bigint NOT NULL DEFAULT 1, deleted_at timestamptz NULL. | PK id; UNIQUE(establishment_id,id), UNIQUE(establishment_id,code); CHECK mínimo >= 0. | Estab; autor/device conforme convenção; refs históricas usam RESTRICT. Índice(establishment_id,active,name). |
| invoices | id uuid, establishment_id uuid, number text NOT NULL, supplier_name text NULL, invoice_date date NULL, billed boolean NOT NULL DEFAULT false, billing_date date NULL, access_key text NULL, created_at timestamptz NOT NULL DEFAULT now(), created_by uuid NULL, updated_at timestamptz NOT NULL DEFAULT now(), updated_by uuid NULL, device_id uuid NULL, version bigint NOT NULL DEFAULT 1, deleted_at timestamptz NULL. | PK id; UNIQUE(establishment_id,id); UNIQUE parcial(establishment_id,access_key) quando não nula/vazia; formato NF-e de 44 dígitos sujeito a validação. | Estab; autores/devices conforme convenção; itens RESTRICT; não excluir fisicamente após gerar movimentos. Índices estab/data e estab/number. |
| invoice_items | id uuid, establishment_id uuid, invoice_id uuid, supplier_code text NULL, description text NULL, quantity numeric(18,4) NULL, unit text NULL, product_id uuid NULL, conversion_factor numeric(18,6) default 1, stock_quantity numeric(18,4) NULL, total_value numeric(18,2) NULL, unit_value numeric(18,6) NULL, line_number integer NULL. | PK id; UNIQUE(estab,id); CHECK fator > 0; quantidades/valores >= 0 quando preenchidos. | FKs compostas para invoices e products com RESTRICT. Índices estab/invoice e estab/product. Sem unique em supplier_code por linha sem evidência de negócio. |
| supplier_product_links | id uuid, establishment_id uuid, supplier_name text NOT NULL, supplier_product_code text NOT NULL, product_id uuid NOT NULL, conversion_factor numeric(18,6) NOT NULL, created_at timestamptz NOT NULL DEFAULT now(), created_by uuid NULL, updated_at timestamptz NOT NULL DEFAULT now(), updated_by uuid NULL, device_id uuid NULL, version bigint NOT NULL DEFAULT 1, deleted_at timestamptz NULL. | PK id; UNIQUE(estab,id); UNIQUE(estab,supplier_name,supplier_product_code); CHECK fator > 0. | product → products RESTRICT; autor/device conforme convenção. Índice por product. Vínculos não compartilhados entre empresas. |
| stock_exits | id uuid, establishment_id uuid, responsible text, type text, occurred_at timestamptz, state text, created_at timestamptz NOT NULL DEFAULT now(), created_by uuid NULL, updated_at timestamptz NOT NULL DEFAULT now(), updated_by uuid NULL, device_id uuid NULL, version bigint NOT NULL DEFAULT 1. | PK id; UNIQUE(estab,id); CHECK type perda/uso e consumo/venda; state proposto draft/posted/voided/legacy_empty. | Estab; autor/device conforme convenção. Índice estab/data e estab/type/data. Estado novo requer aprovação. |
| stock_exit_items | id uuid, establishment_id uuid, exit_id uuid, product_id uuid, quantity numeric(18,4), unit_value numeric(18,6), subtotal numeric(18,2), created_at/by/device. | PK id; UNIQUE(estab,id); CHECK quantity > 0 e valores >= 0. | exit/product compostas RESTRICT. Índices estab/exit e estab/product. Imutável após postagem. |
| stock_adjustments | id uuid, establishment_id uuid, product_id uuid, previous_stock/target_stock/difference numeric(18,4), unit_value numeric(18,6), occurred_at timestamptz, responsible text, reason text, observation text NULL, autor/device. | PK id; UNIQUE(estab,id); CHECK difference = target - previous; validar valores não negativos. | product RESTRICT. Índice estab/product/data. Imutável; correção por ajuste compensatório. |
| stock_movements | id uuid, establishment_id uuid, product_id uuid, movement_type text, quantity_delta numeric(18,4) signed, unit_value numeric(18,6), occurred_at timestamptz, source_invoice_item_id/source_exit_item_id/source_adjustment_id/reversal_of_movement_id uuid NULL, operation_id/device_id/actor_user_id uuid NULL. | PK id; CHECK exatamente uma origem/fonte; CHECK tipo compatível com sinal; UNIQUE parcial por cada fonte de documento evita movimento original duplicado. | Product, estab, fontes documentais e reversão por FK composta RESTRICT. Índice estab/product/data. Reversão é nova linha imutável; somente função transacional grava. |
| stock_balances | establishment_id uuid, product_id uuid, quantity_on_hand numeric(18,4), value_on_hand numeric(18,2), revision bigint, updated_at timestamptz. | PK(establishment_id,product_id); CHECK revision >= 0; regra para saldo/valor negativos depende da política aprovada. | Product com FK composta RESTRICT. Cache/materialização, não aceitar valor enviado pelo cliente. |

invoice_items sem product_id não gera movimento, igual ao comportamento atual. A entrada é stock_quantity; saída é quantidade negativa do item; ajuste é difference. O ledger e a projeção de saldo devem ser validados contra a fórmula atual antes do cutover. Os campos atuais de saída incluem snapshot de custo unitário e subtotal.

### Sincronização, migração e backup

| Tabela | Colunas propostas | PK / UNIQUE / CHECK | FKs, exclusão e índices |
|---|---|---|---|
| sync_operations | operation_id uuid, establishment_id uuid, device_id/user_id uuid, operation_type/entity_type text, entity_id uuid, schema_version integer, payload jsonb canônico, payload_hash bytea, client_created_at/received_at/applied_at timestamptz, outcome text, server_seq bigint NULL, response jsonb NULL. | PK operation_id (ou composta com estab); UNIQUE(estab,operation_id); CHECK schema_version > 0 e outcome enumerado. | FKs estab/device/user. Índices estab/received, estab/entity, estab/outcome. Nada de SQL bruto. Mesmo ID + mesmo hash idempotente; hash diferente rejeitado. |
| sync_operation_dependencies | establishment_id uuid, operation_id uuid, depends_on_operation_id uuid. | PK composta; CHECK IDs diferentes. | Ambas FKs para sync_operations RESTRICT. Índice depende de. RPC verifica ciclo, existência e tenant. |
| sync_changes | establishment_id uuid, server_seq bigint, change_id uuid, operation_id uuid NULL, entity_type text, entity_id uuid, change_type text, schema_version integer, payload jsonb, created_at timestamptz. | PK change_id; UNIQUE(estab,server_seq); UNIQUE parcial(estab,operation_id,entity_type,entity_id,change_type), permitindo várias entidades alteradas numa operação. | Estab; índice estab/seq. Feed append-only, incluindo tombstone. |
| sync_cursors | id uuid, establishment_id uuid, device_id uuid, flow text, cursor_seq bigint, updated_at timestamptz. | PK id; UNIQUE(estab,device,flow); CHECK flow pull/push e cursor >= 0. | Estab/device RESTRICT. Índice device/estab. |
| sync_conflicts | id uuid, establishment_id uuid, operation_id uuid, conflict_type text, client_base_version/server_version bigint NULL, details jsonb, status text, resolution_operation_id uuid NULL, resolved_by uuid NULL, detected_at/resolved_at timestamptz. | PK id; UNIQUE(estab,operation); CHECK open/resolution_pending/resolved/rejected. | Op/resolução RESTRICT; user SET NULL. Índice estab/status/date. Original nunca é sobrescrita. |
| legacy_import_batches | id uuid, source_database text, source_instance_id uuid, establishment_id uuid NULL, source_fingerprint bytea, status text, started_at/completed_at timestamptz, summary jsonb, created_by uuid NULL. | PK id; UNIQUE(source,instance,fingerprint); CHECK source hotel/restaurante/usuarios; estabelecimento nulo só para banco global de usuários. | Estab RESTRICT; criador SET NULL. Índice status/estab. |
| legacy_id_map | id uuid, batch_id uuid, entity_type text, local_key text, global_id uuid, mapped_at timestamptz. | PK id; UNIQUE(batch,entity_type,local_key), UNIQUE(batch,entity_type,global_id). | Batch RESTRICT. global_id polimórfico validado pela ferramenta. local_key aceita ID numérico ou chave composta antiga de vinculos. |
| backup_artifacts | id uuid, establishment_id uuid NULL, backup_scope text, source_device_id uuid NULL, object_key text, cipher text, format_version integer, wrapped_dek bytea, kms_key_version text, ciphertext_sha256 bytea, size_bytes bigint, created_at/retention_until timestamptz, status text. | PK id; UNIQUE object_key; CHECK scope e status conhecidos; size > 0. | Estab/device; índices estab/data e retenção. wrapped_dek é ciphertext da chave de dados, não a chave em claro; chave mestra/serviço de KMS permanece fora do cliente e do R2. |

As migrations versionadas do Supabase CLI controlam a implantação do esquema; não expor tabela interna de versionamento ao app. Catálogo permission_definitions recebe seeds por migration.

## 6. Estoque e operações concorrentes

Código atual: saldo = SUM(itens.qtd_estoque) − SUM(itens_saida.qtd) + SUM(ajustes_estoque.diferenca), em dados/estoque.py. A consulta não filtra notas por billed/faturada; portanto todos os itens vinculados a produto entram no saldo. O custo usado na saída é gravado na linha. O desktop valida contra seu próprio SQLite, portanto não consegue impedir duas retiradas concorrentes quando dispositivos estão offline.

Proposta para o servidor:

1. Uma RPC transacional valida identidade/permissão/device e bloqueia stock_balances do produto com SELECT FOR UPDATE.
2. Valida revisão e saldo; insere o detalhe, o movimento imutável, atualiza saldo/revision, escreve audit_logs, sync_changes e recibo da operação atomicamente.
3. Movimento repetido da mesma fonte não duplica por unique; operação repetida devolve resultado persistido; conteúdo divergente com mesmo UUID é rejeitado.
4. Em offline, saída local fica provisória até servidor aceitar. Se outro dispositivo consumiu o saldo, servidor preserva a saída e cria conflito; nunca apaga o original.
5. Ajuste envia base/revision, saldo pretendido/diferença, motivo, autor e device. Base divergente exige revisão, sem sobrescrita silenciosa.
6. Exclusão de operação postada vira estorno compensatório; draft local pode ser editado antes da postagem, conforme regra final.

Não há como garantir saldo global atual em vários dispositivos desconectados. Aprovar: aceitar possível saldo negativo provisório; atribuir cotas offline por device/produto; ou exigir rede para algumas saídas. Isso é decisão de negócio, não resolvida por RLS.

O estado draft/posted/voided/legacy_empty é uma proposta de ciclo de vida que modifica o modelo atual e depende de aprovação. É necessária para distinguir edição de rascunho de movimento contabilizado; validar projeção no staging antes de adotá-lo.

## 7. Hierarquia e permissões

- Global admin: provisionado com procedimento seguro e MFA; gerencia as duas empresas. Nenhuma UI ou RPC local pode criar/promover global admin.
- Admin do estabelecimento: membership ativa; pode administrar pessoas, permissões e dispositivos somente no próprio tenant. Não pode criar membership no outro nem superar seu teto.
- Usuário comum: acesso explícito por permission key. Ausência = negar; deny prevalece.
- Exemplos de catálogo: products.read/manage, invoices.import/manage, stock_exits.create/manage, stock_adjustments.create, reports.read, users.manage, permissions.manage, devices.revoke. Inventariar ações reais antes de fechar lista.
- Bloqueio/revogação impede novas operações online, mas dispositivo offline não recebe o bloqueio até reconectar. Operações pendentes permanecem locais, sem ser apagadas ou confirmadas.
- Tokens Auth são de usuário. Guardar refresh token pelo Windows Credential Manager/DPAPI. Definir prazo e limite do acesso offline; não confundir perfil visual com autorização efetiva.
- A tabela local de usuários tem hash PBKDF2/salt, mas não existe estratégia aprovada de importação para Auth. Preferir convite/reset de senha; nunca migrar hash/salt às cegas.

## 8. RLS e API segura

Helpers recomendados: is_global_admin(), is_active_member(establishment_id), has_permission(establishment_id,key), is_establishment_admin(establishment_id), device_allowed(establishment_id,device_id). SECURITY DEFINER só com search_path fixo, nomes qualificados, EXECUTE revogado de PUBLIC e teste contra recursão. A API sempre valida auth.uid() real e tenant da linha.

| Tabelas | Leitura | Escrita |
|---|---|---|
| establishments | Global admin ou membro do próprio escopo | Global admin via fluxo seguro; sem DELETE |
| profiles | Próprio perfil; admin local somente usuários com membership no escopo; global admin | Usuário altera só display_name permitido; role/status por função privilegiada |
| memberships | Própria membership e admins no escopo | RPC valida papel/teto; usuário não se concede acesso; sem DELETE físico |
| permission_definitions | Usuários autenticados | Nenhuma escrita cliente |
| user_permissions | Próprio usuário e admins do mesmo escopo | RPC verifica concedente, alvo, catálogo e grava auditoria |
| devices/device_establishments | Dono e admins apenas no escopo | Enrolamento/revogação por função; device não se aprova |
| audit_logs | Global/admin do escopo; acesso comum requer decisão | Inserção por função/serviço; sem UPDATE/DELETE cliente |
| Operacionais | Membership ativa + permissão específica + estab da linha | Recomenda-se DML via RPC transacional, sem escrita direta em movimento/saldo/saída/ajuste |
| stock_movements/stock_balances | Leitor autorizado do tenant | Sem escrita direta cliente |
| sync_operations/changes/cursors/conflicts/dependencies | Usuário + device autorizados, tenant correspondente | Push/pull/ack/resolução por RPC; cliente não define server_seq/outcome |
| legacy_import_batches/id_map | Ferramenta de migração/global admin | Somente role de migração isolada |
| backup_artifacts | Dono/admin autorizado no estab | Serviço registra artefato; cliente não escolhe object_key |

RLS precisa de política apropriada em cada tabela exposta e testes negativos entre os dois tenants. Escritas via funções de segurança também repetem validação. service_role só em serviço backend protegido, nunca em desktop, arquivo distribuído ou log.

## 9. Protocolo bidirecional

### Envelope e push

Operação local: operation_id UUID, tenant, device, actor derivado de Auth, operation_type, entity_type/id, schema_version, base_version, payload canônico, hash e dependências. Hora local é informativa; ordem autoritativa vem de server_seq. Não enviar SQL.

Desktop envia lote em ordem de dependências, sem removê-lo da fila. Servidor autentica, autoriza membership/permission/device, valida esquema, tamanho, versão e escopo. Por UUID: ausente → aplicar; mesmo UUID e mesmo hash → devolver recibo original; mesmo UUID com hash diferente → rejeitar e auditar. Aplicação, ledger, saldo, auditoria, feed e recibo são transacionais. Resposta parcial informa aceitas, já aplicadas, conflitos e erros permanentes. Cliente marca sincronizada somente com confirmação válida.

Falha de conexão preserva exatamente UUID e payload para reenvio. Conflito não volta à fila automática. Resolver cria operação nova com link ao original, usuário/dispositivo/motivo; o original e histórico permanecem.

### Pull e cursores

Cursor por (establishment, device, flow pull/push). Pull retorna somente server_seq maior que cursor, em ordem e lote limitado. Cliente valida escopo/schema e aplica sem gerar nova operação; persistir dados e cursor atomicamente ou garantir repetição idempotente. Resposta interrompida mantém cursor anterior. Mudança remota inclui tombstone e versão.

Se cursor expirou, servidor oferece snapshot controlado; cliente não apaga pendências locais. Versões N/N-1 são suportadas durante rollout; cliente que não entende payload não avança cursor. Dependências validam produto/cabeçalho antes de itens e não podem criar ciclos.

Cadastros usam base_version e conflito revisável; última gravação ganha não serve para movimentações. Sequência de estoque é serializada no servidor e insuficiência concorrente abre conflito.

## 10. Migração sem perda

1. Fazer cópias/snapshots aprovados de cada instalação e fingerprints; determinar instalações que são cópias concorrentes, sem assumir fonte única.
2. Provisionar estabelecimentos com UUID fixo e Auth; mapear usuários, preservar estado ativo/inativo e exigir convite/reset de senha.
3. Criar lote idempotente e legacy_id_map por origem/tabela/chave. Não mesclar produto de empresas distintas por código/nome.
4. Importar pais antes de filhos; remapear FKs por UUID. NF-e deduplica por establishment + access_key não vazia; colisões com conteúdo diferente vão para revisão.
5. Hotel: preservar dois cabeçalhos vazios de saidas sem inventar produto/quantidade. Restaurante também tem cabeçalho vazio. Se outra cópia revelar valores legados preenchidos, converter em linha somente após checar duplicidade e validade.
6. Preservar vínculos fornecedor/código e fatores; normalizar supplier_name após decisão. Preservar fila/conflitos em snapshot; não reaplicar payload SQL antigo cegamente, confirmar ou apagar operações pendentes sem decisão.
7. Validar FKs, contagens, entradas, saídas, ajustes, saldos por produto, conflito e RLS em staging; documentar discrepância antes/depois.
8. Após aprovação, migrar SQLite com UUID global/version e manter IDs locais em mapeamento. Ativar sync só depois do piloto e plano de rollback.

Na auditoria física anterior, Hotel tinha produtos, notas, itens, vínculos e operações na fila; Restaurante tinha um cabeçalho vazio e quase nenhum cadastro operacional. Contagens devem ser recalculadas de snapshots de migração, não embutidas como constante.

## 11. Backups R2

- R2 não recebe operações sincronizadas. Backup de SQLite usa snapshot consistente pela API de backup SQLite, cifra antes de transmitir; backup central usa backup/PITR Supabase contratado e export cifrado independente quando aprovado.
- Recomendar envelope AES-256-GCM ou padrão aprovado: DEK aleatória por arquivo, nonce/tag, format_version e hash SHA-256 do ciphertext. DEK protegida por KMS/secret manager; segredo/chave não fica no app, Postgres ou objeto sem envelope. Planejar recuperação e rotação.
- Prefixos UUID opacos por estabelecimento e backup, sem nome comercial/PII. Backup Hotel não inclui Restaurante. Banco de usuário global é escopo separado.
- Edge Function valida usuário/permission/device e emite URL assinada de curta duração e objeto único ou faz upload via serviço. URL é bearer temporário; limitar tamanho, expiração e key aleatória, não logar. Credenciais R2 só no servidor.
- backup_artifacts guarda hash, tamanho, escopo, formato, chave envelopada por referência, data e retenção; jamais dados operacionais ou chave em claro. R2 aplica lifecycle aprovado.
- Definir RPO/RTO, retenção e recuperação de chave. Testar restauração em staging, hash, decifragem e isolamento. R2 não substitui backup/PITR nativo PostgreSQL.

## 12. Ordem de implementação

1. Aprovar decisões abertas e inventário final das permissões.
2. Fechar domínio, escalas NUMERIC, nullable, estados e comandos de sincronização.
3. Revisar modelo, ameaça, RLS e testes negativos de isolamento.
4. Migrations Supabase versionadas em desenvolvimento, seeds fixos, constraints e funções.
5. Auth/provisionamento, memberships, permissões, devices, bloqueio, MFA e auditoria.
6. API de domínio e ledger transacional com idempotência.
7. Migration local versionada para UUIDs e fila de operações de domínio.
8. Push/pull, cursores, tombstones, dependências, recuperação e conflitos.
9. Piloto de migração em staging e ensaio de rollback.
10. Backups cifrados R2 e exercício de restauração.
11. Rollout gradual por estabelecimento/dispositivo com monitoramento e pausa/rollback.

## 13. Riscos

| Risco | Severidade | Mitigação |
|---|---|---|
| Saídas offline concorrentes consumirem o mesmo saldo | Crítica | Aprovar cota offline ou aceitar reconciliação/negativo; lock transacional quando online. |
| Vazamento entre estabelecimentos | Crítica | tenant em cada registro, FKs compostas, RLS + autorização API + testes negativos. |
| service_role em cliente | Crítica | Proibir secret no app; token de usuário e backend protegido. |
| Replay ou UUID com conteúdo alterado | Alta | Recibo por UUID/hash; rejeitar conteúdo divergente. |
| ID local ou FK remapeada incorretamente | Alta | Mapa por origem, importação topológica e validação. |
| Saidas legado/dupla representação | Alta | Preservar origem, não inventar item, deduplicar por chave e revisar snapshots. |
| Dispositivo revogado ainda offline | Alta | Tokens curtos, chave de device e bloqueio no próximo contato; documentar limite offline. |
| Ledger e documentos divergentes | Alta | Transação única, fonte única, unique por origem e reconciliação em staging. |
| Credencial local incompatível com Auth | Alta | Invite/reset; migração de credencial só via fluxo suportado e revisado. |
| Perda de chave de backup | Alta | Escrow/recuperação fora do R2 e teste real de restauração. |
| REAL arredondado para NUMERIC | Média/alta | Definir escala e verificar saldos antes/depois no staging. |
| Duplicidade de catálogos entre dispositivos | Média/alta | Revisão humana; não mesclar só por nome/código. |

## 14. Decisões para aprovação

1. Política de estoque offline: possível negativo provisório, cota por device/produto ou operação online obrigatória?
2. Quando saída vira posted? Aprovar draft/posted/voided e editar só draft?
3. Manter cabeçalhos vazios como legacy_empty? Existe backup antigo com produto/quantidade preenchidos?
4. Quem provisiona e recupera administrador global; MFA obrigatório?
5. Lista final de permission keys e teto que admin local pode delegar.
6. Aprovação manual de dispositivos, limite por usuário, chaves e duração máxima de sessão offline?
7. Usuários locais: convite/reset; o que fazer com usuários inativos; quem liga conta antiga ao Auth?
8. Quais instalações do mesmo estabelecimento são cópias concorrentes e quem resolve colisões?
9. Fornecedor vira cadastro/alias por tenant ou fica texto na tabela de vínculo?
10. Retenção de auditoria, NF-e, movimentos e tombstones; processo de exclusão de identidade?
11. RPO/RTO, retenção, escopo de chaves e responsáveis por restaurar R2?
12. Precisão oficial de quantidade, custo médio e arredondamento?
13. Quem lê auditoria operacional: admin local apenas ou usuário conforme permissão?

## 15. Escopo e limitações

Este é um desenho para aprovação, não SQL definitivo. Não foram criadas migrations, tabelas, funções, políticas RLS, serviços, usuários Supabase, objetos/bucket R2 ou alterações em SQLite. Não houve conexão com serviços externos. Campos, constraints, catálogo de permissões, regras de offline, estados de documentos, retenção e criptografia ainda precisam de revisão de negócio e segurança.

