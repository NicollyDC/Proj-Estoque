# Limpeza pós-migração

O ponto de entrada continua sendo `main.py`. O único recurso rastreado em `ui` passou a `apresentacao/assets`. Os diretórios dos estabelecimentos ainda fornecem configurações a `dados/fiscal.py`.

## Código e dependências

A busca em fontes, testes, referências indiretas e documentação não encontrou consumidores dos quatro auxiliares removidos. As consultas de compras e saídas usam `totais_por_periodo` para a tela e a impressão. A prévia textual fixa foi substituída pela tabela e pelo HTML de posição. Produtos e saídas já consultam o saldo pelo SQL compartilhado nos serviços.

Foram mantidos `ler_xml_nfe` (leitura por caminho), `consultar_nfe`, `resumir_notas` e `configure_sync_transport` como pontos de entrada para importação e integrações. PySide6, requests e PyInstaller seguem necessários. O pacote de homologação da fase 6 participa do teste de retorno.

## Dados e recuperação

Em build, 16 conjuntos de smoke/clean continham apenas tabelas vazias ou metadados de sincronização. Foram descartados os 48 bancos desses conjuntos. Os conjuntos debug_smoke_data e visual_smoke_data continham usuários e ficaram preservados. A origem dos seis bancos de varredura e dados-validacao e dos dois em tests/visual_clone é inconclusiva. Preservar esses arquivos e os três persistentes em dados. As bases sintéticas da suíte são temporárias.

Os oito ZIPs anteriores têm manifestos válidos e representam estados distintos. O bundle local da migração exige a base aef11ef. O ZIP main-ca33081 em .recovery-1b contém a versão consolidada e tem manifesto SHA-256 próprio. Para recuperar, confira os hashes antes de extrair em diretório vazio e siga [ROLLBACK](ROLLBACK.md). O arquivo de fontes não substitui backup dos dados. Mantenha o pacote anterior com seu manifesto até validar o novo.

Em `Qt-recuperacao.zip`, copie o conteúdo de `comum/` para uma pasta vazia e acrescente o conteúdo de **uma** variante, `Qt-ca33081/` ou `Qt-antes-main/`. Compare os 209 caminhos relativos e hashes SHA-256 com o JSON homônimo antes de executar. As duas variantes compartilham 207 arquivos. O pacote anterior à migração permanece separado em `Tk-antes-main/`.

## Validação

Passaram 146 testes gerais e 20 testes Qt por escala (100%, 150%, 200%). O verificador isolado do código retornou zero. O validador do novo pacote conferiu 209 arquivos, módulos, inicialização, detecção de dano e retorno à versão de homologação. O Windows manteve arquivos bloqueados na pasta antiga `dist/Proj-Estoque`. Use exclusivamente `dist/ProjEstoque-Qt`.
