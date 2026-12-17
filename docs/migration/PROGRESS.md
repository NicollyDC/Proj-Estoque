# Acompanhamento da migração

**17/12/2026 • Fase 7 executada.** PySide6 é a interface exclusiva por autorização expressa. Execução local persistente por padrão, demonstração por --demo. [Estado vigente](FASE_7.md). Os registros anteriores, incluindo instruções de build e restrições do laboratório, são históricos.

---

**17/12/2026 — Fases 1B.7, 1B.8, 2 e 3 executadas. Fase 4 aguarda aprovação.**

## 1B.3 — Gerencial

Recuperação local na branch refactor/pyside6-migration com .recovery-1b/pre-1b3.zip e sha256-1b3.json. Conferir hashes e comparar apenas os fontes afetados antes de restaurá-los. Arquivos novos ficam fora da cópia. Preservar trabalho posterior e bancos existentes.

Foram alterados dashboard.py e relatorio_gerencial.py nas três árvores ui. Criados ui/gerencial_tk.py, dados/consulta_gerencial.py e o pacote relatorios. No laboratório, run.py, child.py e benchmark.py incorporam os ensaios direcionados, com novos equivalencia.py e sem_tk.py. Ver TEST_REPORT e BENCHMARKS.

## Histórico da 1B.1 e 1B.2

Branch refactor/pyside6-migration confirmada antes de editar, HEAD aef11ef495e1f61d16fb6188ad5845099812e9d6. Havia 78 arquivos rastreados, 34 modificados e 36 não rastreados enumerados individualmente. Nenhum commit, push ou arquivo preparado no índice. Cinco bancos preexistentes já rastreados, dois modificados antes da etapa. .env ignorado. Nenhum banco, token ou credencial adicionado ao Git.

Ponto de recuperação local .recovery-1b/pre-1b.zip, com manifesto sha256.json. A pasta contém .gitignore próprio com exclusão total. Arquivo íntegro e 107 hashes conferidos. Seleção por extensões de fontes, documentos, configuração de build e ícone, excluindo bancos, arquivos de ambiente e metadado da branch Supabase. Para recuperar, extrair em outro diretório privado, conferir hashes e comparar com a árvore atual. Não sobrescrever nem descartar mudanças posteriores. É cópia local de código no mesmo disco, não backup de produção.

Inicialização e encerramento explícitos, esquema comum, propriedade de conexões, transações e rollback testados. A infraestrutura permite futura adoção nos fluxos de negócio. Resultado em TEST_REPORT — 123 aprovações e quatro reproduções conhecidas em 127 casos. Nenhuma alteração em metodologia financeira, permissões, contrato remoto, identidade visual ou esquema. Ver ROADMAP para propostas financeiras e 1B.3.

### Arquivos da entrega 1B.1–2

- Criados dados/banco_estoque.py, dados/esquema_estoque.py, dados/recursos.py, dados/sqlite_local.py e tests/migration/lifecycle.py.
- Modificados main.py, dados/paths.py, dados/hotel/database.py, dados/restaurante/database.py, dados/usuarios/database.py, dados/servicos_produtos.py, dados/sync.py, ui/atualizacao.py e ui/janela_estoque.py.
- Em estoque_hotel e estoque_restaurante, atualizados front.py, main.py, ui/components.py, ui/notas_detalhes.py, ui/produtos.py, ui/relatorios.py e ui/saidas.py para resolver recursos e estilos na hora de uso. Sem alteração de cálculo ou consolidação do Gerencial.
- Adaptados tests/test_fluxos_ui_produtos.py, tests/migration/flows.py, tests/migration/run.py e tests/migration/benchmark.py ao início explícito.
- Atualizados ARCHITECTURE.md, DECISIONS.md, RISKS.md, TEST_REPORT.md, PROGRESS.md e ROADMAP.md. As referências a bloqueio da branch nas seções históricas e no plano inicial correspondem à 1A.

## Histórico da 1A

## Estado preservado

main em aef11ef495e1f61d16fb6188ad5845099812e9d6. Antes da 1A havia 34 arquivos rastreados modificados e 21 entradas não rastreadas no status curto, inclusive MIGRATION_PLAN.md. O Git respondeu cannot lock ref ao tentar git switch -c refactor/pyside6-migration. O perfil permite leitura de .git, sem escrita. Interrompida a operação de branch. Nenhum stash, reset, commit, merge ou push. Os documentos e testes permanecem locais e sem commit. A árvore atual ainda não possui um ponto completo de recuperação em Git.

Conferência dos 55 caminhos originais modificados ou não rastreados com SHA-256 dos arquivos não DB e carimbo de última escrita dos dois .db modificados. Só o plano mudou conforme autorizado. SHA-256 anterior do plano 07B4DFA0956F534BFFAD72ED8A84F67D5E4AFA6D1AE31F2E4A5B21773B192E65. A conferência de carimbo não é comparação binária. As medidas de proteção dos bancos estão em TEST_REPORT. Não houve leitura de conteúdo de produção pelo laboratório.

## Entregas

| Documento | Registro |
|---|---|
| [AUDIT.md](AUDIT.md) | Diagnóstico aprovado, localização das evidências e baseline inicial |
| [FEATURE_INVENTORY.md](FEATURE_INVENTORY.md) | Implementado, parcial e planejado |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Dependências atuais e destino |
| [DECISIONS.md](DECISIONS.md) | Decisões D01–D09 |
| [RISKS.md](RISKS.md) | Matriz R01–R22 |
| [BENCHMARKS.md](BENCHMARKS.md) | Medianas, P95, consumo e limitações |
| [TEST_REPORT.md](TEST_REPORT.md) | Isolamento, execução, 113 aprovações e quatro falhas esperadas |
| [ROLLBACK.md](ROLLBACK.md) | Cópias e restauração dos três bancos sintéticos e fila |
| [ROADMAP.md](ROADMAP.md) | Proposta 1B e decisões de negócio |

Novo arquivo de acompanhamento PROGRESS.md. Atualizado [MIGRATION_PLAN.md](../../MIGRATION_PLAN.md). Criados em tests/migration os arquivos run.py, child.py, benchmark.py, flows.py e defects.py. Sem arquivos operacionais modificados, dependências instaladas ou arquivos preexistentes excluídos.

## Execução agrupada — 15/12/2026

1B.3 aprovada. Cópia local pre-1b4.zip e manifesto .zip.json em .recovery-1b, verificados antes das edições.

1B.4 — 134 execuções, 130 aprovadas e quatro falhas esperadas. Caracterização por test_fluxos_ui_produtos, flows e auditoria. Cadastro com saldo inicial, conversão 2 × 6, custo 2,50, rollback de fila e histórico e rejeição de ajuste obsoleto verificados em ambas as bases. A suíte detectou e permitiu corrigir a falta do custo retornado ao atualizar a legenda Tk.

1B.5 — 136 execuções, 135 aprovadas. D01, D02 e D03 agora são regressões normais. Apenas D04 esperado. Caracterização por flows.test_nfe, cadastro rápido e defeitos reproduzidos na 1A. Conferidas ambas as bases, falha no vínculo, exclusão em cascata, troca de produto, custo histórico, duplicidade e consulta simulada. A validação do CNPJ também ocorre na fronteira de gravação.

1B.6 — 140 execuções aprovadas. Caracterização por test_exit, test_insufficient e D04. Revalidação sob bloqueio de escrita, reconfirmação e recusa fora da transação, exclusão e integridade da fila verificadas. D01–D04 agora são regressões normais no escopo aprovado. A revisão dos atalhos recuperou o vínculo com banco.q no relatório de saídas e a reexportação de ESTOQUE_SQL usada pelos consumidores da tela de produtos.

Alterados nas duas árvores estoque_* os módulos consulta_nfe.py, xml_import.py e ui/{produtos,notas,notas_detalhes,saidas,saida_detalhes}. Em dados, ampliado servicos_produtos.py e criados entradas.py, saidas.py, consulta_nfe.py e xml_import.py. Em tests/migration, alterados benchmark.py, child.py, run.py, flows.py, defects.py e sem_tk.py. Sem mudança de esquema, contrato de fila ou autorização.

## 17/12/2026 — 1B.7

1B.4–6 aprovadas. Recuperação em .recovery-1b/pre-1b7.zip com 122 arquivos e manifesto .zip.json verificado. 142 execuções aprovadas, sem falhas. Serviço local de usuários extraído. Sessao preservada. AgendaTk injeta temporizadores no coordenador por estabelecimento, caminho e rastreador. Sem transporte configurado a fila continua pendente.

## 17/12/2026 — 1B.8

144 execuções aprovadas. Importação de dados e relatorios com bibliotecas gráficas bloqueadas e inspeção de imports, além da regressão Tk, D01–D04, sessões e fila. Utilitários iguais centralizados em dados/utilitarios.py com consulta vinculada ao banco correto. Medições de acesso e movimentos concluídas. Critérios para iniciar a prova de conceito atendidos.

## 17/12/2026 — Fase 2

Critérios técnicos atendidos para avanço à Fase 3. 144 regressões e 9 ensaios de UI aprovados. P95 de início com mil produtos 947 ms, primeiras linhas 76 ms e retorno 30 ms para a maior carga no comparativo de apresentação. Carga completa de 10 mil produtos 783 ms P95. Memória superior em bases pequenas. Build local ProvaGerencial em pasta, 122.502.689 bytes, smoke de mil linhas com código 0, sem .db ou .env. Uso experimental, sem distribuição.

## 17/12/2026 — Fase 3

Fundação Qt implementada com página inicial e Gerencial, sessão fictícia, navegação, modelo, tokens de tema, temporizadores e tarefas canceláveis. Suíte final com 144 aprovações gerais e 21 Qt. Não usar a demonstração para autenticação real. Os testes de interface usam três escalas simuladas. Resta homologação em monitores físicos e com usuários.

### Execução no Windows

Na raiz, usar o ambiente local já preparado. Os comandos abaixo usam PowerShell.

```powershell
.\.venv\Scripts\python.exe -B -m qt_lab
.\.venv\Scripts\python.exe -B -m qt_lab --verificar
```

Na Fase 4, o primeiro inicia bases temporárias com o usuário **laboratorio** e a senha **somente-teste**. O segundo realiza o teste automático do login ao Gerencial e sai. O atalho --gerencial foi retirado. Ctrl+1 mostra o início, Ctrl+2 abre o Gerencial, Ctrl+F foca a busca. F5 atualiza produtos ou o Gerencial. Ctrl+P gera a prévia do Gerencial.

Para conferir o modo local em uma cópia autorizada, definir PROJ_ESTOQUE_DATA_DIR para a raiz que contém usuarios/usuarios.db, hotel/estoque.db e restaurante/estoque.db. Usar o primeiro comando com --local e credenciais da cópia. O modo local não inicializa tabelas nem cadastra o primeiro administrador. Sem a variável vale dados.paths.data_root. Voltar ao painel mantém a sessão. Sair encerra a sessão. Para retornar ao Tkinter, fechar o Qt e usar main.py. O executável da Fase 3 é histórico.

Para recriar em outra máquina Windows x64 com Python 3.14, usar um diretório de ambiente novo. As dependências Qt permanecem opcionais e separadas das operacionais.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-qt.txt
python -I -B tests/migration/run.py
.\.venv\Scripts\python.exe -I -B tests/migration/run.py qt
.\.venv\Scripts\python.exe -I -B tests/migration/run.py comparar
.\.venv\Scripts\python.exe -I -B tests/migration/run.py inicios
```

A suíte geral usa o Python original com requirements.txt. As três últimas usam o ambiente Qt. O build experimental usa requirements-qt-build.txt e PyInstaller 6.22.3 em modo onedir. Dependências de execução fixadas em 6.10.2 para PySide6, Essentials, Addons e shiboken6.

Referências de distribuição: [PyPI](https://pypi.org/project/PySide6/6.10.2/), [Qt e PyInstaller](https://doc.qt.io/qtforpython-6/deployment/deployment-pyinstaller.html), [obrigações Qt](https://www.qt.io/development/open-source-lgpl-obligations). Metadados da versão indicam LGPL-3.0-only, GPL-2.0-only ou GPL-3.0-only. Antes de distribuir, confirmar licenças dos módulos e terceiros, disponibilizar os textos e avisos aplicáveis e verificar condições de substituição das bibliotecas e acesso ao código correspondente. A execução local não é homologação de distribuição.

Build da fundação em .venv/qt-dist/EstoqueLaboratorio/EstoqueLaboratorio.exe, 213 arquivos, 122.514.056 bytes. O parâmetro --verificar carregou as 1.000 linhas e encerrou com código 0. Não foram encontrados .db ou .env no diretório de distribuição. Manter a pasta completa. Para reconstruir localmente, escolher um diretório de saída novo e usar a partir da raiz:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-qt-build.txt
.\.venv\Scripts\python.exe -I -B -m PyInstaller --onedir --windowed --name EstoqueLaboratorio --paths . --specpath .venv --workpath .venv/qt-work --distpath .venv/qt-dist qt_lab/__main__.py
```


### 17/12/2026 · 4.1

24/24 Qt (100%, 150%, 200%). Login local via serviço com conexão somente leitura, retorno ao painel, troca, logout e restrição de perfil. Laboratório padrão com credenciais sintéticas, --local para bases já inicializadas. Gestão de usuários limitada à consulta.


**4.2** · 24/24 Qt nas três escalas. Visão geral com consulta compartilhada, menu lateral, descarte de páginas e workers por contexto. Rotas de consulta habilitadas nas etapas seguintes.


**4.3** · 144/144 gerais e 27/27 Qt. Gerencial paginado, Compras e Saídas, fluxos e relatório de saídas com prévia HTML. Estoque reutiliza o gerador extraído em posicao.py. A descrição ausente nas compras sintéticas foi preenchida para conferir o detalhamento. Conferência em papel pendente.


**4.4** · 30/30 Qt. Produtos e estoque com filtro por nome/código, ordenação numérica, identificação dos fatores de vínculo, custo e relatório completo. Testes confirmam rejeição de UPDATE no leitor. Escrita permanece no Tkinter.

**Conferência final** · [Galeria offline com oito pares](COMPARATIVO_4.html). O ponto de recuperação local .recovery-1b/pre-4.zip contém 138 fontes e documentos, com manifesto SHA-256. Para recuperar, extrair em pasta separada e comparar os arquivos com o manifesto antes de restaurar seletivamente. Preservar o trabalho posterior, inclusive arquivos novos. Nenhum banco faz parte deste ponto de recuperação.


**Fechamento** · 144/144 gerais e 33/33 Qt (11 cenários em três escalas), --verificar com saída 0 e run.py validar_tk percorreu as oito telas originais após as extrações. [Medições](BENCHMARKS.md) e [escopo dos testes](TEST_REPORT.md). Aguardando homologação visual e nova autorização para escrita.

**4.5 · laboratório** — recuperação .recovery-1b/pre-45.zip (164 arquivos verificados). Cadastro, edição, remoção/inativação e ajuste via ServicoProdutos. 36/36 Qt após corrigir descarte de diálogos no teste que causou término nativo. Conferidos 2 × 12, custo-base 3, ajuste para 22 e fila nos dois contextos. --local continua sem capacidade de escrita.

**4.6** — 39/39 Qt. Notas, itens, XML, criação e vínculo, consulta assíncrona com transporte injetado. Por segurança o laboratório solicita um XML de resposta em vez de chamar o provedor. Em ambos os bancos foram testadas conversão 2 × 3 e duplicidade. Não há impressão específica de nota nas telas Tk atuais.

**4.7** — 42/42 Qt. Registro e edição do cabeçalho, inclusão e exclusão de itens, exclusão da saída e conferência de saída vazia. Testado bloqueio por saldo e reconfirmação D04 após término do worker nas duas bases. Sem estorno contábil.

**4.8** — 45/45 Qt. Administração sintética pelo serviço local com perfis, ativação, desativação e redefinição. Preservado o escopo do painel e da janela. Alteração da própria senha segue o mesmo controle administrativo do Tk, sem concessão de autosserviço ao operador.

**4.9** — 48/48 Qt. Indicador via SyncTracker em conexão somente leitura, detalhes de conflitos, contagem, falha e próxima tentativa. Evento antigo descartado pela identidade do worker. Transporte desativado, sem simular sucesso. Os testes de fila injetam falha local.

## Execução do laboratório temporário

Na raiz do projeto com o ambiente Qt instalado, executar `.venv\Scripts\python.exe -B -m qt_lab`. Entrar com `laboratorio` e senha de teste `somente-teste`. Escolher Hotel ou Restaurante. Usar apenas XML fictício. Para consulta por chave, selecionar a resposta XML correspondente. O indicador de fila abre os detalhes locais. Ao fechar a aplicação, o diretório temporário é descartado. Não usar a opção de consulta local neste roteiro.

[Galeria de revisão](HOMOLOGACAO_5.html) com 14 capturas. [Inventário por módulo](FEATURE_INVENTORY.md), [arquitetura](ARCHITECTURE.md), [medições](BENCHMARKS.md) e [checklist futuro](ROADMAP.md).

**5 • checkpoint técnico** — 195/195 execuções na regressão final. Gerencial com fornecedores em cursor e cache de páginas com invalidação após escrita. P95 de primeira pintura 112,3 ms e retorno carregado 42,0 ms com 10 mil produtos. Permanecem em acompanhamento o crescimento de memória e recargas completas após escrita. Fase 6 não iniciada. Aguardar autorização humana.

## 6 • preparação técnica em 17/12/2026

Branch refactor/pyside6-migration, recuperação .recovery-1b/pre-6.zip e manifesto de 188 arquivos. Alinhamento compartilhado nas grades Qt. 144 gerais e 57 Qt aprovados, 520 ciclos prolongados. Pacote Windows portátil de laboratório verificado em diretórios temporários com retorno à fundação Qt anterior. Sem alteração do Tkinter, regras financeiras, esquema ou permissões. [Roteiro e limites](FASE_6.md), [capturas](TABELAS_6.html) e [desempenho](BENCHMARKS.md). Aguardando homologação humana e autorização explícita antes de qualquer ativação operacional ou retirada do Tkinter.
