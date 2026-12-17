# Testes isolados — Fase 1A, 15/12/2026

## Fase 7 • regressão após remoção

145 testes gerais e 60 execuções Qt (20 em cada escala de 100%, 150% e 200%), zero falhas na execução final. Os contratos de relatório executam também com arquivos SQLite descartáveis parametrizados por estabelecimento. Os casos originais de saldo, custo, falha de vínculo e concorrência agora chamam os serviços. A interface Qt cobre inclusive a recusa de reconfirmação. Asserções de abas, formulário, cancelamento, roda do mouse, atalhos, administração inicial, troca e encerramento foram adaptadas. Uma falha nativa ao conectar um mock como slot de teste foi resolvida com função de registro real. A prova de atualização do dashboard passou a disparar a invalidação da tela de Produtos como no fluxo real.

Novas verificações de importação legada e persistência cobrem primeiro acesso, reabertura, fila e hashes dos três arquivos antes e depois da demonstração. Não foram usados bancos operacionais. O pacote validado tem 209 arquivos e 522 módulos no arquivo Python. Sem Tcl/Tk, PIL, código de testes ou cliente Supabase nesse arquivo. O verificador rejeita bancos, extensões não permitidas, certificados não previstos e marcadores conhecidos de segredos. Reexecução bem-sucedida com --retestar após corrigir referências ao nome do executável anterior no verificador.

---

## 17/12/2026 — Fase 3

144 execuções da suíte isolada e 21 execuções Qt aprovadas. Sete testes em três escalas cobrem atalho de teclado após exposição da janela, navegação repetida, sessão restrita, reabertura na troca de estabelecimento, fechamento durante leitura, consultas simultâneas, integridade SQLite, agenda com cancelamento, seleção de versão HTML, equivalência, estados e layout. Nenhuma dessas verificações autoriza uso de dados reais.

## 17/12/2026 — regressão e prova de conceito

1B.7 passou em 142 execuções. Em 1B.8 e após a prova do Gerencial, 144 aprovações em cada execução da suíte isolada. As quatro regressões D01–D04 continuam normais. Os testes adicionais cobrem autenticação, administração, sessão, isolamento do coordenador, fila offline e ausência de imports gráficos. O simulador de temporizador de test_sync usa a interface neutra.

Fase 2, nove execuções aprovadas em processos separados a 100%, 150% e 200%. Testados os dois estabelecimentos, ordem, filtros, HTML resumido e detalhado, erro, vazio, cancelamento, navegação pelo teclado e redimensionamento. O ensaio inicial de espera foi substituído por processamento de eventos com pausa que libera a thread Python para o worker. Não houve validação com leitores de tela, monitores físicos de DPI diferentes, impressora ou bases reais.

## 1B.4–6 — 15/12/2026

Executado python -I -B tests/migration/run.py em cada checkpoint. A contagem inclui subcenários agrupados em um único teste.

| Etapa | Execuções | Aprovadas | Falhas esperadas |
|---|---:|---:|---:|
| 1B.4 | 134 | 130 | 4 |
| 1B.5 | 136 | 135 | 1 |
| 1B.6 final | 140 | 140 | 0 |

D01 manteve saldo 8 ao tentar excluir a entrada de 10 com saída de 2. D02 levou o custo de 2 a 5 ao editar o total de 20 para 50 em dez unidades sem consumo. D03 manteve 20 na segunda conexão após falha na escrita do vínculo. D04 manteve saldo 3 após outra conexão consumir 7 de 10 antes da tentativa de retirar 6.

Além da reprodução na interface, sem_tk exercita os serviços nos dois bancos sem interface. Um segundo escritor obteve SQLITE_BUSY entre validação e inserção. Nova tentativa sem saldo foi bloqueada. A falha injetada no registro de fila desfez a saída. Os testes de tela verificam confirmação e cancelamento de custo, e origem do callback dos relatórios. Consulta de NF-e simulada com XML vazio, inválido e chave divergente. Sem teste remoto, fiscal real ou homologação visual completa.

## 1B.3 — 15/12/2026

python -I -B tests/migration/run.py concluiu 133 execuções, 129 aprovadas e 4 falhas esperadas D01–D04. Mantidas as 127 anteriores. Cinco testes em equivalencia.py e um em sem_tk.py.

Antes da extração registramos assinaturas SHA-256 de linhas e totais para sete combinações de filtros por ordenação e de HTML detalhado e resumido com emissão normalizada nas três versões. Não atualizar as referências sem revisar diferenças. Também verificamos margem, lucro, custos, escape HTML, bases independentes e 10 mil compras adicionais. Após a extração exercitamos as duas telas Tk com busca, valor formatado, alinhamento e vínculo de teclado. Outro processo executou consulta, resumo e impressão com imports gráficos bloqueados. A verificação automática não cobre todas as resoluções, leitores de tela ou impressoras.

## Verificação 1B.1 e 1B.2 — 15/12/2026

Comando efetivamente executado na raiz — `python -I -B tests/migration/run.py`. Cinco grupos, código 0. As 113 aprovações anteriores foram preservadas (72 legacy, 32 reports, 9 flows). Foram aprovados mais 10 testes em lifecycle.py. Quatro reproduções em defects mantêm expectedFailure. Total de 127 execuções, 123 aprovações, quatro falhas esperadas, nenhum erro inesperado ou caso pulado.

| Teste novo | Evidência |
|---|---|
| test_00_imports | Imports com Tk e sqlite3.connect interceptados, sem criação do diretório de dados. Acesso antes do início é recusado |
| test_reopen_and_close | Segundo início recusado, chaves estrangeiras ativas, fechamento real dos handles, reabertura, descarte do lote não confirmado e preservação da fila |
| test_partial_startup | Falha induzida no Restaurante libera Hotel e Usuários e permite reinício |
| test_queue_failure | Exceção depois de inserir na fila desfaz nota e evento nos dois bancos |
| test_nested_transactions | Savepoints, isolamento de leitura, rollback externo, proteção contra commit antecipado e início de envio |
| test_busy_and_recovery | Thread independente, uso cruzado recusado, espera de 50 ms e SQLITE_BUSY. Tentativa explícita após liberação grava uma única operação |
| test_commit_busy_rolls_back_data_and_queue | Leitor retém bloqueio até falhar commit. Escrita e evento são revertidos nos dois bancos |
| test_users_connections_close | Handles de leitura, escrita e falha fechados deterministicamente |
| test_worker_audit_and_sync | Conexão independente preserva triggers, UDF, histórico, estabelecimento, fila e estado syncing, sem DDL |
| test_tk_login_and_exit | Processo isolado, mainloop interceptado com eventos reais, login sintético, painel, Hotel → Restaurante → Hotel, dois coordenadores, destruição de janela, sessão e recursos encerrados |

Ensaio adicional em dois diretórios descartáveis e processos independentes com proteção contra SQLite externo e rede. A cópia anterior e os fontes atuais geraram três bancos novos com definições idênticas na consulta SELECT type,name,sql FROM sqlite_master ORDER BY name. Não foram abertos bancos operacionais. Não foram repetidos os benchmarks de desempenho, o build Windows ou a homologação em produção.

D01 −2 após exclusão, D02 R$ 2 após edição, D03 R$ 50 persistidos após falha de vínculo, D04 −3 com segundo escritor. Nenhuma promoção a teste normal. Os dados abaixo registram o histórico da Fase 1A.

## Execução

Na raiz do repositório, com Python 3.14, Tkinter, requests e desktop Windows disponíveis:

```powershell
python -I -B tests/migration/run.py
python -I -B tests/migration/run.py bench
```

O primeiro comando executa os quatro grupos e falha diante de erros, testes pulados, sucesso inesperado ou saída anormal do processo. O segundo mede o Tkinter com janelas temporárias. Não executar os módulos auxiliares diretamente. A descoberta comum de unittest na pasta tests não executa a matriz adicional. Nenhuma instalação é feita.

## Proteções

run.py cria uma pasta aleatória no temporário, copia somente fontes Python das áreas examinadas, testes, ícone, config.toml e migrações SQL para verificação estática. Sem bancos existentes, .git, .env, dist ou build. Usa processos com -I -B, cwd e temporários próprios, LOCALAPPDATA e PROJ_ESTOQUE_DATA_DIR separados. Remove do ambiente filho variáveis operacionais prefixadas de projeto, Supabase, R2, Cloudflare e AWS. A suíte antiga verifica caminhos padrão, por isso seu processo remove o override dentro da cópia descartável. O teste de configuração pode criar .env fictício em subdiretório temporário.

child.py exige execução no laboratório e instala audit hook antes dos imports do projeto. Rejeita conexões SQLite fora da cópia, aceita :memory: e URI local mode=ro para backup, bloqueia abertura direta de bancos externos e .env raiz, DNS, conexão de sockets, sendto, lançamento de processos e navegador. Um teste negativo confirma recusa de banco e DNS. É uma proteção contra uso acidental das APIs Python cobertas, sem garantia de isolamento contra código nativo ou deliberadamente hostil. Não há credenciais reais, consultas de NF-e online ou comunicação com serviços operacionais. Não se executa main.py na árvore operacional.

## Resultado final

| Grupo | Casos | Resultado | Tempo de unittest |
|---|---:|---|---:|
| legacy | 72 | 72 aprovados | 2,718 s |
| reports | 32 | 32 aprovados | 0,118 s |
| flows | 9 | 9 aprovados | 0,888 s |
| defects | 4 | 4 falhas esperadas | 0,447 s |

117 execuções, 113 aprovações, 4 falhas conhecidas, zero erros ou pulos. Processo completo terminou com código 0 em duas execuções consecutivas da versão final. Não há percentual de cobertura por linha.

O primeiro ensaio exigiu incluir a configuração e as migrações na cópia e permitir .env de fixture. Durante a construção, um processo chegou a imprimir OK e terminou com 3221225477 no Windows. Após ajustar a limpeza de fixtures, processar eventos pendentes, encerrar conexões, destruir a janela e liberar sua referência, a falha deixou de ocorrer. Não se atribui causa nativa definitiva nem se ignora o código de saída.

### Relatório Gerencial

O grupo reports deriva uma classe por estabelecimento dos 16 casos existentes. Cada método recebe, só durante o teste, as funções reais de estoque_hotel.ui.relatorio_gerencial ou estoque_restaurante.ui.relatorio_gerencial para obtenção de dados, resumo, HTML gerencial, HTML individual e filtragem de detalhes. A suíte comum continua rodando. Alguns dos 16 casos exercitam exclusivamente migração e domínio, portanto há 32 execuções adicionais, não 32 cenários de UI inéditos. Não há simulação dos cálculos nem validação física da impressão.

### Fluxos corretos

- Mesmo código de produto, estoques fisicamente distintos e negativas de acesso externo.
- Cadastro e edição por serviço, mudança de destinação e preço, justificativa, históricos, savepoint, rollback externo e fila.
- Leitura de estoque inicial com 2 embalagens, fator 6 e R$ 15 por embalagem. Ajustes reais 0 → 12 → 7, mantendo custo R$ 2,50 por unidade-base.
- Entrada e saída por callback de quantidade, subtotal e bloqueio de retirada superior ao saldo.
- Exclusão válida de entrada sem consumo, saldo e evento DELETE.
- Parser de XML nos dois estabelecimentos, CNPJ sintético aceito e rejeitado, vínculo, conversão, falha no segundo item, rollback de dados e fila, importação e rejeição de duplicidade.
- Operador, escopo de estabelecimento, permissão de preço, administração e logout.
- Backup e restauração dos três arquivos com filas, validação integral e recusa de sobrescrita. Ver [recuperação](ROLLBACK.md).

## Reproduções de defeitos

defects.py usa unittest.expectedFailure só nas asserções de integridade desejada. A preparação, execução dos callbacks e leitura do resultado ficam em setUp, fora da falha esperada, para expor erros de infraestrutura. Cenários no Hotel. Não extrapolar a frequência ou afirmar dano real.

| Caso | Experimento | Observado | Invariante a avaliar |
|---|---|---|---|
| test_delete | Entrada 10, saída 2 e exclusão individual pelo callback | Saldo −2 | Não provocar saldo negativo |
| test_cost | Entrada de 10 sem consumo, total de R$ 20 editado para R$ 50 | Total mudou e custo retornou R$ 2 | Custo R$ 5 no caso sem consumo |
| test_partial | Injetar IntegrityError ao gravar vínculo após editar item | Outra conexão lê R$ 50 | Se a operação for indivisível, preservar R$ 20 |
| test_concurrency | Inserir 7 por segunda conexão depois da leitura do saldo 10 e antes da saída de 6 | Saldo −3 | Proteger leitura e escrita concorrentes |

Os dois últimos reproduzem condições induzidas determinísticas. O segundo escritor insere diretamente no banco sintético. Isso não demonstra que a aplicação atual inicia duas retiradas simultâneas em uso comum. Mudanças futuras na estrutura dos callbacks exigem revisar o teste e manter um controle contra regressão. Não perpetuar efeitos incorretos como critérios de paridade. Se uma correção fizer a asserção passar, o sucesso inesperado sinaliza revisão e conversão em teste normal.

## Lacunas

Faltam sessões prolongadas, falha elétrica e de disco, execução com impressora, login completo em múltiplos perfis e recuperação remota. Não foram testados serviços externos, dados reais, o empacotado ou Qt. Ver [baseline](BENCHMARKS.md).


## Fase 4 · 17/12/2026

| Checkpoint | Evidência no laboratório |
|---|---|
| 4.1 | 8 testes Qt × 3 escalas. Login inválido e válido, seleção e saída. |
| 4.2 | 8 × 3 com verificações adicionais de indicadores, troca repetida, navegação por teclado e recusa de contexto. |
| 4.3 | 144 gerais e 9 × 3 Qt. Total mensal, anual, diário, períodos vazios, detalhamento, fluxos individuais, relatório de saídas e paginação do Gerencial. |
| 4.4 | 10 × 3 Qt, ampliados para 11 × 3 na conferência integrada. Custo, fator 12 por fornecedor, filtro, paginação, ordenação, HTML e recusa de UPDATE. |

Na conferência integrada, o modo --local foi exercitado com PROJ_ESTOQUE_DATA_DIR apontando para uma cópia sintética privada. Usuário inativo recusado, operador do Hotel sem acesso ao Restaurante ou à administração. Conferidos os hashes dos três bancos antes e depois, cinco consultas, dimensões de tabela em 820 e 1366 pixels lógicos e emissão assíncrona do HTML do Gerencial com prévia interceptada. Testes mensais fixam a data de referência em dezembro de 2026. A suíte geral inclui D01–D04.

Para reproduzir, seguir [PROGRESS](PROGRESS.md). Os modos original e migrada do executor usam janelas reais no Windows e copiam apenas PNGs do processo isolado. O modo original requer também dependências do Tkinter e Pillow para ImageGrab. A galeria [COMPARATIVO_4.html](COMPARATIVO_4.html) contém os PNGs incorporados. A captura original foi feita antes da extração dos relatórios. As duas séries usam 100 produtos, dez entradas e dez saídas por produto em cada estabelecimento. As descrições sintéticas dos itens de compra foram preenchidas na série Qt para os testes de detalhamento, sem efeito nos totais.

Limites desta rodada incluem navegador, impressão física, leitores de tela, monitores reais com DPI misto, empacotamento e dados operacionais. As escalas de 100%, 150% e 200% usam QT_SCALE_FACTOR. As quantidades acima são checkpoints da mesma suíte e não devem ser somadas entre fases.

## Fases 4.5–5 • regressão final

- `python -I -B tests/migration/run.py` — 144/144, incluindo os quatro casos D01–D04, concorrência, rollback, isolamento e permissões.
- `.venv\Scripts\python.exe -I -B tests/migration/run.py qt` — 17/17 em cada escala de 100%, 150% e 200%. 51 execuções Qt e 195 totais. Seis novos cenários em teste_qt.py cobrem cadastro e ajuste, entrada e importação, saída e reconfirmação, administração, indicador e invalidação após escrita. Destinação explícita e tipo inicial de saída verificados nas duas bases.
- No mesmo executor Qt, `validar_tk` abriu oito telas originais e `escrita` gerou 14 capturas sintéticas. `.venv\Scripts\python.exe -B -m qt_lab --verificar` retornou 0. Capturas e smoke tests não entram na soma.
- Os ensaios de desempenho ocorreram antes dos últimos ajustes de valores padrão e formatação de datas. A regressão foi repetida depois. A consulta por chave usa transporte local injetado e a confirmação de custo é automatizada. Não há validação humana, impressão física ou rede.

## Fase 6 • preparação de 17/12/2026

- 144 gerais em `python -I -B tests/migration/run.py`. As oito partes passaram, incluindo backup, D01–D04 e transações.
- 19 cenários por escala (1, 1,5 e 2) em `.venv\Scripts\python.exe -I -B tests/migration/run.py qt`. 57 execuções, total geral 201. Além da comparação de valores e HTML, verificações dos dois alinhamentos pelo papel do modelo e cabeçalho, paginação, busca, ordenação, resize, atualização, acesso por teclado e texto acessível. O relatório de Compras e Saídas e o de Saídas também verificam alinhamento. O teste de escalas usa QT_SCALE_FACTOR e não substitui monitores reais.
- Os documentos gerados de estoque, saídas, movimentos e Gerencial foram conferidos quanto a A4 paisagem (297 × 210 mm), margens CSS de 14 mm ou 9/10/12 mm e contadores de página. Não houve avaliação física de quebra ou corte.
- `validar_tk` abriu oito telas originais. `capturas6` gerou imagens Qt em pasta separada. [Galeria com 12 telas](TABELAS_6.html). O cenário antigo de consulta sem fila mostra o estado indisponível. O cenário de escrita sintética usa fila inicializada.
- Paridade verificada nos fluxos cobertos pelos serviços, testes de equivalência e verificações de tela. Não há certificação de todos os atalhos e periféricos, conectividade real, aceitação humana ou uso em produção.
