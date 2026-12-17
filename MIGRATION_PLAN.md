# Proj-Estoque — Plano de Migração para PySide6

**Migração tecnológica concluída em 17/12/2026** — PySide6 é a única interface. A Fase 7 foi autorizada antes da entrada em uso operacional. As referências a convivência, bloqueio de escrita e homologação prévia descrevem etapas anteriores. Consulte [execução](README.md) e [consolidação](docs/migration/FASE_7.md).

## 1. Contexto inicial

O Proj-Estoque é uma aplicação desktop de gerenciamento de estoque,
originalmente desenvolvida em Python com Tkinter/ttk e SQLite.

O sistema possui funcionalidades relacionadas a:

- Gerenciamento de estoque de Hotel e Restaurante.
- Cadastro de produtos e fornecedores.
- Compras e entradas de mercadorias.
- Importação e processamento de NF-e.
- Saídas de estoque.
- Inventário e ajustes de estoque.
- Estornos de movimentações.
- Relatórios gerenciais.
- Relatórios de compras e saídas.
- Autenticação e gerenciamento de usuários.
- Controle de permissões.
- Operação local-first e offline.
- Infraestrutura de sincronização com Supabase e Cloudflare R2.

A interface atual apresenta limitações percebidas de fluidez,
responsividade, personalização, desempenho e manutenção.

A proposta é substituir Tkinter/ttk por PySide6, utilizando Qt Widgets,
preservando as funcionalidades, regras de negócio, dados e mecanismos
de segurança existentes.

A migração também deverá ser utilizada como oportunidade para melhorar
a organização arquitetural e eliminar gargalos de desempenho comprovados.

---

## 2. Objetivos

### 2.1. Objetivo principal

Migrar a camada de apresentação do Proj-Estoque para PySide6,
garantindo uma aplicação desktop moderna, eficiente, responsiva,
acessível e sustentável.

### 2.2. Objetivos específicos

- Melhorar a fluidez da navegação.
- Reduzir o tempo de carregamento das páginas.
- Evitar bloqueios da interface gráfica.
- Melhorar o desempenho de tabelas com grandes volumes de dados.
- Melhorar a responsividade dos componentes.
- Reduzir o acoplamento entre interface e regras de negócio.
- Padronizar os componentes gráficos.
- Facilitar a manutenção e expansão do sistema.
- Preservar a integridade dos dados.
- Preservar o funcionamento offline.
- Preservar a infraestrutura de sincronização existente.
- Melhorar a acessibilidade para usuários idosos.
- Garantir a continuidade operacional durante a migração.

A troca de framework não deverá ser tratada como uma simples
conversão de componentes gráficos.

---

## 3. Diretrizes obrigatórias

1. Não reescrever integralmente o sistema sem necessidade comprovada.
2. Preservar todas as funcionalidades existentes.
3. Preservar as regras de negócio e validações atuais.
4. Não modificar o esquema dos bancos de dados sem justificativa técnica.
5. Não utilizar bancos de produção durante o desenvolvimento.
6. Não excluir a implementação Tkinter antes da homologação.
7. Não comprometer os mecanismos de autenticação e autorização.
8. Não comprometer a sincronização local-first.
9. Não introduzir dependências desnecessárias.
10. Não realizar alterações fora do escopo da fase autorizada.
11. Não inventar funcionalidades ou pressupor comportamentos inexistentes.
12. Não ocultar erros utilizando tratamentos genéricos de exceção.
13. Não utilizar dados simulados como substitutos definitivos de
    funcionalidades reais.
14. Não alterar silenciosamente cálculos financeiros ou de estoque.
15. Não realizar commits, merges ou publicações sem autorização.
16. Não expor credenciais, tokens ou informações sensíveis em logs.
17. Não sobrescrever alterações locais não relacionadas à migração.
18. Manter compatibilidade com os dados existentes.

Priorizar soluções simples, eficientes e sustentáveis.

Evitar overengineering e abstrações que não tragam benefícios concretos.

---

## 4. Stack tecnológica proposta

| Camada | Tecnologia |
|---|---|
| Linguagem principal | Python |
| Framework gráfico | PySide6 |
| Componentes gráficos | Qt Widgets |
| Estilização | QSS e QPalette |
| Arquitetura de apresentação | MVVM seletivo |
| Janela principal | QMainWindow |
| Navegação | QStackedWidget |
| Tabelas | QTableView |
| Modelagem de tabelas | QAbstractTableModel |
| Filtros e ordenação | QSortFilterProxyModel |
| Concorrência | QThreadPool e QRunnable |
| Comunicação interna | Signals e Slots |
| Agendamento interno | QTimer |
| Banco de dados local | SQLite |
| Banco remoto | Supabase |
| Armazenamento remoto | Cloudflare R2 |
| Testes | Pytest e pytest-qt |
| Empacotamento | PyInstaller |
| Monitoramento | Logging e métricas de desempenho |

Validar previamente a compatibilidade do PySide6 com:

- Versão atual do Python.
- Sistema operacional de produção.
- Dependências existentes.
- Bibliotecas de processamento de NF-e.
- Bibliotecas de geração de relatórios.
- Bibliotecas de criptografia.
- Mecanismos de impressão.
- Infraestrutura de sincronização.
- Processo de empacotamento e distribuição.

Verificar também as obrigações de licenciamento das bibliotecas
utilizadas, especialmente PySide6 e Qt.

Caso alguma incompatibilidade seja identificada, documentar o problema
e apresentar alternativas antes de alterar a stack.

---

## 5. Arquitetura pretendida

Adotar um monólito modular, com separação clara de responsabilidades.

### 5.1. Presentation Layer

Responsável exclusivamente pela apresentação e interação com o usuário.

Responsabilidades:

- Views.
- Widgets.
- Dialogs.
- Navegação.
- Temas.
- Estados visuais.
- Modelos de apresentação de tabelas.
- Feedback visual.
- Eventos de interação.

Não deverá:

- Executar SQL diretamente.
- Controlar transações de banco de dados.
- Implementar regras de estoque.
- Executar operações demoradas na thread principal.
- Realizar chamadas diretas à infraestrutura remota.

### 5.2. ViewModels

Responsáveis pela comunicação entre apresentação e aplicação.

Responsabilidades:

- Gerenciar estados das páginas.
- Receber eventos da interface.
- Acionar serviços e casos de uso.
- Disponibilizar resultados para apresentação.
- Gerenciar estados de carregamento.
- Propagar erros de maneira controlada.
- Utilizar Signals e Slots quando necessário.

### 5.3. Application Layer

Responsável pela coordenação das operações do sistema.

Responsabilidades:

- Serviços de aplicação.
- Casos de uso.
- Coordenação de operações.
- Controle dos limites transacionais.
- Validação de permissões.
- Comunicação com interfaces de repositórios.

### 5.4. Domain Layer

Responsável pelas regras de negócio.

Responsabilidades:

- Entidades.
- Validações.
- Regras de estoque.
- Regras de movimentação.
- Cálculo de custo médio.
- Conversão de unidades.
- Regras de inventário.
- Exceções de domínio.

O domínio não deverá depender de Tkinter, PySide6, SQLite,
Supabase ou outros frameworks de infraestrutura.

### 5.5. Infrastructure Layer

Responsável pela implementação dos recursos externos.

Responsabilidades:

- SQLite.
- Repositórios.
- Persistência.
- Autenticação.
- Processamento de NF-e.
- Supabase.
- Cloudflare R2.
- Sincronização.
- Armazenamento.
- Serviços externos.

### 5.6. Direção das dependências

Presentation -> Application -> Domain

Infrastructure implementa os contratos necessários à aplicação
e ao domínio.

A composição das dependências deverá ocorrer em um ponto de entrada
centralizado.

Não permitir dependências circulares entre as camadas.

A arquitetura deverá ser aplicada pragmaticamente, respeitando
a estrutura atual do projeto e evitando reorganizações desnecessárias.

---

## 6. Estrutura de diretórios sugerida

```text
Proj-Estoque/
├── main.py
├── pyproject.toml
├── src/
│   ├── domain/
│   │   ├── entities/
│   │   ├── rules/
│   │   └── exceptions/
│   │
│   ├── application/
│   │   ├── services/
│   │   ├── use_cases/
│   │   └── interfaces/
│   │
│   ├── infrastructure/
│   │   ├── database/
│   │   ├── repositories/
│   │   ├── authentication/
│   │   ├── sync/
│   │   ├── storage/
│   │   └── nfe/
│   │
│   ├── presentation/
│   │   ├── views/
│   │   ├── viewmodels/
│   │   ├── widgets/
│   │   ├── dialogs/
│   │   ├── table_models/
│   │   ├── workers/
│   │   ├── navigation/
│   │   └── themes/
│   │
│   └── core/
│       ├── config/
│       ├── logging/
│       └── security/
│
├── resources/
│   ├── icons/
│   ├── fonts/
│   └── styles/
│
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── performance/
│   └── ui/
│
└── docs/
    └── migration/
```

Esta estrutura é uma referência arquitetural. Preservar os caminhos atuais inicialmente. Compartilhar telas por contexto, manter SQLite separado, impressão HTML e execução local-first. Não introduzir API REST adicional, servidor separado ou microsserviços sem justificativa técnica.

Antes de implementá-la, analisar a organização existente e determinar
quais módulos podem ser reaproveitados sem movimentação de arquivos.

Não criar diretórios, interfaces ou abstrações sem necessidade real.

---

## 7. Roadmap de migração

### Fase 0 — Auditoria técnica e diagnóstico

Status: concluída e aprovada em 15/12/2026. Ver [auditoria](docs/migration/AUDIT.md).

Nesta fase, não modificar o código-fonte existente.

#### Atividades

- [x] Inspecionar a estrutura completa do repositório.
- [x] Mapear os pontos de entrada da aplicação.
- [x] Identificar todos os módulos dependentes de Tkinter.
- [x] Identificar dependências de ttk.
- [x] Mapear componentes gráficos personalizados.
- [x] Mapear funcionalidades existentes.
- [x] Mapear regras de negócio acopladas à interface.
- [x] Mapear consultas SQL executadas pela interface.
- [x] Analisar o gerenciamento de conexões SQLite.
- [x] Analisar transações e mecanismos de concorrência.
- [x] Identificar operações bloqueantes.
- [x] Analisar criação e destruição de componentes gráficos.
- [x] Analisar o ciclo de vida das páginas.
- [x] Analisar carregamento e atualização de tabelas.
- [x] Identificar consultas redundantes.
- [x] Identificar possíveis vazamentos de memória.
- [x] Analisar processamento de NF-e.
- [x] Analisar geração e impressão de relatórios.
- [x] Analisar autenticação e permissões.
- [x] Analisar infraestrutura de sincronização.
- [x] Analisar cobertura de testes.
- [x] Identificar dependências reutilizáveis.
- [x] Validar compatibilidade tecnológica.
- [x] Identificar riscos de regressão.
- [x] Registrar métricas iniciais de desempenho.

#### Entregáveis

- Diagnóstico arquitetural.
- Inventário de funcionalidades.
- Inventário de arquivos afetados.
- Mapa de dependências.
- Relatório de gargalos de desempenho.
- Matriz de riscos.
- Relatório de compatibilidade.
- Proposta de desacoplamento.
- Estratégia de testes.
- Estratégia de migração incremental.
- Estratégia de backup e rollback.

Diferenciar problemas comprovados de hipóteses.

Quando possível, indicar o arquivo, a função, a classe e a linha
relacionados a cada problema identificado.

Não apresentar resultados de benchmarks que não tenham sido executados.

#### Critérios de aceitação

- Arquitetura atual compreendida.
- Funcionalidades existentes documentadas.
- Dependências gráficas identificadas.
- Riscos classificados.
- Estratégia de migração fundamentada.
- Nenhuma alteração funcional realizada.

#### Ponto de aprovação

Aprovação concedida exclusivamente para a Fase 1A.

---

### Fase 1A — Proteção, isolamento e caracterização

Etapa autorizada em 15/12/2026. Ver [acompanhamento](docs/migration/PROGRESS.md).

- [x] Conferir alterações locais e preservar a árvore de trabalho.
- [ ] Criar `refactor/pyside6-migration` (bloqueada por acesso somente leitura a .git).
- [x] Isolar fontes e dados sintéticos, bloquear rede e validar restauração dos três bancos e fila.
- [x] Caracterizar os fluxos e testar as versões operacionais do Gerencial.
- [x] Separar reproduções de defeitos das garantias de compatibilidade.
- [x] Medir a base Tkinter e registrar limitações.

Aguardar aprovação explícita para a Fase 1B. Nenhuma correção funcional está implícita.

### Fase 1B — Desacoplamento arquitetural

Execução concluída até 1B.8. Limites de escopo registrados em docs/migration/ARCHITECTURE.md. Seguir [roteiro e critérios](docs/migration/ROADMAP.md).

- [ ] Isolar inicialização, propriedade das conexões, agendamento e operações externas.
- [ ] Separar consultas SQL, regras e limites transacionais da interface.
- [x] Consolidar cálculos e Gerencial, mantendo equivalência entre estabelecimentos.
- [x] Extrair produtos, entradas, NF-e e saídas.
- [x] Extrair autenticação e coordenação da sincronização.
- [ ] Padronizar tratamento de erros e executar regressão a cada entrega.
- [x] Corrigir D01–D04 nos limites aprovados, com testes próprios.

#### Requisitos

A aplicação Tkinter deverá continuar funcionando durante esta fase.

O desacoplamento não deverá alterar o comportamento funcional
do sistema.

Não modificar o esquema do banco de dados sem autorização.

#### Critérios de aceitação

- Regras de negócio críticas independentes da interface.
- Serviços reutilizáveis pela futura aplicação PySide6.
- Testes de regressão aprovados.
- Aplicação Tkinter funcional.
- Nenhuma perda de dados.

---

### Fase 2 — Prova de conceito com PySide6

Executada em 17/12/2026 no laboratório sintético. Ver docs/migration/PROGRESS.md e BENCHMARKS.md.

Implementar uma aplicação experimental e isolada utilizando PySide6.

O módulo escolhido inicialmente será o Relatório Gerencial,
por possuir tabelas, filtros, valores monetários e requisitos
de responsividade relevantes para a avaliação.

#### Atividades

- [x] Instalar dependências em ambiente isolado.
- [x] Criar ponto de entrada experimental.
- [x] Implementar janela utilizando QMainWindow.
- [x] Implementar página de Relatório Gerencial.
- [x] Utilizar serviços reais reaproveitados do sistema.
- [x] Implementar QTableView.
- [x] Implementar QAbstractTableModel.
- [x] Implementar filtros e ordenação.
- [x] Implementar carregamento incremental.
- [x] Implementar processamento em segundo plano.
- [x] Implementar estados de carregamento e erro.
- [x] Testar redimensionamento da janela.
- [x] Comparar desempenho com Tkinter.
- [x] Validar equivalência dos resultados apresentados.

#### Cenários de teste

- 100 registros.
- 1.000 registros.
- 10.000 registros.
- Volume representativo da operação real.
- Redimensionamento contínuo da janela.
- Aplicação de filtros.
- Ordenação de colunas.
- Atualização dos dados.
- Consultas simultâneas.
- Navegação repetida.
- Operação sem conexão com a internet.

#### Critérios de aceitação

- Resultados equivalentes aos da implementação atual.
- Interface responsiva durante consultas.
- Ausência de bloqueios perceptíveis.
- Melhoria mensurável nos gargalos identificados.
- Nenhuma alteração nos bancos de produção.

Caso a prova de conceito não demonstre benefícios suficientes,
investigar as causas antes de prosseguir.

---

### Fase 3 — Fundação da nova interface

Executada em 17/12/2026 no laboratório sintético. Ver docs/migration/PROGRESS.md e BENCHMARKS.md.

#### Atividades

- [x] Implementar janela principal.
- [x] Implementar sidebar.
- [x] Implementar navegação com QStackedWidget.
- [x] Implementar gerenciamento do ciclo de vida das páginas.
- [x] Implementar carregamento sob demanda.
- [x] Implementar sistema centralizado de temas.
- [x] Criar componentes gráficos reutilizáveis.
- [ ] Padronizar campos e formulários. Base visual pronta, aplicação aos fluxos funcionais pendente.
- [x] Padronizar tabelas.
- [x] Padronizar botões.
- [ ] Padronizar diálogos. Base visual pronta, aplicação aos fluxos funcionais pendente.
- [ ] Padronizar notificações. Base visual pronta, aplicação aos fluxos funcionais pendente.
- [x] Implementar indicadores de carregamento.
- [x] Implementar gerenciamento de tarefas em segundo plano.
- [x] Implementar tratamento global de erros.
- [x] Implementar indicadores de conexão e sincronização.
- [x] Implementar gerenciamento de sessão.

#### Critérios de aceitação

- Navegação funcional.
- Componentes reutilizáveis.
- Identidade visual consistente.
- Layout responsivo.
- Interface independente das regras de negócio.
- Gerenciamento seguro das tarefas concorrentes.

---

### Fase 4 — Migração funcional

A migração preserva a identidade visual e os fluxos do Tkinter. Usar as janelas operacionais como referência de paleta, nomenclatura, hierarquia, disposição de filtros e ações, tabelas, formulários, navegação e identificação do estabelecimento. Centralizar QSS e componentes Qt. Adaptar apenas para legibilidade, acessibilidade, desempenho e responsividade. Conferir capturas com as mesmas bases sintéticas antes da homologação. Não antecipar telas de escrita.

Status em 17/12/2026 — 4.1 a 4.4 em homologação de leitura. [Capturas comparativas](docs/migration/COMPARATIVO_4.html). Escrita exige autorização.

Ordem revisada em 15/12/2026. Medir desempenho e testar acessibilidade em cada módulo. Migrar apenas funções confirmadas no [inventário](docs/migration/FEATURE_INVENTORY.md). Os demais itens são candidatos condicionais.
Desde a primeira escrita, preservar a fila local. A integração remota completa exige escopo próprio.

#### 4.1. Autenticação e contexto operacional

- [x] Login.
- [x] Logout.
- [x] Gerenciamento de sessão.
- [x] Seleção de estabelecimento.
- [x] Controle de permissões.

#### 4.2. Dashboard

- [x] Indicadores existentes.
- [x] Informações resumidas.
- [x] Atualização dos dados.
- [x] Estados de carregamento.

#### 4.3. Relatórios

- [x] Página de seleção de relatórios.
- [x] Relatório Gerencial.
- [x] Relatórios de Compras e Saídas.
- [x] Filtros por período.
- [x] Detalhamento por produto.
- [x] Geração do HTML existente.
- [x] Saída HTML para A4. Validar papel e driver na homologação.

#### 4.4. Consulta de produtos e estoque

- [x] Pesquisa, ordenação, paginação, unidade-base, vínculo com fator e valores.
- [x] Consulta e relatório da posição atual.
- [ ] Cadastro e edição de produtos, fornecedores, unidades e demais escritas em etapa posterior autorizada.

#### 4.5. Estoque

- [x] Consulta de estoque antecipada na 4.4.
- [ ] Estoque inicial.
- [ ] Ajustes de estoque.
- [ ] Inventário.
- [ ] Conversão de unidades.
- [ ] Validação de saldos.

#### 4.6. Compras e entradas

- [ ] Registro de compras.
- [ ] Importação de XML.
- [ ] Consulta de NF-e.
- [ ] Validação de duplicidade.
- [ ] Validação de destinatário.
- [ ] Vínculo entre produtos e fornecedores.
- [ ] Cálculo de custo médio.
- [ ] Gerenciamento de rascunhos.

#### 4.7. Saídas e estornos

- [ ] Registro de saídas.
- [ ] Classificação de movimentações.
- [ ] Validação de saldo disponível.
- [ ] Estornos.
- [ ] Controle de permissões.
- [ ] Histórico de movimentações.

#### 4.8. Administração

- [ ] Gerenciamento de usuários.
- [ ] Redefinição de senhas.
- [ ] Ativação e desativação de usuários.
- [ ] Controle de permissões.
- [ ] Configurações.
- [ ] Gerenciamento de dispositivos, quando implementado.

#### 4.9. Sincronização

- [ ] Indicadores de sincronização.
- [ ] Estado da fila local.
- [ ] Tratamento de falhas.
- [ ] Operação offline.
- [ ] Recuperação de conexão.
- [ ] Comunicação com serviços remotos existentes.

#### Procedimento obrigatório por módulo

1. Mapear o comportamento atual.
2. Identificar regras e dependências.
3. Criar ou atualizar testes de caracterização.
4. Implementar a nova interface.
5. Integrar aos serviços existentes.
6. Validar equivalência funcional.
7. Executar testes automatizados.
8. Avaliar desempenho.
9. Documentar alterações.
10. Submeter o módulo à aprovação.

Não considerar um módulo concluído apenas porque sua interface
foi implementada.

As funcionalidades listadas deverão ser confirmadas no repositório.

Não implementar funcionalidades ainda inexistentes como parte
da migração sem autorização específica.

---

### Fase 5 — Otimização de desempenho

Status: Pendente

#### Atividades

- [ ] Implementar carregamento sob demanda.
- [ ] Implementar carregamento incremental de registros.
- [ ] Revisar consultas SQL.
- [ ] Avaliar índices existentes.
- [ ] Identificar consultas redundantes.
- [ ] Otimizar atualização de tabelas.
- [ ] Otimizar navegação.
- [ ] Revisar gerenciamento de memória.
- [ ] Revisar gerenciamento de workers.
- [ ] Implementar debounce nos campos de pesquisa.
- [ ] Revisar geração de relatórios.
- [ ] Revisar processamento de XML.
- [ ] Revisar comunicação com serviços remotos.
- [ ] Executar benchmarks comparativos.
- [ ] Executar testes prolongados de utilização.

#### Diretrizes

Não realizar otimizações especulativas.

Toda otimização relevante deverá possuir justificativa técnica
e, quando possível, comparação de desempenho antes e depois.

---

### Fase 6 — Homologação e distribuição

Status: Preparação técnica realizada no laboratório. Homologação humana, escrita operacional e distribuição pendentes. Ver [roteiro da Fase 6](docs/migration/FASE_6.md).

#### Atividades

- [x] Executar todos os testes automatizados.
- [x] Executar testes de regressão.
- [ ] Validar integridade dos dados.
- [ ] Validar isolamento entre Hotel e Restaurante.
- [ ] Validar cálculos financeiros.
- [ ] Validar movimentações de estoque.
- [ ] Validar importação de NF-e.
- [ ] Validar permissões.
- [ ] Validar funcionamento offline.
- [ ] Validar sincronização.
- [ ] Validar recuperação após falhas.
- [ ] Validar encerramento seguro.
- [ ] Validar geração e impressão de relatórios.
- [ ] Gerar executável Windows.
- [ ] Avaliar tamanho do pacote de distribuição.
- [ ] Testar instalação em ambiente limpo.
- [ ] Testar atualização de instalações existentes.
- [ ] Validar funcionamento no hardware de produção.
- [ ] Documentar procedimento de rollback.
- [ ] Realizar homologação com usuários reais.

#### Critérios de aceitação

- Nenhuma regressão funcional crítica.
- Nenhuma perda ou corrupção de dados.
- Funcionamento offline preservado.
- Segurança preservada.
- Desempenho validado.
- Instalação e atualização funcionais.
- Procedimento de rollback validado.
- Aprovação explícita do responsável pelo projeto.

---

### Fase 7 — Desativação do Tkinter

Status: Consolidação técnica executada. Distribuição externa pendente.

A aprovação explícita da Fase 7 substituiu o requisito anterior de coexistência até a homologação humana.

#### Atividades

- [x] Criar ponto de recuperação da versão anterior.
- [x] Confirmar estabilidade da versão PySide6.
- [x] Remover pontos de entrada obsoletos.
- [x] Remover componentes Tkinter não utilizados.
- [x] Remover dependências obsoletas.
- [x] Revisar documentação.
- [x] Revisar processo de build.
- [x] Executar novamente todos os testes.
- [ ] Preparar release definitiva para distribuição externa.

Não excluir backups ou mecanismos de recuperação.

---

## 8. Diretrizes de desempenho

### 8.1. Thread principal

A thread principal deverá ser dedicada à interface gráfica.

Não executar diretamente nela:

- Consultas demoradas ao banco.
- Processamento de grandes arquivos XML.
- Chamadas HTTP.
- Sincronização.
- Geração de relatórios pesados.
- Uploads ou downloads.
- Operações intensivas de CPU.
- Operações demoradas de leitura ou escrita.

Utilizar QThreadPool, QRunnable ou mecanismos equivalentes
quando tecnicamente apropriado.

Para operações intensivas de CPU, avaliar processos separados
ou bibliotecas que liberem o GIL, quando necessário.

### 8.2. Segurança de threads

- Atualizar widgets somente na thread principal.
- Comunicar resultados por Signals e Slots.
- Não compartilhar conexões SQLite de maneira insegura.
- Criar conexões adequadas ao contexto de execução.
- Preservar os limites transacionais.
- Serializar operações de escrita quando necessário.
- Tratar concorrência e bloqueios do SQLite.
- Evitar transações excessivamente longas.
- Não encerrar a aplicação durante operações críticas
  sem tratamento apropriado.
- Implementar cancelamento cooperativo quando aplicável.
- Descartar resultados obsoletos de consultas assíncronas.

### 8.3. Tabelas

Priorizar:

- QTableView.
- QAbstractTableModel.
- QSortFilterProxyModel.
- Carregamento incremental.
- Paginação quando necessária.
- Atualizações granulares.
- Delegates para personalizações específicas.

Evitar:

- Widgets individuais em todas as células.
- Reconstrução integral da tabela a cada alteração.
- Consultas SQL dentro do método data() do modelo.
- Redimensionamento custoso de todas as linhas repetidamente.
- Formatação excessiva durante a renderização.
- Carregamento desnecessário de todos os registros.

Para grandes volumes, avaliar filtragem e ordenação diretamente
no banco de dados.

### 8.4. Navegação

- Instanciar páginas sob demanda.
- Reutilizar páginas quando apropriado.
- Invalidar caches quando os dados forem modificados.
- Liberar recursos de páginas não utilizadas.
- Evitar reconstruções desnecessárias.
- Evitar conexões duplicadas de Signals e Slots.
- Evitar workers duplicados.

### 8.5. Pesquisas e filtros

- Implementar debounce.
- Evitar consultas a cada tecla digitada.
- Cancelar ou ignorar consultas obsoletas.
- Preservar a responsividade.
- Utilizar consultas parametrizadas.
- Avaliar índices com base nos padrões reais de consulta.

---

## 9. Diretrizes de UI e UX

A aplicação deverá possuir uma identidade visual moderna,
profissional, consistente e acessível.

O público inclui usuários idosos, portanto a facilidade de utilização
deverá ter prioridade sobre efeitos puramente estéticos.

### 9.1. Layout

- Sidebar organizada.
- Possibilidade de recolhimento da sidebar.
- Área principal com aproveitamento integral do espaço.
- Layouts adaptáveis ao tamanho da janela.
- Espaçamentos consistentes.
- Hierarquia visual clara.
- Suporte a diferentes resoluções.
- Suporte adequado ao escalonamento de DPI.
- Evitar dimensões fixas desnecessárias.
- Evitar espaços vazios excessivos.

### 9.2. Tipografia e acessibilidade

- Fontes legíveis.
- Contraste adequado.
- Tamanhos de texto confortáveis.
- Áreas de interação suficientemente grandes.
- Estados de foco visíveis.
- Navegação por teclado.
- Mensagens claras e objetivas.
- Não depender exclusivamente de cores para transmitir informações.
- Respeitar configurações de acessibilidade do sistema operacional.

### 9.3. Tabelas

- Cabeçalhos alinhados às respectivas colunas.
- Colunas textuais alinhadas à esquerda.
- Valores monetários alinhados à direita.
- Quantidades numéricas alinhadas à direita.
- Diferenciação visual entre informações relevantes.
- Larguras proporcionais ao conteúdo.
- Aproveitamento da largura disponível.
- Rolagem quando necessária.
- Destaque de seleção claramente identificável.
- Formatação monetária brasileira.
- Formatação consistente de datas e quantidades.

### 9.4. Feedback visual

Implementar estados claros para:

- Carregamento.
- Operação concluída.
- Erro.
- Ausência de registros.
- Ausência de conexão.
- Sincronização pendente.
- Sincronização em andamento.
- Falha de sincronização.
- Acesso não autorizado.

Evitar diálogos modais desnecessários.

Operações críticas deverão possuir confirmação apropriada.

### 9.5. Estilização

Centralizar estilos e tokens visuais.

Padronizar:

- Paleta de cores.
- Tipografia.
- Espaçamentos.
- Bordas.
- Botões.
- Campos.
- Tabelas.
- Estados de interação.
- Indicadores de status.

Evitar:

- Animações excessivas.
- Sombras pesadas.
- Efeitos gráficos custosos.
- Estilos duplicados.
- Reaplicação integral de QSS sem necessidade.
- Personalizações que comprometam o desempenho.

---

## 10. Integridade dos dados

Preservar integralmente:

- Identificadores existentes.
- Relacionamentos.
- Histórico de movimentações.
- Saldos de estoque.
- Custos médios.
- Quantidades.
- Fatores de conversão.
- Unidades de medida.
- Vínculos com fornecedores.
- Registros de NF-e.
- Usuários.
- Permissões.
- Configurações.
- Filas de sincronização.
- Identificadores de dispositivos existentes.
- Registros de auditoria existentes.

Validar a equivalência entre a aplicação Tkinter e a aplicação
PySide6 utilizando bancos de teste equivalentes.

Comparar os resultados das mesmas operações em ambientes isolados.

Não permitir que as duas versões modifiquem simultaneamente
o mesmo banco de produção durante a migração.

Qualquer alteração de esquema deverá possuir:

- Justificativa técnica.
- Script de migração.
- Estratégia de backup.
- Testes.
- Estratégia de recuperação.
- Aprovação explícita.

---

## 11. Segurança e sincronização

A migração gráfica não deverá comprometer a arquitetura local-first.

Preservar os mecanismos existentes de:

- Operação offline.
- Persistência local.
- Fila de sincronização.
- Idempotência.
- Identificação de operações.
- Autenticação.
- Controle de permissões.
- Isolamento entre estabelecimentos.
- Tratamento de falhas.
- Recuperação de conexão.
- Armazenamento remoto.
- Auditoria.

A interface deverá representar corretamente o estado da sincronização,
sem assumir que uma operação foi sincronizada apenas porque foi
persistida localmente.

Não duplicar workers de sincronização durante a navegação.

Não iniciar sincronizações redundantes.

Não bloquear a interface durante indisponibilidade de serviços remotos.

Não alterar contratos de sincronização sem necessidade comprovada
e aprovação explícita.

Diferenciar funcionalidades implementadas, parcialmente implementadas
e apenas planejadas.

---

## 12. Estratégia de testes

### 12.1. Testes unitários

Validar:

- Regras de negócio.
- Cálculos.
- Conversões.
- Validações.
- Permissões.
- Tratamento de exceções.

### 12.2. Testes de integração

Validar:

- Repositórios.
- SQLite.
- Transações.
- Serviços.
- Importação de NF-e.
- Autenticação.
- Sincronização.
- Armazenamento.

### 12.3. Testes de interface

Utilizar pytest-qt quando apropriado.

Validar:

- Navegação.
- Formulários.
- Tabelas.
- Filtros.
- Diálogos.
- Estados de carregamento.
- Signals e Slots.
- Redimensionamento.
- Operações assíncronas.
- Tratamento de erros.

### 12.4. Testes de regressão

Comparar a implementação atual com a nova implementação.

Priorizar:

- Entradas de estoque.
- Saídas de estoque.
- Custo médio.
- Estornos.
- Conversões de unidades.
- Inventário.
- Validação de saldos.
- Duplicidade de NF-e.
- Controle de permissões.
- Relatórios.
- Sincronização.

### 12.5. Testes de recuperação

Validar:

- Perda de conexão.
- Encerramento inesperado.
- Falha de sincronização.
- Bloqueios do banco de dados.
- Falhas durante operações críticas.
- Restauração de backup.
- Retorno à versão anterior.

---

## 13. Métricas e benchmarks

Registrar métricas da aplicação atual antes da migração.

### Métricas obrigatórias

- Tempo de inicialização a frio.
- Tempo de inicialização a quente.
- Tempo de navegação entre páginas.
- Tempo de carregamento de tabelas.
- Tempo de aplicação de filtros.
- Tempo de ordenação.
- Tempo de execução de consultas.
- Consumo de memória RAM.
- Consumo de CPU.
- Latência da thread principal.
- Quantidade de consultas redundantes.
- Tempo de processamento de NF-e.
- Tempo de geração de relatórios.
- Tamanho do pacote de distribuição.
- Comportamento após utilização prolongada.

### Metas preliminares

| Métrica | Meta inicial |
|---|---|
| Inicialização a frio | Até 3 segundos |
| Navegação em páginas carregadas | Até 150 ms |
| Primeira exibição de tabela local | Até 500 ms |
| Volume de teste de tabelas | 10.000 registros |
| Bloqueios por sincronização | Zero |
| Regressões críticas | Zero |
| Perda ou corrupção de dados | Zero |

As metas deverão ser revisadas após a obtenção da baseline.

Não assumir que PySide6 consumirá menos memória que Tkinter.

Avaliar o equilíbrio entre fluidez, latência, consumo de recursos,
estabilidade e facilidade de manutenção.

### Metodologia

- Utilizar o mesmo hardware.
- Utilizar volumes de dados equivalentes.
- Utilizar condições de execução equivalentes.
- Diferenciar testes com cache e sem cache.
- Executar múltiplas repetições.
- Registrar mediana e percentil 95 quando aplicável.
- Registrar versão do Python e das dependências.
- Documentar limitações do ambiente de teste.

Apresentar resultados em formato comparativo.

| Métrica | Tkinter | PySide6 | Variação |
|---|---|---|---|
| Inicialização | A medir | A medir | A calcular |
| Navegação | A medir | A medir | A calcular |
| Carregamento de tabelas | A medir | A medir | A calcular |
| RAM | A medir | A medir | A calcular |
| CPU | A medir | A medir | A calcular |

Não inventar resultados.

---

## 14. Gerenciamento de riscos

| Risco | Impacto | Mitigação |
|---|---|---|
| Regressão nas regras de estoque | Crítico | Testes de caracterização |
| Corrupção de dados | Crítico | Backups e testes isolados |
| Falhas de concorrência | Alto | Gerenciamento seguro de threads |
| Falhas de sincronização | Crítico | Preservação dos contratos |
| Alteração de cálculos financeiros | Crítico | Testes de equivalência |
| Aumento excessivo de RAM | Médio | Benchmarks e profiling |
| Incompatibilidade de dependências | Alto | Prova de conceito |
| Perda de funcionalidades | Alto | Inventário funcional |
| Problemas de distribuição | Alto | Testes em ambiente limpo |
| Dificuldade de adaptação dos usuários | Médio | Homologação e acessibilidade |
| Refatoração excessiva | Alto | Escopo incremental |

Atualizar a matriz de riscos conforme novas evidências forem
identificadas.

---

## 15. Documentação da migração

Após autorização para criação de arquivos, manter a documentação em:

```text
docs/migration/
├── AUDIT.md
├── FEATURE_INVENTORY.md
├── ARCHITECTURE.md
├── ROADMAP.md
├── DECISIONS.md
├── RISKS.md
├── BENCHMARKS.md
├── TEST_REPORT.md
├── PROGRESS.md
└── ROLLBACK.md
```

### PROGRESS.md

Registrar:

- Fase atual.
- Tarefas concluídas.
- Tarefas pendentes.
- Arquivos alterados.
- Testes executados.
- Resultados dos testes.
- Problemas identificados.
- Bloqueios.
- Decisões tomadas.
- Próximas atividades.

### DECISIONS.md

Registrar decisões arquiteturais relevantes contendo:

- Contexto.
- Problema.
- Alternativas avaliadas.
- Decisão.
- Justificativa.
- Consequências.
- Riscos.
- Data.

Manter a documentação coerente com o estado real do projeto.

---

## 16. Definition of Done

Uma tarefa somente poderá ser considerada concluída quando:

- [ ] O código estiver funcional.
- [ ] O comportamento esperado estiver preservado.
- [ ] Os testes relevantes tiverem sido executados.
- [ ] Não houver regressões críticas conhecidas.
- [ ] Os erros forem tratados adequadamente.
- [ ] A integridade dos dados estiver preservada.
- [ ] Os requisitos de segurança estiverem preservados.
- [ ] Não houver bloqueios desnecessários da interface.
- [ ] A documentação estiver atualizada.
- [ ] As limitações conhecidas estiverem registradas.
- [ ] As alterações estiverem dentro do escopo autorizado.

Não declarar sucesso apenas porque o código foi escrito
ou porque a aplicação conseguiu inicializar.

---

## 17. Protocolo de execução do agente

Antes de executar qualquer fase:

1. Ler integralmente este documento.
2. Ler as instruções existentes em AGENTS.md, caso exista.
3. Inspecionar a estrutura atual do repositório.
4. Verificar o estado do Git.
5. Identificar a fase autorizada.
6. Apresentar o plano de execução.
7. Identificar riscos e dependências.
8. Executar somente as atividades autorizadas.

Durante a execução:

- Trabalhar incrementalmente.
- Preservar alterações locais do usuário.
- Evitar modificações não relacionadas.
- Executar testes relevantes.
- Registrar decisões.
- Informar incompatibilidades.
- Não ocultar falhas.
- Não inventar resultados.
- Não modificar dados de produção.
- Não realizar ações destrutivas sem autorização.

Ao finalizar cada fase, apresentar:

### Resumo da execução

- Objetivo da fase.
- Atividades realizadas.
- Arquivos criados.
- Arquivos modificados.
- Arquivos removidos.
- Decisões técnicas.
- Justificativas.
- Testes executados.
- Resultados obtidos.
- Métricas de desempenho.
- Problemas identificados.
- Limitações.
- Riscos remanescentes.
- Tarefas pendentes.
- Recomendações para a próxima fase.

Aguardar aprovação explícita antes de avançar para a próxima fase.

---

## 18. Instrução de execução inicial

> Registro histórico da instrução original, já cumprida. A autorização atual está na seção 7.

INICIAR EXCLUSIVAMENTE A FASE 0.

Neste momento:

- Não implementar PySide6.
- Não instalar novas dependências.
- Não remover Tkinter.
- Não reorganizar diretórios.
- Não alterar regras de negócio.
- Não alterar bancos de dados.
- Não modificar arquivos existentes.
- Não criar commits.
- Não iniciar outras fases.

Realizar uma auditoria técnica completa do repositório.

Utilizar evidências concretas do código-fonte para fundamentar
as conclusões.

Identificar explicitamente:

1. O que pode ser reaproveitado integralmente.
2. O que necessita de desacoplamento.
3. O que necessita de refatoração.
4. O que necessita de substituição.
5. O que representa risco para a migração.
6. Quais gargalos foram comprovados.
7. Quais gargalos ainda são hipóteses.
8. Quais funcionalidades estão efetivamente implementadas.
9. Quais funcionalidades estão parcialmente implementadas.
10. Quais informações não puderam ser validadas.

Caso não seja possível executar benchmarks no ambiente disponível,
documentar a limitação e apresentar um procedimento reproduzível
para execução posterior.

Apresentar o diagnóstico completo e propor ajustes neste plano
com base na arquitetura real do projeto.

Não avançar para a implementação sem aprovação explícita.

## Atualização de 17/12/2026 — escrita experimental e desempenho

As etapas 4.5 a 4.9 usam exclusivamente estoques e usuários sintéticos temporários. O modo local segue restrito à consulta. A Fase 5 mede o fluxo autenticado, o Gerencial e a navegação prolongada. Consultar [progresso](docs/migration/PROGRESS.md), [medições](docs/migration/BENCHMARKS.md) e [galeria](docs/migration/HOMOLOGACAO_5.html). A homologação visual, a habilitação de escrita real e a distribuição continuam pendentes de decisão humana. Manter Tkinter operacional.
