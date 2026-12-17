# Baseline Tkinter — 15/12/2026

## Fase 7 • versão Qt exclusiva

Na máquina de desenvolvimento, Python do ambiente virtual, executar os modos gerencial, inicio5 e ciclos5 separadamente pelo run.py. Amostras do código-fonte em bases temporárias. Tempos em ms como mediana / P95 por posto superior. Não representam o tempo de digitação ou inicialização do executável em outro computador.

- 20 processos com 1.000 produtos por banco, incluindo preparação, autenticação e painel, 1.349,4 / 1.440,1. Do clique de login ao painel, 277,3 / 289,3.
- Gerencial com 10 mil produtos, 20 execuções, primeira pintura 90,6 / 96,3, carga completa 724,9 / 743,0, retorno 38,3 / 40,0. RAM 134,5 / 142,7 MiB. CPU 765,6 / 843,8. Maior intervalo entre eventos 40,8 / 46,5. A consulta e o processamento medidos separadamente ficaram em 444,7 / 473,9 e 142,4 / 157,8.
- 200 ciclos com 100 produtos e 20 com 10 mil. Cinco páginas por ciclo e 44 sequências de escrita. RAM final 130,69 e 157,59 MiB. Zero conexões ativas e nenhuma tarefa nos pontos após coleta. Encerramento durante recarga validado. Em base grande as quatro recargas após gravações tiveram medianas de 299,0 ms em Produtos e 652,6 ms no Gerencial. A amostra curta não substitui a investigação de memória da Fase 6.

---

## 17/12/2026 — serviços e prova do Gerencial

1B.8, 20 execuções em ms, mediana / P95. Login local 113,626 / 113,962. Na carga de movimentos anterior, cadastro 4,344 / 5,549, ajuste 3,978 / 4,846, XML 0,153 / 0,211, importação 6,436 / 8,627, edição 4,656 / 5,824, saída 3,759 / 5,234.

Inicialização com o modo inicios, 20 processos novos alternados por tecnologia, 1.000 produtos. Do lançamento pelo processo pai à tela completa, incluindo imports, criação das duas bases temporárias e abertura da janela. Tk 1.312,973 / 1.523,602 ms. Qt 886,653 / 947,028 ms. O cache do sistema operacional não foi limpo.

Fase 2. Executar no ambiente Qt com python -I -B tests/migration/run.py comparar. Windows x64, 1920 × 1080, escala 100%, janelas 1240 × 740. Cada processo executa 20 ciclos de montagem, exibição, ocultação, retorno e fechamento. Dados determinísticos com dez entradas e dez saídas por produto, duas bases, leitura do Hotel. Uma série por tecnologia e tamanho. Mediana / P95 pelo posto 19.

| Tecnologia e produtos | Primeiras linhas ms | Completa ms | Retorno ms | Intervalo máximo ms | CPU ms | RAM MiB |
|---|---:|---:|---:|---:|---:|---:|
| Tk 100 | 445,7 / 597,7 | 445,7 / 597,7 | 381,5 / 395,5 | 420,0 / 574,0 | 437,5 / 578,1 | 46,9 / 49,5 |
| Qt 100 | 58,4 / 67,5 | 83,0 / 95,2 | 28,5 / 38,5 | 26,8 / 32,5 | 93,8 / 109,4 | 75,6 / 76,0 |
| Tk 1.000 | 484,7 / 679,3 | 484,7 / 679,3 | 390,0 / 397,7 | 415,1 / 608,9 | 476,6 / 656,3 | 78,1 / 101,9 |
| Qt 1.000 | 52,0 / 60,6 | 139,5 / 154,4 | 28,2 / 38,8 | 23,8 / 27,1 | 171,9 / 203,1 | 85,0 / 85,6 |
| Tk 10.000 | 1.096,3 / 1.270,7 | 1.096,3 / 1.270,7 | 384,2 / 404,5 | 679,7 / 831,0 | 1.093,8 / 1.265,6 | 353,2 / 586,6 |
| Qt 10.000 | 71,1 / 76,0 | 747,3 / 783,1 | 28,5 / 30,0 | 38,0 / 44,1 | 781,3 / 828,1 | 133,3 / 142,1 |

| Produtos | Consulta Tk | Consulta Qt | Processamento Tk | Processamento Qt |
|---|---:|---:|---:|---:|
| 100 | 4,6 / 6,3 | 5,1 / 7,3 | 1,2 / 1,5 | 1,5 / 2,1 |
| 1.000 | 44,5 / 49,0 | 47,3 / 49,9 | 15,0 / 19,9 | 13,7 / 17,8 |
| 10.000 | 490,1 / 525,9 | 502,4 / 554,6 | 156,5 / 165,0 | 154,8 / 166,0 |

Consulta e processamento são ensaios auxiliares em ms sobre o mesmo serviço, materializando o cursor antes da transformação, filtragem e resumo. Aquecem o cache. Não somar com apresentação. A tela usa cursor em fluxo. Pintura medida via evento da tabela com linhas no Qt e conclusão de update no Tk. A prévia Qt contém até 40 linhas por nome. A carga completa inclui totais. Retorno mede reexibição da janela já carregada. O intervalo máximo usa temporizador de 10 ms com início e fim da carga, e inclui a montagem síncrona. CPU é tempo de processo. RAM é conjunto residente após a carga, sensível à coleta de objetos e retenção de janelas em ciclos repetidos. A série não prova vazamento. O custo de memória Qt foi maior em bases pequenas. Resultados específicos da prova isolada, sem incluir a fundação posterior.

## 1B.4–6 — 15/12/2026

python -I -B tests/migration/run.py movimentos. Laboratório Windows, Hotel sintético em disco, 10.000 produtos, 100.000 itens de entrada e 100.000 de saída iniciais. Vinte ciclos na mesma base. perf_counter em ms, mediana e P95 pelo 19º valor ordenado. Escritas com confirmação e fila local. XML em memória com 20 itens sem vínculo prévio, edição de um deles com vínculo. Saídas de produtos com histórico. Sem Tk, rede, preparação da base ou custo de impressão no intervalo.

| Operação | Mediana | P95 |
|---|---:|---:|
| Cadastro com saldo e preço | 4,506 | 6,152 |
| Ajuste de saldo | 3,824 | 4,507 |
| Leitura XML | 0,158 | 0,203 |
| Importação | 6,495 | 8,724 |
| Edição de item com vínculo | 4,251 | 5,970 |
| Inclusão de item de saída | 3,773 | 4,410 |

Referência inicial destes serviços. Não há série anterior com a mesma delimitação para afirmar ganho de velocidade.

## 1B.3 — Gerencial em 15/12/2026

python -I -B tests/migration/run.py gerencial. Mediana / P95 em ms, 20 amostras por operação e volume. Mesma rotina de medição e carga sintética da 1A, dez entradas e dez saídas por produto, conexão Hotel somente leitura e HTML detalhado. Antes e depois isolam o Gerencial sem a sequência completa de navegação da 1A.

| Produtos | Operação | 1A | Antes da extração | Final |
|---:|---|---:|---:|---:|
| 100 | Dados | 5,96 / 6,99 | 5,924 / 6,962 | 4,957 / 6,001 |
| 100 | HTML | 0,85 / 0,90 | 0,845 / 0,965 | 0,786 / 0,958 |
| 1.000 | Dados | 56,40 / 57,20 | 56,943 / 59,017 | 50,833 / 52,972 |
| 1.000 | HTML | 8,07 / 8,20 | 7,802 / 7,980 | 7,067 / 7,172 |
| 10.000 | Dados | 690,41 / 717,90 | 682,181 / 706,161 | 662,234 / 717,633 |
| 10.000 | HTML | 85,39 / 93,81 | 88,337 / 91,528 | 78,852 / 83,172 |

Todas as medianas diminuíram. O P95 de dados em 10 mil subiu 1,6% frente ao controle imediato e ficou próximo da 1A. O P95 do HTML em 100 superou a 1A em 0,058 ms. Amostra curta, sensível à carga do sistema. Sem garantia de ganho em cada execução. Não mede pintura, navegador ou impressão física.

Executar na raiz com Windows, desktop gráfico disponível e dependências atuais. O ensaio cria e mapeia janelas Tk temporárias, leva vários minutos e dispensa credenciais.

```powershell
python -I -B tests/migration/run.py bench
```

Windows 11 AMD64, Python 3.14.7, SQLite 3.50.4, requests 2.34.2. Cópia temporária com barreiras de rede e SQLite descritas em [testes](TEST_REPORT.md). Medidas de relógio monotônico perf_counter. P95 por posto ceil(0,95 × n), portanto o maior valor quando n=10 ou 19. Medianas incluem primeira tentativa de cada série. Resultados referentes a este ambiente, sujeitos a carga concorrente e janelas do Windows.

## Abertura

20 processos Python novos. Usuário sintético pré-criado. Execução de main.py com mainloop interceptado para processar a fila inicial e exigir botão Entrar mapeado. Tempo começa em child.py antes do import de Tk e da aplicação, exclui lançamento do interpretador, cópia e parte dos imports do executor. Primeiro processo com criação das bases de estoque, **1.206,86 ms** (n=1). Demais 19 com arquivos existentes, **935,54 / 1.351,49 ms** (mediana / P95). A primeira partida é uma aproximação de primeiro uso. Não houve descarte do cache do SO nem medição do executável empacotado, autenticação por senha ou tempo físico de tela.

## Histórico extenso por estabelecimento

Cada processo usa bancos temporários em disco separados para Hotel e Restaurante. Carga direta em lote com contexto de auditoria do serviço apenas na fixture. Sem fila artificial por linha. Dez notas e dez saídas em dias distintos, cada uma com um item de cada produto. Cada produto acumula dez entradas de 10 a R$ 2 e dez saídas de 2 a R$ 2. São 2 mil, 20 mil e 200 mil itens por banco. Há dez fornecedores e saldo final 80 validado para todos os produtos do Gerencial. O cenário enfatiza profundidade de itens, sem grande diversidade de documentos, impostos ou ajustes.

Tempo em ms, **mediana / P95** salvo indicação. Abertura da janela de estoque com sessão sintética já ativa, uma vez por volume, foi 3.106,01 / 3.052,73 / 3.461,46 ms respectivamente para 100 / 1.000 / 10.000 produtos. Não inferir percentis dessas três aberturas.

| Medida | n por volume | 100 | 1.000 | 10.000 |
|---|---:|---:|---:|---:|
| Montagem Produtos Hotel | 10 | 3155,45 / 4060,39 | 1688,50 / 4209,94 | 3413,71 / 3935,19 |
| Montagem Produtos Restaurante | 10 | 3152,39 / 3173,97 | 1576,90 / 3219,39 | 3405,70 / 4134,40 |
| Troca de estabelecimento | 20 | 640,72 / 655,71 | 666,19 / 725,74 | 895,91 / 949,52 |
| Retorno ao painel de estoque | 20 | 475,26 / 477,46 | 504,52 / 533,72 | 477,47 / 502,94 |
| Retorno a Produtos | 20 | 853,42 / 859,66 | 860,37 / 923,57 | 856,20 / 883,49 |
| Alteração da pesquisa | 20 | 151,11 / 152,68 | 171,25 / 178,35 | 391,48 / 398,33 |
| Atraso além do timer de 1 ms | 20 | 2,29 / 2,56 | 21,20 / 21,66 | 241,99 / 246,55 |
| CPU do processo por pesquisa, ms | 20 | 156,25 / 156,25 | 171,88 / 187,50 | 390,63 / 406,25 |
| Memória residente após pesquisa, MiB | 20 | 57,63 / 57,63 | 61,02 / 62,60 | 80,08 / 81,26 |
| Dados do Gerencial Hotel | 20 | 5,96 / 6,99 | 56,40 / 57,20 | 690,41 / 717,90 |
| Geração HTML detalhada | 20 | 0,85 / 0,90 | 8,07 / 8,20 | 85,39 / 93,81 |

## Interpretação e limites

- Dez ciclos Hotel → Restaurante → Hotel, remontando Produtos em cada contexto. Abertura das páginas usa select(2) do notebook real, troca por invoke do botão. O cronômetro inclui root.update e termina antes da conferência de Treeview mapeada com linhas. Aproxima o primeiro desenho disponível no Tk. Não mede o quadro apresentado pelo compositor do Windows. Em volumes pequenos já há tempos elevados e variação entre montagens. Investigar eventos de layout, estilos, captura e custo do ambiente antes de atribuir a causa.
- Após as trocas, a janela do Hotel executa vinte ciclos painel → Produtos → pesquisa alternando Hot e Hotel, ambos com todos os registros. O timer agendado imediatamente antes da alteração mede atraso até o callback, não a duração total do desenho. process_time é tempo de CPU do processo com granularidade do Windows, inclui outras threads e pode superar ligeiramente o tempo de parede. Não é percentual de CPU.
- WorkingSetSize via GetProcessMemoryInfo antes/depois dos vinte ciclos foi 57,51 → 57,63, 60,35 → 61,02 e 80,65 → 80,08 MiB. Não mede memória privada, pico durante HTML ou vazamento de longo prazo. Repetir por horas no hardware de destino.
- As funções operacionais obter_dados_relatorio e gerar_html_relatorio_gerencial foram cronometradas separadamente com processamento de eventos. Excluem navegador e impressora. A [Fase 0](AUDIT.md) usou SQLite em memória, histórico curto e interface oculta. Não calcular regressão percentual entre cenários distintos.
- As metas de 150 ms para retorno e 500 ms para primeira tabela não foram alcançadas neste cenário. Separar custo de obtenção, layout e eventos em ensaio posterior. Comparar Qt somente sob a mesma carga e hardware. Não há resultado Qt nesta etapa.


## 17/12/2026 · Fase 4

Gerencial isolado, run.py comparar, 20 ciclos por linha com o tema da aplicação e a metodologia da Fase 2. Mediana / P95 em ms, exceto RAM. A primeira pintura Qt pode conter uma página parcial, enquanto no Tk a medição já inclui a carga completa. Retorno mede ocultar e reexibir a mesma janela. Consulta e transformação são medidas separadamente e não devem ser somadas à carga completa.

| Tela e volume | Primeiras linhas | Completa | Retorno | Intervalo máximo | CPU | RAM MiB | Consulta | Processamento |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Tk 100 | 517,3 / 798,2 | 517,3 / 798,2 | 390,3 / 414,9 | 487,4 / 773,3 | 476,6 / 765,6 | 47,3 / 50,1 | 4,8 / 6,2 | 1,2 / 2,0 |
| Qt 100 | 74,9 / 78,0 | 107,3 / 111,4 | 39,6 / 45,1 | 34,3 / 37,8 | 109,4 / 140,6 | 77,4 / 77,8 | 5,1 / 6,7 | 1,4 / 2,0 |
| Tk 1000 | 603,2 / 854,0 | 603,2 / 854,0 | 390,3 / 413,2 | 534,2 / 769,1 | 570,3 / 843,8 | 78,2 / 102,0 | 44,1 / 52,9 | 13,4 / 16,5 |
| Qt 1000 | 67,6 / 72,9 | 174,0 / 176,3 | 37,8 / 41,3 | 33,8 / 35,8 | 203,1 / 250,0 | 87,3 / 87,6 | 47,4 / 50,0 | 13,6 / 16,9 |
| Tk 10000 | 1290,0 / 1461,7 | 1290,0 / 1461,7 | 389,2 / 418,5 | 686,0 / 838,2 | 1257,8 / 1437,5 | 353,2 / 587,1 | 493,1 / 514,1 | 160,7 / 179,0 |
| Qt 10000 | 87,1 / 95,8 | 787,0 / 883,3 | 39,1 / 40,2 | 36,6 / 42,5 | 812,5 / 921,9 | 136,5 / 143,4 | 501,5 / 514,7 | 162,9 / 193,6 |

A série final foi executada sem outras suítes simultâneas. A primeira medição exploratória teve interferência de outros testes (Qt 10.000, P95 de 129 ms na primeira pintura e 975 ms na carga completa). Na repetição, as metas de primeira apresentação até 500 ms e retorno até 150 ms foram atendidas no Qt. Com 10.000 produtos, o P95 completo passou de 783,1 ms na prova da Fase 2 para 883,3 ms. O Qt segue mais rápido que o Tkinter, mas há custo adicional frente à prova anterior. O tema agora é o da aplicação e os itens sintéticos têm descrição. Não isolar causa sem novo perfilamento. O resultado não mede a inicialização com login humano, todas as páginas, a impressora ou o tempo até a composição física no monitor.

## Fase 5 • Windows, laboratório sintético

Repetir na raiz com o Python do ambiente Qt e argumentos individuais de `-I -B tests/migration/run.py`. Valores em ms, mediana / P95 por posto superior. Não executar as suítes em paralelo. Resultados específicos desta máquina.

**inicio5** — 20 processos novos com 1.000 produtos por base. Da criação do processo até o painel do Hotel com dados e status da fila, incluindo a preparação temporária e autenticação automática, 1.345,44 / 1.516,24. Do clique de login até o mesmo ponto, 275,70 / 298,35. Não inclui digitação, espera humana ou reinicialização do Windows.

**perfil5** — 10 pares em 10.000 produtos, mesma conexão, original antes da alternativa. União com deduplicação e materialização 633,40 / 648,28. UNION ALL com cursor 571,20 / 585,49. Igualdade integral validada a cada par. A transformação já agrupa fornecedores em conjuntos. Não se isolou o efeito de cache ou a contribuição individual de cada mudança. Primeiras 20 linhas 15,84 / 19,55, primeiras 40 linhas 13,70 / 19,78. Sem justificativa para trocar a paginação.

**comparar** — Gerencial em janela própria, 20 aberturas por combinação. Mesma rotina da fase 4, materializando cursores somente na medição separada da consulta. Pintura Qt observada após paintEvent, Tk após update. Retorno por ocultação e reexibição. Intervalo máximo entre batidas de 10 ms por abertura. CPU é tempo de processo, RAM em MiB. As colunas de consulta e processamento são amostras independentes da janela.

| Interface e produtos | Primeira | Completa | Retorno | Intervalo | CPU | RAM | Consulta | Processamento |
|---|---|---|---|---|---|---|---|---|
| tk 100 | 465,5 / 804,3 | 465,5 / 804,3 | 392,0 / 411,0 | 437,5 / 776,8 | 460,9 / 781,2 | 47,4 / 50,0 | 4,6 / 5,3 | 1,2 / 1,5 |
| qt 100 | 74,6 / 79,5 | 107,4 / 113,5 | 41,9 / 46,7 | 35,1 / 39,8 | 125,0 / 125,0 | 77,5 / 77,6 | 4,7 / 5,1 | 1,4 / 1,6 |
| tk 1000 | 496,8 / 832,0 | 496,8 / 832,0 | 394,7 / 405,3 | 425,5 / 767,6 | 492,2 / 812,5 | 78,3 / 102,3 | 41,0 / 45,3 | 14,1 / 19,7 |
| qt 1000 | 69,5 / 91,5 | 172,0 / 204,4 | 39,4 / 44,1 | 34,7 / 43,0 | 203,1 / 234,4 | 87,0 / 87,3 | 42,2 / 48,3 | 14,1 / 20,8 |
| tk 10000 | 1032,0 / 1343,5 | 1032,0 / 1343,5 | 388,6 / 405,8 | 589,7 / 757,1 | 1015,6 / 1343,8 | 338,8 / 572,8 | 443,7 / 469,4 | 147,4 / 155,1 |
| qt 10000 | 87,8 / 112,3 | 715,6 / 742,8 | 41,0 / 42,0 | 39,4 / 53,7 | 750,0 / 796,9 | 134,1 / 147,4 | 439,8 / 455,0 | 146,6 / 160,9 |

Em 10 mil produtos, o P95 completo Qt de 742,8 ms ficou abaixo dos 883,3 ms da fase 4 e 783,1 ms da prova. A consulta separada caiu de 514,7 para 455,0 ms. Há evidência de custo redundante na leitura, sem atribuir toda a diferença à consulta. O P95 de primeira pintura subiu de 95,8 para 112,3 ms e o intervalo de 42,5 para 53,7 ms. Metas de 500 ms para primeira pintura e 150 ms para retorno atingidas. O Qt consome mais RAM nas bases pequenas.

**ciclos5** — Login, cinco páginas por ciclo e gravações sintéticas via serviço a cada cinco ciclos (criar saída, incluir produto e excluir saída). Troca de base a cada 20 ciclos completos quando há outro ciclo. A medição de navegação inclui a espera até o fim dos workers, inclusive recargas após escrita. As gravações são feitas no próprio ensaio, fora da medição. Não é automação de 220 formulários.

| Produtos / ciclos | Produtos | Notas | Saídas | Gerencial | Painel |
|---|---|---|---|---|---|
| 100 / 200 | 35,9 / 57,4 | 19,5 / 35,4 | 13,1 / 27,3 | 31,9 / 78,1 | 19,7 / 22,9 |
| 10.000 / 20 | 35,8 / 303,9 | 19,2 / 43,3 | 12,6 / 36,4 | 31,8 / 667,8 | 19,2 / 21,3 |

Antes de reutilizar os controles e evitar a recarga incondicional do painel, a mediana deste último foi 46,9 e 288,8 ms. Produtos e Gerencial excedem 150 ms no P95 misto da base grande, que inclui recálculo após escrita. Isso não equivale ao retorno com a página carregada.

Após descarte diferido e coleta, 100 produtos nos ciclos 2/10/50/200 consumiram 111,5/111,9/120,2/133,1 MiB (antes 117,3/116,0/135,1/182,9). Com 10 mil, ciclos 2/10/20 consumiram 155,0/156,1/157,2 MiB (antes 174,0/175,1/204,2). Cinco páginas, nove modelos e zero objetos Tarefa nas amostras finais de cada ponto. Não prova ausência de retenção nativa ou de conexões. O ensaio encerra durante recarga do Gerencial, verifica o worker específico e o logout e sai do diretório temporário. As séries são consecutivas, sem controle de cache do SO.

## Fase 6 • navegação e recursos

Executar `.venv\Scripts\python.exe -I -B tests/migration/run.py estabilidade6`. Mesmo roteiro de ciclos5, agora separando página nova, carregada e invalidada. Cada ciclo visita cinco telas, com escrita sintética por serviço a cada cinco ciclos e troca de estabelecimento a cada 20. Total de 2.600 visitas em 520 ciclos e 104 sequências de escrita. Tempo até o fim dos workers, sem incluir a gravação. Houve outros processos durante parte do ensaio. Não comparar como teste controlado de primeira pintura.

| 10 mil produtos | Carregada, 90 amostras | Após escrita, 24 amostras |
|---|---:|---:|
| Produtos | 33,0 / 35,0 | 305,0 / 314,7 |
| Notas | 17,9 / 19,2 | 42,4 / 44,8 |
| Saídas | 12,1 / 13,6 | 35,2 / 37,7 |
| Gerencial | 29,8 / 32,8 | 663,7 / 678,5 |

Mediana / P95 em ms. O painel em cache teve 18,5 / 20,9 ms. O Gerencial novo teve 696,4 / 962,9 ms em seis amostras. A recarga reexecuta as consultas completas de posição e histórico. O ensaio perfil5 em 10 pares com igualdade de resultado mediu 571,5 / 582,4 ms só para obter os dados gerenciais atuais e 13,9 / 18,6 ms para a prévia de 40 linhas. O ganho potencial está sobretudo na leitura integral. Manter a invalidação conservadora até comprovar a equivalência de qualquer atualização incremental de custos, saldos e fornecedores.

RAM em MiB nos ciclos 2, 100, 200, 300 e 400 da base pequena, respectivamente 111,4, 119,1, 128,3, 133,3 e 133,1 ao terminar. Na base de 10 mil, ciclos 2/20/40/80/100/120 com 155,6/157,5/184,0/195,2/189,7/200,8. Após descarte e coleta, cinco páginas, nove modelos, zero tarefas e zero conexões abertas entre os dois objetos SQLite observados. Handles estáveis em torno de 648. A primeira instrumentação de handles usava tamanho de ponteiro incorreto e falhou. O ensaio foi repetido com assinatura explícita de 64 bits. A alta da memória não foi explicada por acúmulo de modelos ou conexões nas amostras. Requer análise de alocações nativas em jornada real.
