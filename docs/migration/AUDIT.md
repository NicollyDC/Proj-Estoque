# Proj-Estoque — Auditoria técnica de migração para PySide6

**Fase 0, 15/12/2026. Diagnóstico aprovado.** Registro consolidado do parecer, evidências, medições, decisões e limites. A seção final identifica a evolução posterior na 1A. Os caminhos e números de linha referem-se à árvore local auditada, incluindo arquivos ainda não rastreados.

## 1. Conclusão e escopo

Recomenda-se migrar gradualmente para Qt Widgets. O principal risco de uma troca direta é preservar trabalho síncrono caro e regras financeiras dispersas nos callbacks. A pesquisa de Produtos foi medida, há falhas de saldo e custo reproduzíveis, implementações duplicadas entre estabelecimentos, transporte de nuvem incompleto e serviços úteis para extração incremental. Nenhuma medição demonstra ainda que Qt consome menos RAM ou é mais rápido.

| Indicador inicial | Resultado |
|---|---|
| Referência | main, aef11ef495e1f61d16fb6188ad5845099812e9d6, 34 modificados e 21 entradas não rastreadas no status curto |
| Python | 73 arquivos, 25.151 linhas incluindo testes |
| Dependência direta | 41 módulos de aplicação Tkinter, 40 com referência ttk |
| Testes | 72 de 72 em 2,718 s no ensaio da Fase 0 |
| Instruções | Plano lido integralmente. Seis AGENTS.md pertenciam ao cache de dependências Supabase, nenhum próprio na raiz ou módulos |
| Escopo da auditoria | Leitura, análise estática e execução isolada com dados sintéticos. Sem alterações funcionais, commits, instalações ou chamadas operacionais |

Persistência e autenticação local têm boa base. Integridade transacional, preservação dos dados e sincronização exigem prioridade crítica. Acoplamento, custo de consulta, duplicação, acessibilidade, testes e distribuição têm prioridade alta. A avaliação é qualitativa, sem pontuação automatizada.

## 2. Estrutura, pontos de entrada e dependências

A raiz contém main.py, login.py, sessao.py, requisitos e dois specs. dados/ reúne caminhos, cálculos, persistência, serviços, sync, clientes e bancos distintos. estoque_hotel/ e estoque_restaurante/ combinam telas, configuração, XML, HTTP, utilitários e estado. ui/ reúne apresentação comum e administração. supabase/ contém SQL e funções. tests/ reúne a suíte. build/ e dist/ contêm saídas e versões anteriores, não constituem fonte oficial. [Mapa detalhado](ARCHITECTURE.md).

Em main.py, 6–14 importam sessão, autenticação, bancos e coordenadores. abrir_estoque (35) verifica acesso e delega a ui/janela_estoque.py. logout (51) encerra sessão e reabre login. criar_painel (70) seleciona cartões por acesso. fechar (109) chama shutdown_coordinators com quatro segundos e destrói root sem avaliar o retorno. Tk surge perto de 119, coordenadores em 126 via after_idle e mainloop em 220. Os main.py internos possuem fábricas de janela e adicionar_paginas. A janela compartilhada é a rota observada no painel.

dados/hotel/database.py e dados/restaurante/database.py resolvem DB, criam diretórios, conectam, ativam chaves estrangeiras, executam DDL, índices e migrações e instanciam tracker e serviço ao importar. dados/usuarios/database.py:62 chama criar_tabelas, inclusive atualização de administradores legados. Importar pode escrever antes da seleção e do login. tests/test_fluxos_ui_produtos.py:13–47 precisa interceptar conexões antes dos imports. Recomenda-se inicialização explícita de configuração, caminhos, migrações, sessão, serviços, UI e encerramento, sem efeitos colaterais de import.

## 3. Ciclo de vida

ui/atualizacao.py:5–84 contém AbasEstoque.select, montar_ao_exibir, adicionar_aba_sob_demanda, atualizar_ao_abrir_aba e reutilizar_tabela. Monta a página na primeira visita, consulta contexto, total_changes, PRAGMA data_version e transação aberta. estoque_hotel/main.py:134–159 adia Notas, Produtos, Saídas e Relatórios. Há trabalho já realizado de carregamento sob demanda.

ui/janela_estoque.py:25–112 usa Toplevel, restringe a troca durante diálogos, consulta dados do próximo estabelecimento, chama salvar, muda a sessão, limpa prévias, destrói as abas secundárias e as registra novamente. app_state.salvar limpa uma flag, enquanto a persistência efetiva ocorre nos módulos de banco. A reconstrução protege o contexto e custa tempo. Uma pilha Qt deverá usar páginas sob demanda, liberação seletiva, cancelamento cooperativo e rejeição de respostas da sessão anterior. Evitar manter todas as páginas dos dois bancos residentes.

## 4. Inventário gráfico completo

Compartilhados, com ação proposta:

| Arquivos | Ação |
|---|---|
| main.py, login.py, ui/usuarios.py | Extrair composição, autenticação e administração |
| ui/atualizacao.py, ui/janela_estoque.py, ui/sidebar.py | Aproveitar conceitos e substituir navegação |
| ui/dashboard.py, ui/relatorio_gerencial.py | Separar consultas, cálculos e HTML |
| ui/design_system.py, ui/layout_responsivo.py, ui/teclado.py | Preservar identidade, responsividade e operação por teclado |
| ui/botoes_figma.py, ui/cantos_figma.py, ui/tabelas_figma.py | Substituir desenho específico por componentes Qt |
| ui/cache_visual.py | Reavaliar necessidade. Único listado sem referência ttk |

Cada linha abaixo corresponde a um arquivo em cada uma das duas pastas estoque_hotel e estoque_restaurante.

| Caminho | Hotel, linhas | Restaurante, linhas |
|---|---:|---:|
| main.py | 159 | 131 |
| front.py | 583 | 847 |
| ui/components.py | 844 | 853 |
| ui/dashboard.py | 596 | 503 |
| ui/notas.py | 680 | 628 |
| ui/notas_detalhes.py | 406 | 406 |
| ui/produtos.py | 823 | 734 |
| ui/relatorios.py | 1349 | 1917 |
| ui/relatorio_gerencial.py | 882 | 882 |
| ui/saidas.py | 190 | 189 |
| ui/saida_detalhes.py | 325 | 340 |
| ui/sidebar.py | 358 | 289 |
| ui/theme.py | 354 | 354 |

Mapeamento futuro — Tk/Toplevel para QMainWindow/QDialog, Frame para QWidget/QFrame, Notebook para QStackedWidget, Treeview e paginação para QTableView e modelo incremental, variáveis para estado e sinais, after para QTimer, Canvas de botões para QPushButton, combos pesquisáveis para QComboBox/QCompleter, mensagens para feedback ou QMessageBox, rolagem para QScrollArea. Manter comportamento de foco, formulários dinâmicos e cabeçalhos. Não reproduzir captura visual sem necessidade medida.

## 5. Inventário funcional

O [inventário integral](FEATURE_INVENTORY.md) registra por área o que existe, o que está parcial e o que falta comprovar. Estão presentes usuários e sessão locais, seleção e troca, indicadores, produtos, estoque inicial e ajustes, destinação, preços, vínculos, compras manuais e por XML, saídas, consultas e relatórios HTML. A presença de código não certifica operação real.

Fornecedor e unidade aparecem como atributos, inventário como motivo, rascunhos como cabeçalhos potencialmente vazios. Exclusão física difere de estorno compensatório. Não presumir criptografia SQLite, aprovação e bloqueio remoto de dispositivos, telemetria, recuperação por chave, contagens múltiplas, sincronização bidirecional, exportação nativa ou backup automático em nuvem.

## 6. Desempenho e consultas

Windows 11 AMD64, Python 3.14.7, SQLite 3.50.4, requests 2.34.2 e PyInstaller 6.22.3. SQLite em memória, produtos com nomes embaralhados (semente 42), uma entrada de 10 a R$ 2 e uma saída de 2 por produto. Uma execução de aquecimento e 20 medidas por volume. Medianas em ms e P95 por posição 19 em 20. Funções reais do Gerencial do Hotel. Sem rede, impressão física, disco de produção ou pintura visível integral.

| Operação | 100 | 1.000 | 10.000 | P95 em 10.000 |
|---|---:|---:|---:|---:|
| ESTOQUE_SQL ordenada | 0,617 | 6,776 | 73,419 | 74,692 |
| obter_dados_relatorio | 1,230 | 13,771 | 162,801 | 180,448 |
| Filtro de nome 99 em memória | 0,020 | 0,208 | 2,696 | 3,007 |
| Ordenação por nome | 0,030 | 0,307 | 3,582 | 4,302 |
| HTML detalhado | 0,804 | 7,585 | 85,042 | 86,833 |

Em estoque_hotel/ui/produtos.py:75–100 prod_refresh consulta ESTOQUE_SQL ordenada, filtra código e nome com casefold em Python e só então pagina. trace_add em 755 chama a atualização a cada mudança. Medição na aba real oculta, 10 mil produtos, 20 linhas exibidas, alternância Prod/Produto, mediana 75,036 ms e P95 76,378 ms. Reutilização sem mudança 0,002/0,003 ms. A paginação poupa desenho, mas mantém o custo da consulta. Avaliar debounce 150–300 ms, snapshot por revisão, filtro no modelo ou SQL e worker quando necessário. Revisar também a busca de seleção de saída e a versão do Restaurante.

dados/estoque.py:171–197 contém 12 subconsultas escalares correlacionadas observadas com EXPLAIN QUERY PLAN. As expressões repetem somas para saldo positivo, custo e denominador. Existem índices por nota, produto, saída e ajuste. Comparar agregações prévias por produto com a estratégia atual em consulta individual e consolidada. Não criar índices ou alterar expressões sem equivalência.

estoque_hotel/ui/relatorio_gerencial.py:62–176 executa quatro consultas — saldo, compras ordenadas por data e IDs, fornecedores por união e ajustes com custo. Acumula todo o histórico em Python. Linhas 178–210 filtram e ordenam. Linhas 830–882 aplicam debounce de 180 ms ao nome e reutilizam dados. Gerencial é a primeira prova de conceito de leitura. Em ui/relatorios.py:484 e Restaurante:594, totais_por_periodo já agrega compras e saídas em duas consultas no intervalo. Preservar o ganho. Em Notas:240–244 a listagem usa contagem, soma e itens sem vínculo por nota. Em Saídas:29 há agregação por cabeçalho.

estoque_hotel/ui/dashboard.py:195–215 traz todos os produtos, ordena para selecionar os dez prioritários, soma valores e estados e consulta contagem de notas e duas listas recentes, depois limita atividades a cinco. Avaliar indicadores SQL versus reaproveitamento dos dados de produtos. Em Produtos:774 e 788, impressão e consulta de estoque também carregam o conjunto completo.

Leitura XML de 1.000 itens em memória por ler_xml_nfe_bytes teve mediana 2,623 ms e P95 2,657 ms. Em consulta_nfe.py:20–28 requests.post síncrono usa timeout 30, chamado em ui/notas.py:489 e Restaurante:454. Há risco de bloquear a interface, sem duração de rede medida. salvar_nota_importada:156–231 consulta vínculo a cada item, calcula quantidade e valor na unidade-base e confirma lote ou reverte. Para 500 itens são 500 buscas de vínculo. Separar rede, interpretação, validação, pré-carga de vínculos, confirmação, persistência e atualização. Não manter transação durante rede ou decisão humana.

## 7. Integridade de estoque e custo

1. ui/notas.py:327–347 agrega os itens de uma nota e verifica saldo antes da exclusão. ui/notas_detalhes.py:360–369 exclui item isolado via run sem proteção equivalente nos dois estabelecimentos. Entrada 10, saída 2, remoção da entrada resultou em −2 mesmo com foreign_key_check limpo. Centralizar avaliação para nota, item, quantidade, fator, revínculo, saída e ajuste.
2. ui/notas_detalhes.py:249–258 altera total e quantidade sem atualizar valor_unit. ESTOQUE_SQL prioriza valor unitário não zero. Na Fase 0 uma entrada 10 por R$ 20, saída 2 e alteração para R$ 50 mantiveram R$ 2 na consulta. Definir política para saídas anteriores antes de corrigir.
3. ui/saida_detalhes.py:210–288 obtém custo ao abrir, relê apenas saldo ao confirmar e calcula subtotal com custo anterior antes do INSERT separado. Pode haver mudança de saldo ou custo. Validar permissão, ler, calcular, gravar e enfileirar sob coordenação transacional.
4. dados/hotel/database.py:194–206 confirma cada run. ui/notas_detalhes.py:249–280 grava item e vínculo separadamente. Uma falha na segunda escrita pode deixar a primeira confirmada. O cadastro rápido:338–353 e estoque inicial em ui/produtos.py:484–515 já usam BEGIN IMMEDIATE, commit e rollback. A importação também confirma o lote como unidade.
5. Em ui/produtos.py:308–343, o ajuste relê saldo e pede revisão se mudou, mas a leitura e a inserção ainda devem ser avaliadas sob concorrência.

Distinguir custo médio de compras (soma dos valores computáveis dividida pela quantidade comprada) de custo do saldo (valor de entradas menos saídas valorizadas mais ajustes, dividido pelo saldo positivo). A consulta oficial utiliza total ou subtotal legado em casos sem valor unitário utilizável. Para saldo não positivo a consulta retorna zero, enquanto o Gerencial distingue valor indisponível, custo de referência e zero. Preservar último preço, preço de venda, valor financeiro, potencial de venda, lucro e margem, valores ausentes e saldos negativos. float/REAL, quatro casas no custo convertido e duas no subtotal fazem parte da caracterização. Mudança para Decimal exige decisão separada.

## 8. Persistência

dados/paths.py considera PROJ_ESTOQUE_DATA_DIR, LOCALAPPDATA/Proj-Estoque/dados no empacotado e dados/ no fonte. Há hotel/estoque.db, restaurante/estoque.db e usuarios/usuarios.db. Preservar caminhos, chaves, históricos, índices, vínculos, dispositivos existentes e fila. Chave não vazia de NF-e tem índice único parcial. Triggers protegem históricos de destinação e preço contra alteração e exclusão. ServicoProdutos.transacao usa transação própria ou savepoint. Consultas parametrizadas são frequentes.

Há conexões globais, controle de commit distribuído, exceções OperationalError ignoradas em migrações e fechamento incompleto. O banco de usuários abre conexões por chamada. O contexto SQLite sozinho não fecha a conexão. UDF proj_estoque_auditoria_ativa e proj_estoque_estabelecimento são registradas por conexão em dados/estoque.py e dados/servicos_produtos.py. Uma conexão de worker não as herda. Inicializar cada conexão corretamente, serializar escritas por banco, definir espera limitada e fechamento. Não desativar genericamente check_same_thread ou impor WAL sem ensaios de bloqueio e recuperação.

## 9. Duplicação e cobertura

O Gerencial compartilhado possui 899 linhas e as cópias operacionais 882 cada. A comparação AST das funções das duas cópias por estabelecimento foi equivalente. Na versão comum diferem obter_dados_relatorio, criar_conteudo_rolavel, criar_pagina_inicial_relatorios e criar_relatorio_gerencial. A extração de filtrar_dados_relatorio também difere. tests/test_relatorio_gerencial.py:11 importava a comum. ui/relatorios.py:25 no Hotel e :26 no Restaurante carregam as locais. As três coincidiram no cenário simples da Fase 0. Isso não provava equivalência geral. A 1A adicionou execução independente da matriz em ambas.

Também há duplicação em XML, consulta HTTP, formulários, produtos, notas, saídas, temas, painel, sidebar e configuração de banco. Consolidar por contexto apenas após demonstrar diferenças legítimas, preservando nome, CNPJ, permissões e banco de cada estabelecimento.

## 10. Autenticação e permissões

login.py:32,58–152 reúne PBKDF2 com 600 mil iterações, salt individual, validações, criação e autenticação locais. Primeiro administrador em 185. Tela e criptografia compartilham o módulo. ui/usuarios.py:154–178 filtra contexto, :191–432 controla administração, desativação, contagem de administradores, ativação e redefinição. sessao.py:32–75 distingue administrador geral, administrador local e operador. Permissões explícitas incluem usuarios.visualizar, criar, ativar, desativar, redefinir_senha, produtos.alterar_destinacao e produtos.alterar_preco_venda. Não inferir matriz completa para outras movimentações. Extrair serviços e repetir controles na aplicação. Preservar formato das senhas e medir derivação antes de movê-la.

## 11. Sincronização e nuvem

dados/sync.py (912 linhas) contém Tracker, operações pendentes, conflitos, resolução, retentativas, recuperação, lotes e Coordinator. A espera de 30 min é após silêncio. Lote padrão 100, espera inicial de 60 s até 1 h. after e after_cancel acoplam agendamento ao loop Tk. Thread de envio abre conexão separada. Registro por estabelecimento, caminho e root em 887. shutdown_coordinators:903 usa prazo total e devolve resultado. Preservar um coordenador por contexto sem duplicar na navegação.

record_sql:180 filtra DML e grava UUID, entidade, ação e payload com sql, parameters e result_id na mesma transação. configure_sync_transport:874 existe, sem chamada operacional encontrada. _start_attempt:671 recusa transporte ausente. dados/supabase/client.py:234 prepara operação tipada, hash e formato canônico. supabase/migrations/202611130002_inventory_sync.sql:146 aceita apenas stock.exit.create e stock.adjustment.set. Não há ponte completa. RLS, cadastro/revogação de dispositivos e tabelas remotas em migrações não comprovam implantação.

login.py:492–525 usa PROJ_ESTOQUE_TESTE_LOGIN_SUPABASE para teste de sign_in/sign_out. Há métodos HTTP R2, funções admin-create-user e arquivos-r2, resumo de notas e criar_backup_estoque em dados/supabase/arquivos.py:31. A cópia usa origem read-only, sqlite3.backup, quick_check, temporário e reserva sem sobrescrever. Nenhum bucket, token, serviço ou upload real foi validado. Reaproveitar a fila e separar somente agendamento antes de qualquer projeto de integração.

## 12. Memória e atualização

ui/cache_visual.py (273 linhas) captura no Windows, comprime PNG com um worker, limita a sete quadros e 4 MiB comprimidos, controla gerações, redimensionamento e encerramento em :259. Imagens decodificadas e recursos adicionais ficam fora desse limite. ui/produtos.py:648 usa globais pt, busca_produto, estado_vazio e paginador_produtos. Referências após destruição e vazamento são hipóteses. Medir sessões longas antes de concluir.

total_changes e data_version podem invalidar consultas por mudanças de metadados da fila. Não foi encontrado no Gerencial o mesmo callback explícito de retorno de Produtos e Saídas. Dashboard é carregado na abertura e na troca. Testar retorno após alterações. Proposta de invalidação — cadastro atualiza Produtos, painel e Gerencial. Entrada, saída e ajuste atualizam estoque, tela de origem, painel e relatórios. Preço afeta Produtos e Gerencial. Metadados afetam indicador. Troca invalida contexto e tarefas.

## 13. Impressão e acessibilidade

HTML, CSS, arquivos temporários e navegador implementam o fluxo A4, inclusive paisagem. Gerencial:385 e 474–479, dashboard:16 e 54–62, relatorios:904–950. Preservar filtros, títulos, moeda brasileira, agrupamentos, períodos sem movimento, detalhamento e distinção de custos desconhecidos. Rever retenção de temporários delete=False. Adiar WebEngine, QPrinter e prévia nativa.

ui/teclado.py (175 linhas) trata navegação, foco, formulários e atalhos. Preservar rolagem, confirmações, unidade-base e rótulos de estado. Metas preliminares de homologação — texto 11–12 pt ou maior, destaques 13–16 pt, linhas 36–44 px lógicos, botões 40–48, contraste comum 4,5:1, foco evidente, texto e ícone além da cor. Textos à esquerda, números e dinheiro à direita, cabeçalhos correspondentes e largura útil integral. Testar teclado, Narrador, alto contraste, DPI 100/125/150/200%, resoluções 1280×720, 1366×768, 1600×900 e 1920×1080 com usuários reais.

## 14. Compatibilidade e distribuição

PySide6, pytest e pytest-qt ausentes. A distribuição [PySide6 6.12.1](https://pypi.org/project/PySide6/6.12.1/) consultada na auditoria indicou Python 3.14 e Windows x86-64. Não há justificativa atual para downgrade. Compatibilidade prática de Qt, drivers, impressão e build ainda pendente. Preservar sqlite3, requests, ElementTree, hashlib, HTML, unittest e cliente REST existente. [Licenças Qt](https://doc.qt.io/qtforpython-6/licenses.html) incluem opções livres e comerciais e componentes de terceiros. Revisar módulos, versões, avisos e obrigações antes da distribuição. [PyInstaller com Qt](https://doc.qt.io/qtforpython-6/deployment/deployment-pyinstaller.html) requer atenção à mistura de versões globais e virtuais.

ProjEstoque.spec inclui o ícone. ControleEstoque.spec inclui a árvore dados, com risco de distribuir bancos. Definir build oficial com manifesto sem credenciais ou bancos. dist/Proj-Estoque existente ocupava 34.832.567 bytes, cerca de 33,22 MiB. Não houve novo build. O Git rastreia três bancos principais e duas bases em tests/visual_clone_1_x_dpmt. HEAD sozinho não contém as alterações locais.

## 15. Testes, metas e decisões

A suíte inicial tinha 5 testes de fluxos UI, 3 de caminhos, 16 do Gerencial, 20 de serviços, 8 de cliente, 17 de sync e 3 de formulários. Todos passaram sem medir cobertura de linhas. Lacunas incluíam NF-e integral, edição/exclusão, concorrência, administração, recuperação, impressão e duração prolongada. [Resultados e lacunas atuais](TEST_REPORT.md).

Metas provisórias — até 3 s a frio, 150 ms em páginas carregadas, 500 ms na primeira tabela, 50 ms para filtro em memória, preferir trabalho gráfico comum abaixo de 16 ms e evitar atrasos recorrentes acima de 100 ms. Zero bloqueios HTTP no loop, operações perdidas, divergências não aprovadas, mistura de contextos ou crescimento contínuo inexplicado. Não estipular redução de RAM antes de comparar. [Metodologia e limites da 1A](BENCHMARKS.md).

Preservar caminhos, funções puras, schema, identificadores, agregação de períodos, parser, autenticação, tracker, cliente, HTML, backup e testes. Desacoplar login, usuários, relatórios, notas, produtos, saídas, dashboard, utils e agendamento. Refatorar inicialização, transações, validações, exceções, duplicação e estado global. Substituir somente apresentação após homologação. Evitar ORM, API adicional, servidor HTTP, contêineres, Redis e abstrações sem necessidade. Worker para HTTP, consultas pesadas, XML e HTML volumosos. Modelo local para operações rápidas. Widgets somente na thread gráfica. Processos separados apenas após profiling de CPU.

## 16. Registro de encerramento e sequência

A Fase 0 não criou arquivos, não alterou fontes ou bancos e não instalou dependências. Permaneceram pendentes a baseline completa, uso prolongado, produção, nuvem e comparação Qt. A etapa seguinte foi subdividida em proteção e caracterização (1A) e desacoplamento (1B). As sete revisões aprovadas foram MVVM seletivo, caminhos atuais, compartilhamento por contexto, preservação inicial do SQL, concorrência seletiva, correções separadas e desempenho contínuo.

Integram o diagnóstico a [matriz R01–R22](RISKS.md), [decisões](DECISIONS.md), [recuperação](ROLLBACK.md), [roteiro](ROADMAP.md) e [acompanhamento](PROGRESS.md). Na 1A os antigos riscos de confirmação parcial e corrida foram demonstrados sob falhas controladas. A branch permaneceu bloqueada. Nenhum achado foi corrigido na aplicação.
