# Matriz de riscos — 15/12/2026

## Fase 7 • riscos vigentes

- O modo padrão grava em SQLite persistente. Para ensaios, usar --demo ou o laboratório isolado. O diretório do código-fonte e o do executável diferem sem override.
- Bancos antigos já rastreados pelo Git permanecem fora do pacote e da recuperação de código. O .gitignore impede novos arquivos locais, sem retirar os históricos. Não publicar o repositório sem revisão específica.
- Permanecem a variação de RAM em bases grandes, a recarga após escrita e a necessidade de avaliação física de DPI, acessibilidade e A4. O pacote portátil não foi testado em Windows limpo ou assinado. Licenças e avisos para distribuição externa ainda precisam ser finalizados.

---

Impacto qualitativo. Evidência de código identifica um caminho. Reprodução sintética demonstra uma condição específica. Nenhum incidente operacional foi inferido.

| ID | Impacto | Risco | Evidência atual | Controle ou ação proposta |
|---|---|---|---|---|
| R01 | Crítico | Saldo negativo na redução de entradas | D01 mitigado em exclusão, edição e troca de produto | Avaliar consistência histórica à parte |
| R02 | Crítico | Custo antigo após edição | D02 corrigido sem consumo posterior | Sem rastreamento por lote. Definir diferença financeira dos consumidos |
| R03 | Crítico | Item confirmado sem vínculo | D03 mitigado com rollback e leitura independente | Preservar transação com fila |
| R04 | Crítico | Mistura de contextos | Teste de mesmo código em bancos distintos passou. Respostas futuras ainda são risco | Contexto explícito e revisão de sessão |
| R05 | Crítico | Perda da fila | Restauração e rollback passaram em laboratório | Preservar UUID, payload, status e atomicidade |
| R06 | Crítico | Confundir persistência e envio | Transporte ausente, contrato diferente | Integração separada e estados honestos |
| R07 | Alto | Concorrência na saída | D04 mitigado com segunda conexão e reconfirmação | Contenção ainda pode resultar em SQLITE_BUSY |
| R08 | Alto | Bloqueio HTTP | Chamada síncrona, sem medição remota | Worker, cancelamento e timeout |
| R09 | Alto | Pesquisa cara | Medido | Reutilização, debounce e filtros |
| R10 | Alto | Divergência de relatórios | Mitigado na 1B.3 com serviço único e referências anteriores à extração | Manter equivalência e homologar impressão física |
| R11 | Alto | Testes da versão errada | Mitigado com 32 execuções adicionais | Manter matriz operacional |
| R12 | Alto | Empacotar dados | ControleEstoque.spec inclui dados | Validar manifesto e build limpo |
| R13 | Alto | Página desatualizada | Hipótese de invalidação incompleta | Testes de retorno após escrita |
| R14 | Médio | Retenção de widgets | Hipótese. Amostra curta de RAM | Profiling prolongado |
| R15 | Médio | Distribuição maior | Build de prova em pasta com cerca de 123 MB | Revisar módulos, avisos e licenças antes de distribuir |
| R16 | Médio | Memória Qt | Mais RAM em bases pequenas e menos na série de 10 mil | Medir uso prolongado no hardware de destino |
| R17 | Alto | Acessibilidade insuficiente | Homologação pendente | Teclado, DPI, alto contraste e usuários |
| R18 | Alto | Refatoração excessiva | Escopo amplo | Entregas pequenas, sem reorganização integral |
| R19 | Crítico | Acesso a bases reais | Bancos rastreados. Executor bloqueia acesso externo | Laboratório descartável e cópias só sintéticas |
| R20 | Alto | Trabalho local sem ponto Git | Branch ativa e snapshot local verificado | Preservar cópia fora do índice e evitar perda do disco |
| R21 | Alto | Migrações em import e fechamento | Mitigado em 1B.1–2. Imports e encerramento testados | Manter testes de falha parcial e UDF por conexão |
| R22 | Médio | HTML persistente | Temporários delete=False | Decidir retenção e limpeza segura |

| R23 | Alto | Commit sob contenção | Reproduzido SQLITE_BUSY em laboratório e comprovada reversão de dados e fila | Espera limitada. Revalidar antes de nova tentativa explícita |
| R24 | Médio | Interface aguarda bloqueio SQLite | Caminhos síncronos ainda podem aguardar até o timeout | Medir em hardware real e deslocar tarefas pesadas em etapa futura |
| R25 | Médio | Coordenação de workers | Tracker independente sem listeners da UI, limite de espera no shutdown | Planejar notificação após commit e drenagem dos workers ao integrá-los |

Em 15/12/2026 o escopo de infraestrutura mitigou R04, R05, R20 e R21 e parte do risco de contenção. R01, R02, R03 e R07 foram tratados posteriormente nas etapas 1B.5 e 1B.6 conforme a matriz. Os cinco bancos já rastreados no Git exigem cuidado em qualquer preparação futura de commit.

## Fase 4 · riscos residuais

- Alta prioridade. --local exige bases compatíveis e separadas. Mesmo arquivo para ambos os estabelecimentos bloqueia a inicialização. O login exige conta local já ativa. A sessão mantém o perfil lido ao entrar, como no Tkinter. Sair ao trocar de operador.
- O Qt não envia a fila nem recebe alterações em tempo real. Atualizar a consulta após escritas externas. Em caso de banco ocupado, conferir a mensagem e repetir a consulta.
- O navegador e os arquivos HTML temporários podem reter conteúdo após o logout. Fechar prévias e aplicar a política local de descarte. Testar a impressão física, escalas reais e o uso prolongado antes de distribuir.
- Bancos operacionais já rastreados e modificados no Git exigem cuidado na seleção futura de arquivos. Não incluir dados ou credenciais. O checkpoint é de código e documentação.

## Fases 4.5–5

- **Alto, contido no laboratório** — Escrita e permissões em bases reais não homologadas. Manter o modo local de consulta. Não reproduzir a capacidade temporária por opção de linha de comando em bases existentes.
- **Alto, pendente** — Consulta NF-e e envio remoto sem teste de ponta a ponta. Exercitar apenas XML sintético e falhas locais. Contratos e serviços externos permanecem intocados.
- **Médio, em acompanhamento** — Crescimento de RAM após 200 ciclos apesar da contagem estável de modelos. Repetir com perfilador nativo e contagem de identificadores em jornada completa. Recarga integral após escrita em grandes históricos supera o alvo de navegação carregada.
- **Médio, pendente** — Escalas automatizadas não certificam monitores físicos, atalhos em todos os diálogos, impressão A4 ou legibilidade para o público-alvo. A revisão humana continua obrigatória.
