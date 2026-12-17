# Backup, recuperação e retorno à versão anterior

## Retorno da Fase 7

O ponto local .recovery-1b/pre-7.zip contém 217 arquivos de projeto antes das remoções e um manifesto SHA-256 em pre-7.zip.json. Não contém bancos, segredos ou dependências instaladas. Extrair em uma pasta separada, conferir todos os hashes, reinstalar as dependências correspondentes e validar com bancos descartáveis. Preservar a árvore atual e não sobrescrever arquivos de trabalho. O ZIP não recupera dados.

O ensaio de atualização usa cópias temporárias do EstoqueLab da Fase 6 e do ProjEstoque atual, verifica inicialização isolada, detecta dano simulado na nova cópia e volta à anterior. O EstoqueLab é apenas demonstrativo. Para restaurar a aplicação persistente antiga, usar os fontes recuperados e confirmar a raiz correta antes de abrir. Não substituir bancos atuais por dados sintéticos. Fazer backup consistente dos três bancos antes de qualquer implantação.

---

## Ensaio autorizado e executado

Na raiz, executar `python -I -B tests/migration/run.py`. O caso flows.Flows.test_backup_restore usa três bancos sintéticos descartáveis em diretório exclusivo. Nunca apontar o ensaio para uma instalação operacional.

1. Preparar usuário fictício, produtos, entrada, cabeçalho de saída e filas locais reais de teste. Manter escritas em repouso.
2. Para cada origem chamar dados.supabase.arquivos.criar_backup_estoque. A função abre origem com mode=ro, usa Connection.backup, quick_check, temporário, reserva do nome e substituição. Também funcionou para usuarios.db. Testar recusa de destino existente.
3. Fechar e reabrir a cópia. Restaurar via Connection.backup em outro caminho novo. Fechar e reabrir a restauração.
4. Nas duas versões exigir integrity_check igual a ok e foreign_key_check vazio. Comparar iterdump integral com origem, incluindo tabelas, índices, triggers, itens, históricos, usuários e todas as colunas da fila. Verificar usuário e filas pendentes explicitamente. Não imprimir dumps ou hashes de senha.
5. Encerrar os processos e deixar o diretório temporário ser removido automaticamente. Nenhuma cópia operacional ou backup persistente foi criado.

| Banco | Backup | Restauração | Verificação adicional |
|---|---|---|---|
| Hotel | Aprovado | Aprovada | Operações pendentes e conteúdo integral |
| Restaurante | Aprovado | Aprovada | Operações pendentes e conteúdo integral |
| Usuários | Aprovado | Aprovada | Registro sintético e conteúdo integral |

Cada cópia é consistente para um banco. Não há garantia de instantâneo simultâneo entre três arquivos com escritores ativos. O ensaio não simula falta de espaço, queda de energia, WAL sob carga, autenticação após restauração ou restauração remota.

## Procedimento futuro, não executado em produção

- Preservar versão executável, configuração, arquivos locais não commitados e estado da fila. Identificar raiz efetiva pelo modo fonte, empacotado ou override. Registrar versões, horários, contagens, saldos, custos, status e hashes de arquivos em manifesto protegido.
- Parar gravações e envios e confirmar conclusão das transações em todos os contextos. Gerar cópias separadas protegidas, sem sobrescrever, e validar em diretório alternativo. Testar abertura pelas versões pretendidas em cópias independentes. Verificar identidade, permissões, saldos, referências, valores e operações já confirmadas remotamente.
- Em falha de implantação, encerrar a versão nova, preservar o estado mais recente e preferir retornar ao executável anterior com dados compatíveis. Se houver incompatibilidade, interromper. Conciliar alterações posteriores, IDs, fila e confirmações externas antes de aprovar uma restauração. Nunca substituir automaticamente uma base atual por cópia antiga ou reenviar operações sem reconciliação.
- Só retomar após validar os três bancos, garantir uma única versão gravando, testar login, ambos os estabelecimentos e relatórios, registrar resultado e obter aprovação. Falha de integridade, divergência financeira ou fila inconsistente impede retomada automática.

## Fase 6 • ensaio do pacote portátil

Em 17/12/2026 foram usadas cópias em diretório temporário de EstoqueLaboratorio.exe (fundação anterior) e EstoqueLab.exe (Fase 6). O verificador executou a versão anterior, comparou a nova com o manifesto SHA-256, iniciou a nova e verificou a rejeição de --local. Após danificar exclusivamente o executável da cópia temporária nova, detectou a divergência, iniciou a versão anterior e conferiu seu manifesto. Nenhuma troca no diretório operacional. A mesma sequência também funcionou entre duas cópias do build novo.

Executar `.venv\Scripts\python.exe -I -B tests/migration/validar_pacote.py --retestar` na raiz com as duas versões presentes. O script testa a seleção da pasta íntegra. Não é um atualizador automático. As bases são descartáveis. A restauração separada dos três bancos e fila é validada por test_backup_restore com sqlite3.backup, integrity_check, foreign_key_check e comparação dos dumps. Não houve teste de conversão de dados reais.
