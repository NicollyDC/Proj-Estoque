# Roteiro revisado e critérios de aprovação

## Estado vigente

Fase 7 autorizada e executada antes do uso operacional. Resta avaliar o pacote em máquina limpa, impressão física, estabilidade durante um turno e obrigações para distribuição. Os contratos remotos continuam fora do escopo. Os marcos abaixo registram o planejamento original.

---

## Fase 1B — entregas controladas

Etapas 1B.7, 1B.8, 2 e 3 executadas em 17/12/2026. Fase 4 não iniciada. Próxima entrega proposta após autorização: login local e contexto em Qt, primeiro com contas sintéticas. Manter o ponto de entrada Tk e verificar perfis, troca de contexto, logout e cancelamento de leituras antes de migrar o dashboard.

### Escopo executado na 1B.3

1. Congelar uma matriz de leitura com as três versões do Gerencial. Incluir custo ausente, saldo zero, legado, ajustes, revenda, consumo e fornecedores.
2. Comparar consultas, campos, filtros, ordenação, linhas, resumos e HTML em bancos sintéticos equivalentes por estabelecimento. Documentar diferenças antes de escolher a referência.
3. Extrair leitura e transformações comuns para funções sem Tk. Manter os pontos de chamada e estilos existentes, incluindo HTML A4. Adotar primeiro em uma tela, validar e só depois na segunda.
4. Executar toda a suíte, comparar desempenho com a mesma carga e verificar ausência de escrita e contaminação entre bancos. Exigir equivalência de valores e indisponíveis. Parar em divergência de negócio.
5. Apresentar diff, resultados e limitações. Não iniciar 1B.4 nem implementar Qt.

| Entrega | Escopo proposto | Critério observável |
|---|---|---|
| 1B.1 | Tornar explícitas inicialização e composição. Separar caminhos e criação de esquema de simples abertura | Importar serviços não altera banco. Reabertura idempotente nas cópias. Login e Tk continuam funcionais |
| 1B.2 | Definir propriedade das conexões, foreign_keys, row_factory, funções de auditoria, savepoints, encerramento e espera limitada | Duas bases distintas, rollback aninhado, fila e históricos preservados, teste de bloqueio e fechamento |
| 1B.3 | Extrair leitura de estoque, custo, resumo, filtros e HTML do Gerencial. Consolidar diferenças da versão comum e das telas | Executar a matriz nas três origens e comparar linhas, totais, ausentes, margens, fornecedores, ordenação e impressão |
| 1B.4 | Extrair casos de uso de produtos, estoque inicial e ajustes. Separar validação de campos, autorização e persistência | Testar estoque zero, legado, fatores, preço e justificativa. Equivalência financeira sem alteração silenciosa |
| 1B.5 | Separar leitura XML, rede, validação de CNPJ e chave, vínculos e gravação de notas | Testar falha intermediária, duplicidade, retorno inválido e rollback. Manter correções de edição em entrega autorizada própria |
| 1B.6 | Extrair registro de saída e consultas por produto. Documentar instante de leitura e responsabilidade pela transação | Comprovar equivalência da rotina vigente. Mudança de atomicidade, custo ou saldo só sob decisão específica |
| 1B.7 | Separar login, autorização por estabelecimento e administração. Isolar agendamento do coordenador sem mudar payload | Formato de senha, permissões, logout, um coordenador por contexto, retentativa, falha e encerramento testados offline |
| 1B.8 | Verificar regressão, perfis e documentação | Tk funcional, suíte correta verde, reproduções identificadas sem mascarar falhas novas e resultados comparados à baseline |

Em cada entrega executar testes de caracterização e backup em ambiente isolado, verificar diff limitado, registrar resultados e submeter à revisão. Falha em comportamento correto impede avanço. Correção deliberada de defeito deve converter a reprodução correspondente em teste normal e documentar a decisão. Não usar falhas esperadas para aceitar novos defeitos.

### Diretrizes aprovadas e propostas ainda não implementadas

- D01 — bloquear operação que produziria saldo atual negativo. Avaliar a sequência histórica em outro escopo.
- D02 — sem consumo posterior, recalcular derivados com regra única. Com consumo, preservar custos históricos. Proposta para aprovação específica em correções apenas de preço — atribuir ao estoque somente a parcela da diferença correspondente às unidades comprovadamente remanescentes da entrada e registrar a parcela consumida como variação de custo do período corrente com justificativa e referência ao documento. Exemplo de R$ 20 a mais para dez unidades com seis remanescentes identificadas — R$ 12 no estoque e R$ 8 de variação. O custo médio atual não garante rastreamento por lote. Sem atribuição confiável, em períodos fechados ou com mudança de quantidade/fator, bloquear a edição direta e exigir conciliação. Não inferir os remanescentes pelo saldo total. Validar tratamento contábil e eventual persistência em escopo futuro.
- D03 — executar edição, vínculo e eventos no mesmo escopo. A infraestrutura está disponível. A tela ainda utiliza duas chamadas separadas.
- D04 — proposta para reconfirmação. Guardar custo e contexto exibidos. Ao confirmar, reservar escrita, reler saldo e custo, recusar saldo insuficiente. Se o custo mudou, sair do escopo sem gravação, mostrar custo e subtotal antigos e novos. Com novo aceite abrir outra transação e repetir a validação. Só gravar saída e fila se tudo ainda coincidir. Nunca manter bloqueio durante diálogo.
- Permissões e metodologia de valorização permanecem inalteradas.

## Fases posteriores

2. Prova isolada do Gerencial Qt com dados equivalentes, modelo de tabela, filtros, carregamento incremental, navegação, acessibilidade, HTML e build experimental. Prosseguir somente se houver benefício demonstrado.
3. Janela principal, contexto, paginação, design, teclado, estado, workers e indicadores.
4. Autenticação e contexto, dashboard, relatórios, consulta de produtos, cadastro e edição, estoque inicial e ajustes, entradas manuais, XML e consulta de NF-e, saídas, administração e indicadores. Preservar fila desde a primeira escrita.
5. Profiling, otimização medida, concorrência, memória e uso prolongado. Desempenho também é critério em cada entrega.
6. Homologação com usuários, hardware, instalação limpa, atualização, impressão, licenças e retorno testado.
7. Desativação do Tkinter após homologação completa e autorização explícita, preservando recuperação.

## 17/12/2026 · limite da Fase 4

4.1–4.4 disponíveis para homologação. Conferir o [comparativo](COMPARATIVO_4.html), perfis, navegação com teclado, DPI físico e impressão no equipamento de destino. Próxima entrega proposta, após autorização, é criar e editar produtos pelos serviços existentes, validando permissões, duplicidade, auditoria, fila local e rollback em ambas as bases sintéticas. Tratar estoque inicial e ajustes em incremento separado. Manter entradas, NF-e, saídas e gestão de usuários no Tkinter até as respectivas autorizações.

## Próxima decisão após 4.5–5

A Fase 6 permanece fechada. Checklist proposto para autorização posterior

- [ ] Revisar a [galeria](HOMOLOGACAO_5.html) e operar os dois estabelecimentos com administradores e operadores em hardware de destino.
- [ ] Conferir teclado, foco, legibilidade, DPI nativo, impressora e paginação A4 com listas longas.
- [ ] Validar continuidade após queda, backup, restauração e retorno ao Tkinter em cópias descartáveis.
- [ ] Repetir o perfil de memória em jornada completa e registrar P95 com o antivírus e hardware de destino.
- [ ] Validar respostas e falhas do provedor em ambiente autorizado, sem habilitar integrações de produção automaticamente.
- [ ] Conferir licenças, instalação limpa, atualização e rollback antes de qualquer distribuição. Exigir aprovação separada para escrita real.
