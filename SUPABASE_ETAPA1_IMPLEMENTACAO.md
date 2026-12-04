# Supabase — fundação da Etapa 1

**Estado:** implementação local preparada; ainda não aplicada nem validada em um PostgreSQL/Supabase executável. Nenhuma conexão remota foi feita e nenhum dado real foi enviado.

## Migrações e ambiente

- `supabase/migrations/202611130001_core_security.sql`: estabelecimentos fixos Hotel/Restaurante, perfil vinculado a `auth.users`, memberships, catálogo e concessões individuais, dispositivos, auditoria, funções de escopo, gerenciamento de memberships/permissões, bloqueio global e provisionamento único do administrador geral.
- `supabase/migrations/202611130002_inventory_sync.sql`: produtos, históricos de destinação/preço, notas/itens, vínculos fornecedor/produto, saídas/itens, ajustes, movimentos, saldos, fila central, dependências, conflitos, cursor e mapa de IDs legados.
- `supabase/config.toml`: configuração somente para o Supabase local, com cadastro público desativado e rotação de refresh token habilitada.
- `supabase/functions/admin-create-user/index.ts`: Edge Function autenticada para convite de usuário; segredo `service_role` só é lido pelo ambiente Supabase e nunca pelo cliente desktop.
- Não há `.env` nem segredo versionado. `.gitignore` exclui variáveis locais e o estado temporário da CLI.

## Modelo de acesso implementado

Os papéis são `global admin`, `establishment_admin` e `common_user`. O administrador de estabelecimento é limitado ao tenant de sua membership. Os dois estabelecimentos têm IDs fixos e independentes. Membership não cria grants automaticamente; as ações funcionais exigem linhas explícitas em `membership_permissions`. O grant global decorre exclusivamente do perfil provisionado. Clientes autenticados não recebem escrita direta nas tabelas de domínio; leitura é filtrada por policies RLS e escrita operacional passa pelas RPCs com validação de identidade, membership, permissão e dispositivo.

Catálogo incluído na migração:

| Chave | Ação correspondente no app |
|---|---|
| `dashboard.visualizar` | Painel do estabelecimento |
| `produtos.visualizar`, `produtos.criar`, `produtos.editar`, `produtos.excluir` | Consulta, cadastro, edição e exclusão de produto |
| `produtos.alterar_destinacao`, `produtos.alterar_preco_venda` | Mudanças auditáveis já presentes em `ServicoProdutos` |
| `notas.visualizar`, `notas.criar`, `notas.editar`, `notas.excluir` | Consulta, cadastro/importação, edição/vínculo e exclusão de notas |
| `saidas.visualizar`, `saidas.criar`, `saidas.editar`, `saidas.excluir` | Fluxo de saídas existente |
| `estoque.visualizar`, `estoque.ajustar` | Saldo, movimentações, estoque inicial e ajuste |
| `relatorios.visualizar`, `relatorios.imprimir` | Relatórios e impressão individual |
| `usuarios.visualizar`, `usuarios.criar`, `usuarios.ativar`, `usuarios.desativar`, `usuarios.redefinir_senha` | Operações da tela local de usuários |
| `permissoes.gerenciar` | Delegação de grants individuais no tenant |
| `dispositivos.visualizar`, `dispositivos.revogar` | Gestão de identidade/revogação de dispositivo |
| `sincronizacao.visualizar`, `conflitos.resolver` | Estado da fila e decisões de conflito |
| `auditoria.visualizar` | Consulta de auditoria e históricos sensíveis |
| `configuracoes.gerenciar` | Configurações específicas do estabelecimento |

As chaves são o catálogo para backend remoto; o app local ainda possui outro conjunto limitado em `sessao.py` e não foi migrado para consumi-las. O catálogo deriva dos módulos existentes e das capacidades aprovadas na arquitetura. Não se atribuem grants iniciais aos vínculos.

## RPCs nesta etapa

- `provision_first_global_admin(user_id)`: uso único, `service_role` somente, perfil Auth já existente; faz auditoria. Nenhuma chave `service_role` deve sair do ambiente administrativo seguro.
- `manage_membership(user_id, tenant, role, active)`: apenas administrador global ou administrador daquele tenant; role não admite global admin; registra auditoria.
- `set_membership_permission(...)`: administração do tenant, valida catálogo e não permite que administrador local conceda grant a si mesmo.
- `block_profile(...)`: bloqueio global somente pelo administrador global; bloqueio por estabelecimento é desativação da membership.
- `register_device(...)`: associa dispositivo ao usuário autenticado e estabelecimento autorizado.
- `revoke_device(...)`: exige a permissão `dispositivos.revogar`, desativa o vínculo do dispositivo naquele tenant e registra auditoria.
- `admin-create-user`: Edge Function verifica Auth, bloqueio, papel/tenant e grant `usuarios.criar`, convida a conta e cria a membership sem conceder permissões funcionais automaticamente. Convite Auth e gravação PostgreSQL não são transação distribuída; se a segunda etapa falhar, a conta convidada fica sem membership (sem acesso aos dados) e requer reparo administrativo.
- `apply_sync_operation(...)`: aceita nesta fundação `stock.exit.create` e `stock.adjustment.set`. Verifica UUID, hash canônico, dependências, sessão, membership, permissão e dispositivo. Serializa por UUID de operação e bloqueia saldo por produto. Saída insuficiente gera recibo/conflito persistido sem baixa; repetição do mesmo UUID/hash devolve o recibo armazenado. Payload divergente para o mesmo UUID é recusado.

A RPC de estoque não aceita SQL local. O protocolo local atual registra DML SQL em `sync_operations`; ele não é enviado por esse cliente. Saídas antigas da fila precisam ser convertidas/validadas para envelopes tipados, com resolução de IDs locais para UUID, antes de configurar transporte no aplicativo.

## Precisão e datas

Quantidades, custos e valores centrais usam `NUMERIC(20,6)`. A escala aceita para payloads de ajuste/saída é no máximo seis casas; valores devem ser quantizados antes de gerar a operação usando arredondamento decimal *half up* (empates para longe de zero), disponível em `quantize_stock_value`. A aplicação não muda os cálculos SQLite atuais nesta etapa; ensaios de equivalência com os dados legados ainda são necessários. Instantes são `timestamptz`; os clientes devem serializar em UTC.

## Cliente Python

`dados/supabase/client.py` é uma camada opcional independente do Tkinter, baseada em `requests` já presente em `requirements.txt`. Lê `SUPABASE_URL`, `SUPABASE_ANON_KEY` e `SUPABASE_TIMEOUT` do ambiente, exige HTTPS fora de localhost, faz login/refresh/logout via Supabase Auth e chama RPC com bearer token. Tokens ficam somente na memória do objeto. Erros de transporte, autorização, conflito e rejeição são tipos separados. O cliente se recusa a transformar ou enviar payload que contenha SQL. Não foi conectado à sessão de login ou ao `SyncCoordinator` por causa da fila SQL legada e da falta de provisionamento/UUIDs de entidade.

## O que ainda não está operacional

- Nenhum arquivo de migração foi aplicado ou validado em PostgreSQL. Docker Desktop 29.10.1, Supabase CLI 3.5.0, Deno 2.9.6 e WSL 3.0.5 estão instalados localmente; a CLI fica em `%LOCALAPPDATA%\\ProjEstoqueToolchain` e Deno no perfil do usuário. O Docker não inicia porque a Virtual Machine Platform está desativada. O usuário autorizou ativá-la, mas o Windows exige administrador; esta sessão não tem elevação.
- RLS, grants e RPCs ainda não passaram por execução ou testes de integração. Os testes locais de migração desta etapa são verificações estáticas de presença/configuração, não testes de isolamento de banco.
- `apply_sync_operation` cobre somente ajuste de quantidade e saída. Recebimento de NF/itens, produtos, histórico, estorno, resolução de conflito e pull/cursor precisam de RPCs e contratos adicionais.
- A Edge Function de convite foi criada, mas ainda não compilada nem testada no Supabase local. Deno já está disponível. O primeiro usuário administrador geral ainda precisa ser criado pelo processo administrativo seguro do Supabase e provisionado pela RPC de uso único. A autenticação remota ainda não substitui a tela de login local.
- A configuração local não altera a opção de signup de qualquer projeto Supabase remoto; a configuração equivalente precisa ser aplicada e verificada no projeto descartável quando houver ambiente autorizado.
- Dados históricos e operações pendentes dos bancos locais ainda não foram enviados ao remoto. As seis operações pendentes do Hotel que existiam antes da carga de inventário foram preservadas; a carga também gerou novas operações locais. Nenhum dado SQLite foi enviado ao Supabase.
- Revogação de usuário barra RLS/RPC via `profiles.blocked_at`, mas não encerra sessão Auth já emitida; o tratamento/expiração de sessão e bloqueio imediato precisa de validação na integração real.
- A criação de usuário/membership, convite por email, primeiro provisionamento global, rotação de credenciais e fluxo de recuperação ainda precisam de testes end-to-end.

## Próximo passo

Concluir o pré-requisito administrativo do Windows: executar `Enable-WindowsOptionalFeature -Online -FeatureName VirtualMachinePlatform -NoRestart` em PowerShell como administrador e reiniciar somente quando o usuário liberar o momento. Depois, validar o Docker, executar `supabase start`, aplicar as migrations apenas no banco local vazio e corrigir cada falha SQL. Em seguida, criar testes SQL de integração com dois tenants e usuários (isolamento, grants, escalada, idempotência, concorrência, conflito e rollback), validar a Edge Function administrativa para convite, e só depois adaptar um conversor tipado da fila local em uma instalação de teste sem abrir os bancos de produção. Não aplicar a produção sem autorização específica.
