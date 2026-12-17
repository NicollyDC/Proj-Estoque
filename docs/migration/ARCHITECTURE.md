# Arquitetura e limites

## Estado vigente • Fase 7

O monólito local usa main.py → apresentacao → dados e relatorios. A interface oficial em Qt Widgets reutiliza o mesmo Modelo, Tabela, QSS, formulários e workers. Nenhum módulo gráfico anterior é necessário. Ver [mapa atual](FASE_7.md).

A composição local resolve data_root, verifica caminhos independentes antes da abertura, inicializa os recursos via bancos_aplicacao e associa os dois coordenadores à AgendaQt sem transporte remoto. O fechamento encerra workers e coordenadores antes dos bancos. A classe BasesLocais valida os comandos por sessão e estabelecimento. Os comandos de estoque abrem conexões próprias, com auditoria e fila, fechadas em finally. Os comandos de usuário passam pelo escopo do serviço. As leituras de relatório continuam em conexões somente leitura. Não houve alteração de esquema ou custo.

Os registros abaixo são históricos.

---

## 17/12/2026 — serviços e laboratório Qt

login.py mantém formulários Tk e reexporta as funções de autenticação local. ui/usuarios.py usa dados/usuarios/servico.py. O núcleo permanece independente das duas interfaces. As permissões continuam em sessao.py. ui/sync_tk.py é o único adaptador de temporizadores Tk usado pelo coordenador. A AgendaQt tem a mesma interface, sem ativar transporte na demonstração.

O laboratório independente qt_lab usa uma Sessao própria de operador fictício, sem autenticação operacional. O módulo cenario cria duas bases temporárias e fornece URIs de leitura. Não utiliza caminhos de produção, login real ou fila operacional. Uma janela principal mantém início e Gerencial em QStackedWidget, cria o relatório sob demanda e reutiliza a página no retorno. Ao trocar de contexto encerra a tarefa e descarta a página anterior. A sessão termina no fechamento. A barra de estado identifica explicitamente o modo offline.

A Tarefa executa a consulta em QThread. Cada worker abre e fecha SQLite na própria thread. O cancelamento usa requestInterruption e o progress handler do SQLite. A janela aguarda a finalização antes de liberar o contexto. O modelo formata células sob demanda com o mesmo formatador do Tk. Os dados são filtrados em memória, na thread de interface. A impressão ainda gera o HTML em memória na interface e abre um arquivo temporário no navegador. Ações demoradas adicionais deverão ser medidas antes de ampliar o escopo.

## Movimentações após 1B.4–6

Cada interface usa o BancoEstoque do seu estabelecimento. dados/servicos_produtos.py recebe a sessão e usa o rastreador da própria conexão. dados/entradas.py e dados/saidas.py recebem o banco em cada chamada. As telas exibem formulários, avisos e confirmações. Os serviços usam dados/estoque.py para conversão e posição, sem Tk. Os módulos locais de XML e HTTP mantêm os nomes públicos e delegam a dados/xml_import.py e dados/consulta_nfe.py.

A confirmação de uma nota acontece fora do bloqueio. O serviço verifica destinatário e repete a checagem de duplicidade sob reserva de escrita. Cadastro e saldo inicial, alteração de item e vínculo, criação rápida e importação completa têm cada qual uma transação. As gravações passam pelo rastreador da conexão. A auditoria de preço e destinação continua no serviço de produtos. Não foi criada uma tabela de auditoria de movimentos.

A saída tem cabeçalho editável independente e itens gravados individualmente. A exclusão já existente de item ou saída recompõe o saldo. Não há edição direta de quantidade nem lançamento separado de estorno nas telas existentes. A remoção ao fechar uma saída vazia revalida a ausência de itens. O relatório de saídas continua com seu adaptador de consulta anterior.

## Gerencial após 1B.3

As telas fornecem a conexão do estabelecimento e seu nome. Os adaptadores do Hotel e Restaurante vinculam o tema local a ui/gerencial_tk.py. A tela comum conserva seus controles e agrupamento visual próprios. A apresentação abre o navegador e gerencia a paginação.

relatorios/gerencial.py usa dados/consulta_gerencial.py para ler o SQLite, processa custos, filtros, ordenação e indicadores. A conexão pertence ao chamador. Nenhum cache global de linhas ou troca automática de base. relatorios/impressao.py produz HTML usando estilo.py, também consumido pelos dashboards. O serviço não abre janelas nem arquivos de impressão.

## Estado efetivo após 1B.1 e 1B.2 — 15/12/2026

Antes, main.py construía Tk ao importar e os três módulos database criavam pastas e tabelas. Os módulos front e components disparavam estilos sem janela explícita. Agora main.main é o ponto de entrada, protegido por __main__. dados.recursos.bancos_aplicacao resolve data_root uma vez, inicializa usuários e abre Hotel e Restaurante com ExitStack. Falhas na abertura liberam os recursos já adquiridos. O Tk surge dentro do escopo, os callbacks ficam em iniciar_interface e os estilos são preparados com a raiz existente. A saída do loop encerra coordenadores (prazo compartilhado de 4 s, aviso se excedido), sessão, janela restante e bancos. Não há novo transporte remoto.

| Responsabilidade | Local e duração |
|---|---|
| Caminhos | dados/paths.py mantém override, LOCALAPPDATA e fonte. Resolução na inicialização |
| Conexão | dados/sqlite_local.py ativa e verifica foreign_keys, sqlite3.Row e timeout. Mantém afinidade de thread |
| Esquema | dados/esquema_estoque.py concentra o DDL vigente. Verifica colunas legadas antes de ALTER. SyncTracker inicializa tabelas da fila só na abertura principal |
| Usuários | dados/usuarios/database.py inicialização explícita e closing por consulta ou escrita, inclusive falha |
| Estoque | BancoEstoque por estabelecimento. Uma conexão principal por banco durante a sessão do processo e uma por escopo independente em cada worker |
| Auditoria | ServicoProdutos vincula funções SQLite, contexto e histórico à conexão. Worker recebe sessão explicitamente e não recupera envio em andamento |
| Transação | BEGIN IMMEDIATE se livre, SAVEPOINT se aninhada. Confirma no sucesso e desfaz na exceção, inclusive falha de commit. run participa do escopo existente. execute/commit/rollback manuais permanecem para lotes legados |
| Concorrência | SQLite arbitra escritores por arquivo. Espera padrão 5 s, configurável para workers. Propaga SQLITE_BUSY sem reexecutar. Sem WAL, pool ou check_same_thread=False |

Os módulos dados/hotel/database.py e dados/restaurante/database.py mantêm instâncias estáveis inicialmente fechadas e aliases das funções usadas pelo Tk. Os decoradores resolvem a conexão apenas na atualização. Essas referências compartilhadas são uma transição. Não compartilhar uma conexão principal com outra thread. Consumir resultados antes do fechamento, aguardar os workers antes de encerrar a aplicação e preservar o estabelecimento e a sessão do trabalho. As conexões independentes possuem tracker próprio e não notificam automaticamente listeners do principal. A conexão do worker de sincronização só altera metadados da fila e usa seu timeout existente.

Escritas gerenciadas e evento de fila usam a mesma conexão. Métodos autônomos de sincronização recusam uma transação local já aberta para não confirmar um lote alheio. A confirmação entre diferentes operações da UI ainda depende de adoção futura do escopo comum. Os callbacks legados continuam contendo SQL e regras. Nenhuma tela ou relatório foi consolidado. O diagrama a seguir registra o fluxo original.

## Fluxo observado

```mermaid
flowchart TD
  Main[main.py] --> Login[login.py]
  Login --> Users[SQLite de usuários]
  Main --> Panel[Painel e sessão]
  Panel --> Shell[ui/janela_estoque.py]
  Shell --> Hotel[estoque_hotel]
  Shell --> Restaurante[estoque_restaurante]
  Hotel --> H[SQLite Hotel]
  Restaurante --> R[SQLite Restaurante]
  Hotel --> Rules[dados/estoque e servicos_produtos]
  Restaurante --> Rules
  H --> Tracker[SyncTracker por conexão]
  R --> Tracker
  Tracker --> Coord[SyncCoordinator]
  Coord -.-> Transport[Transporte pendente]
```

As setas representam o fluxo lógico. As telas importam também os módulos de conexão diretamente. A fila pertence a cada banco. Não há fila física compartilhada. A janela usa dashboard e sidebar do Hotel para os dois contextos.

## Destino aprovado para fases futuras

```mermaid
flowchart TD
  TK[Tkinter durante a transição] --> A[Serviços de aplicação]
  Qt[Qt Widgets] --> VM[Modelos de apresentação]
  VM --> A
  A --> D[Regras puras]
  A --> P[Portas necessárias]
  Infra[Adaptadores SQLite, NF-e, HTML e sync] --> P
  Infra --> H[Hotel]
  Infra --> R[Restaurante]
  Infra --> U[Usuários]
```

Composição explícita no início do processo. O contexto carrega identidade e revisão da sessão, estabelecimento, nome, CNPJ, caminhos e serviços correspondentes. Descartar respostas obsoletas. Domínio sem Tk, Qt, SQL ou HTTP. Separar inicialização do esquema da abertura de conexões. Uma conexão por contexto de execução, escritas coordenadas por estabelecimento e transações curtas. Nunca manter escrita durante rede, confirmação modal ou espera de outra tarefa. Preservar funções de auditoria e salvamento atômico de operação e fila.

O Gerencial deve receber dados de leitura reutilizáveis. Não consultar SQLite durante a pintura das células. Usar ordenação numérica com indisponíveis ao final e filtros equivalentes aos atuais. Avaliar SQL para volume alto. A nova apresentação poderá utilizar QMainWindow, QStackedWidget, QTableView, QAbstractTableModel, proxies, delegates e QTimer. Nenhum deles integra a Fase 1A.

## Fase 4 · consultas locais no Qt

- qt_lab/__main__.py escolhe laboratório temporário ou bases já inicializadas. acesso.py usa dados/usuarios/servico.py, Sessao e leitura independente para autenticação. Somente os campos de identidade voltam ao loop Qt.
- janela.py monta páginas por demanda. A troca verifica o acesso, interrompe as tarefas e descarta as páginas do contexto anterior. A seleção usa a mesma política de sessão do Tkinter. A listagem de usuários é somente leitura e passa pelo escopo do serviço.
- consulta.py executa cada consulta em uma conexão própria com mode=ro, query_only, BEGIN e fechamento ao final. painel.py, produtos.py, relatorios.py e gerencial.py usam modelos e paginação de tabelas.py. tema.py concentra estilos, cores, cartões e foco.
- relatorios/painel.py atende à visão geral usada pela janela Tk compartilhada e pelo Qt. relatorios/movimentos.py e posicao.py concentram períodos, consultas e HTML usados pelos adaptadores dashboard.py e relatorios.py dos dois estabelecimentos. dados/servicos_produtos.py fornece a listagem e os fatores por fornecedor. Não existe um fator global por produto.
- As prévias HTML grandes (mais de 250 mil caracteres) seguem diretamente para o navegador para evitar a diagramação síncrona no QTextBrowser. O navegador processa o CSS A4. Os filtros do Gerencial limitam o relatório, a página visível não limita os totais. A posição de estoque inclui o cadastro completo como no Tkinter.

## Escrita no laboratório Qt • 4.5–5

- `qt_lab.__main__.ambiente(False)` cria estoques temporários e usuários de teste em `operacoes.sinteticas`. A inicialização da fila ocorre depois da carga sintética. O modo de consulta local recebe somente caminhos e não dispõe de `BasesTeste.executar`.
- `formulario` controla o diálogo modal, bloqueia reenvio e aguarda o worker antes de aceitar novas ações. `movimento` reúne listas e itens. `cadastro`, `notas`, `saidas` e `usuarios` encaminham comandos aos serviços existentes. Cada operação de estoque valida sessão e destino, abre BancoEstoque na thread, preserva contexto de auditoria e fecha em finally. Usuários usam o escopo do serviço local. Uma confirmação de custo abre outra tentativa, sempre fora da transação anterior.
- `fila` consulta SyncTracker sem inicializar esquema. Mudança de estabelecimento encerra as tarefas e descarta páginas. Uma gravação atualiza a tela corrente e a fila. Listas ociosas e Gerencial preservam controles, descartam linhas e recarregam sob demanda. Páginas com consultas em andamento podem ser recriadas. O painel temporário é atualizado após alteração e o local continua consultando a cada retorno.
- O Gerencial recebe fornecedores por cursor, consumido dentro do ciclo de vida da conexão. O conjunto já criado na transformação remove duplicatas. O Tkinter usa o mesmo serviço.

## Alinhamento e empacotamento • 6

`qt_lab/tabelas.py` fornece Qt.AlignCenter nos papéis TextAlignmentRole de data e headerData. Tabela define o mesmo padrão nos dois cabeçalhos. O alinhamento independe de tipo, página, ordenação e formato monetário. Indicadores textuais fazem parte do conteúdo da célula. A listagem de usuários em consulta usa grade e Modelo em vez de QTableWidget. Não há botões ou widgets de célula que exijam delegate próprio nas grades existentes. A fila usa um indicador e diálogo, sem grade independente. Textos maiores que a largura continuam disponíveis por tooltip e papel acessível. HTML impresso preserva o estilo original.

O executável congelado recusa argumentos diferentes de --verificar, cria senha aleatória por sessão do processo e mostra as credenciais sintéticas na abertura interativa. O ambiente de desenvolvimento mantém comandos e conta de laboratório anteriores. O pacote não oferece o modo de consulta de bancos existentes.
