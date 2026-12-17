# Decisões aprovadas em 15/12/2026

## 17/12/2026 — D20 a D22

- D20. O acesso local permanece em dados/usuarios/servico.py com PBKDF2-SHA256, salt aleatório de 16 bytes e 600.000 iterações. Preservada a matriz Sessao. O serviço verifica escopo e permissões mesmo quando chamado sem tela. A verificação do primeiro administrador e a proteção contra desativação do último administrador do escopo ocorrem na transação da escrita.
- D21. O coordenador depende de call_later_ms e cancel executados na thread proprietária. O adaptador Tk usa after e after_cancel. A chave do registro usa estabelecimento, caminho e identidade do rastreador para compartilhar a instância entre janelas do mesmo contexto. Transporte, UUID e tentativas preservados.
- D22. A prova Qt usa os mesmos filtros e a ordenação do serviço. Um proxy de ordenação independente poderia alterar a ordem dos ausentes e separar o resultado impresso das linhas visíveis. Por isso QTableView usa diretamente o QAbstractTableModel. Prévia e carga completa compartilham uma transação de leitura por worker. Totais e impressão somente após a carga completa. O navegador recebe HTML temporário apenas quando solicitado.

## D17–D19 — Escopo aprovado em 15/12/2026

- D17. Validar o saldo resultante da operação de entrada antes do commit, inclusive no produto antigo de um revínculo. O erro desfaz a escrita e a fila. A validação cobre o saldo atual.
- D18. Na edição sem consumo posterior, derivar custo pela função vigente de quatro casas sobre a quantidade em unidade-base. Para saídas do mesmo produto no dia ou depois da emissão, ou datas indeterminadas com saídas, manter o unitário anterior e o comportamento legado de edição do total. Não reescrever saídas. A associação por data é conservadora, sem lotes. A destinação da diferença financeira continua pendente de decisão.
- D19. A leitura definitiva de saldo e custo e a inserção da saída usam BEGIN IMMEDIATE no fluxo de tela. Na mudança de custo a exceção encerra a tentativa antes do diálogo. Aceitar inicia tentativa completa. Recusar não inclui item. Não repetir automaticamente um erro de bloqueio.

## D16 — Gerencial compartilhado

As duas telas operacionais diferiam nos módulos de tema e origem do CSS. Um componente Tk recebe o tema explicitamente. Mantivemos os pontos de importação e a apresentação distinta da tela comum. Os três caminhos usam as mesmas funções de cálculo e impressão. A consulta percorre o cursor de compras com apenas as colunas utilizadas. Os subtotais por destinação são reaproveitados na impressão.

## 1B.1 e 1B.2 — 15/12/2026

| ID | Decisão | Motivo e consequência |
|---|---|---|
| D10 | Composição por contexto e fechamento em ordem inversa | Evitar I/O ao importar. Um segundo início simultâneo é recusado e falhas parciais liberam recursos |
| D11 | Bancos físicos distintos com implementação de estoque comum | O DDL dos dois módulos era equivalente. As funções de auditoria continuam específicas à conexão e ao estabelecimento |
| D12 | Conexão nova por worker e curta para usuários | Preservar afinidade SQLite. Abrir worker sem executar migrações ou reiniciar estado de envio |
| D13 | Limite compartilhado para serviço e persistência | BEGIN IMMEDIATE reserva a escrita e savepoint não confirma o chamador. SQLite ocupado propaga erro após espera limitada, nenhuma repetição automática |
| D14 | Preservar callbacks manuais e contratos | Mudança progressiva. D01–D04 permanecem reproduzíveis e nenhuma metodologia financeira foi alterada |
| D15 | Recuperação local fora do índice | Branch ativa e árvore com alterações não commitadas. Cópia verificada por SHA-256 e ignorada pelo Git, sem bancos ou .env |

Diretrizes de negócio aprovadas para orientar entregas futuras — proteger saldo atual, avaliar histórico separadamente, centralizar valores derivados, preservar custos de saídas históricas, tratar item e vínculo como unidade e validar saldo/custo no momento da escrita. As propostas no ROADMAP não foram implementadas.

Contexto comum — o desktop cresceu, exige operação offline e atende dois estabelecimentos e usuários idosos. A Fase 0 foi aprovada e a autorização de execução alcança apenas testes, documentação e isolamento na 1A.

| ID | Decisão | Alternativa avaliada e motivo | Consequência verificável |
|---|---|---|---|
| D01 | Manter Python e SQLite local-first | Trocar banco ou introduzir ORM agora ampliaria a superfície de regressão | Preservar dados, caminhos, índices, triggers e contratos |
| D02 | Monólito modular com apresentação, aplicação, domínio e infraestrutura | Um servidor adicional, API REST ou microsserviços exigiriam operação e distribuição extras | Compor dependências no desktop. Exigir justificativa para qualquer servidor novo |
| D03 | Regras centralizadas e implementação comum por contexto | Duplicar interfaces perpetuaria divergências | Um fluxo por operação. Bancos físicos distintos e testes em ambos |
| D04 | Qt Widgets e MVVM seletivo | Classes obrigatórias para cada diálogo aumentariam manutenção | ViewModel para estado complexo. Modelos de tabela e sinais onde úteis |
| D05 | Tkinter funcional até homologação | Substituição integral dificultaria rollback | Entradas separadas, sem gravações concorrentes das duas versões no mesmo banco |
| D06 | Gerencial como primeira prova de conceito | Começar por escrita amplia risco financeiro | Comparar valores, filtros, disponibilidade, navegação e responsividade |
| D07 | Impressão HTML preservada | Reescrita com WebEngine ou impressão nativa exige nova homologação | Comparar HTML e impressão A4 em navegador |
| D08 | Medição contínua e correções separadas | Misturar evolução e correção dificulta identificar regressões | Casos conhecidos separados. Exigir decisões financeiras antes de corrigir |
| D09 | Preservar fila e desacoplar agendamento futuramente | Reescrever ou ativar integração incompleta altera contrato | Sem envio real nesta fase. Diferenciar confirmação local de remota |

A aprovação arquitetural não autoriza 1B, instalação de Qt, correções, criação de commits ou publicação.

## D23 — Identidade visual da Fase 4

A migração preserva a identidade visual e os fluxos do Tkinter. Usar as janelas operacionais como referência de paleta, nomenclatura, hierarquia, disposição de filtros e ações, tabelas, formulários, navegação e identificação do estabelecimento. Centralizar QSS e componentes Qt. Adaptar apenas para legibilidade, acessibilidade, desempenho e responsividade. Conferir capturas com as mesmas bases sintéticas antes da homologação. Não antecipar telas de escrita.

## 17/12/2026 • limites experimentais

A autorização para testar gravações se aplica a arquivos recém-criados em diretório temporário. O laboratório não usa uma flag que habilite comandos em bancos locais. O serviço de NF-e recebe uma função de transporte em worker. Para avaliação sem rede, a função lê uma resposta XML selecionada pelo usuário e o serviço confere a chave. O indicador não envia eventos ou marca sucesso.

Manter escolha explícita da destinação e iniciar a saída em uso e consumo, como no Tkinter. Invalidar resultados após gravação, preservar controles ociosos apenas na mesma sessão e estabelecimento. O agrupamento de fornecedores permanece na transformação compartilhada. Nenhuma mudança de índice, esquema ou metodologia de custo.
