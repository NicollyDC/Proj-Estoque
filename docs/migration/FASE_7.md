# Interface oficial • 17/12/2026

A Fase 7 foi autorizada antes do início de uso operacional. Os registros anteriores documentam o percurso da migração. Para comandos vigentes consulte o [README](../../README.md). O código e o pacote usam exclusivamente Qt Widgets.

## O que mudou

- `main.py` delega a `apresentacao.__main__`. Por padrão abre a raiz persistente. O cadastro do primeiro administrador passa pelo serviço de usuários, que revalida a ausência de contas na transação. Não há acesso automático ou senha inicial fixa.
- `--demo` inicia sessão de laboratório em uma raiz temporária exclusiva. A autenticação usa uma senha aleatória gerada em memória. `--verificar` usa o mesmo isolamento e termina após autenticação, dashboard e Gerencial. Nenhum parâmetro de demonstração seleciona o diretório local.
- Os 21 módulos de qt_lab foram incorporados a apresentacao. A pasta anterior deixou de fazer parte da aplicação. A navegação e os controles de escrita usam o mesmo serviço nos dois estabelecimentos com caminhos e contextos distintos.
- Foram retirados login.py, as telas e utilitários gráficos de ui, front, main e subpastas ui dos estabelecimentos, marcadores de alteração sem persistência, reexportações de XML e utilitários duplicados. O cadastro de usuários agora usa o serviço compartilhado. AgendaQt substitui AgendaTk. Os arquivos config.py e o ícone de ui/assets continuam necessários.
- ControleEstoque.spec e os dois arquivos requirements-qt foram substituídos por ProjEstoque.spec e requirements comuns. O pacote não usa Pillow ou Tcl/Tk. Os comandos históricos de comparação Tk constam no arquivo de recuperação.

## Equivalência e limites

A validação inclui cadastro e alteração auditada, prévia de conversão, ajustes, notas, criação rápida, XML, saídas com recusa e confirmação de custo, seleção e troca de contexto, relatório gerencial e detalhado, filtros, impressão HTML, navegação e rolagem. Os testes de fluxo fiscal usam XML sintético, inclusive para o transporte simulado. No modo persistente a consulta externa permanece desativada. Fila e registro de operações persistem localmente. Não há sincronização entre computadores.

A validação automatizada não substitui a avaliação da impressão física, do uso ao longo de turnos completos, da acessibilidade por usuários finais ou de uma máquina Windows limpa sem ferramentas de desenvolvimento. A compilação não é assinada.

## Pacote e licenciamento

Windows, Python 3.14.7, PySide6 e Shiboken 6.10.2, PyInstaller 6.22.3, requests 2.34.2. Pasta portátil com Qt6Core, Gui, Network, Svg e Widgets em DLLs separadas. O validador confere o conteúdo do pacote, o arquivo Python incorporado e os hashes. Usar o diretório final validado em dist, não o intermediário em .venv.

Os metadados de PySide6 Essentials oferecem LGPLv3, GPLv2 ou GPLv3. Antes de distribuição externa, revisar todos os componentes e licenças, preparar avisos, textos integrais, fontes correspondentes ou oferta válida e garantir a possibilidade de substituir as bibliotecas conforme a modalidade adotada. Referências [Qt for Python](https://doc.qt.io/qtforpython-6/licenses.html) e [obrigações do Qt](https://www.qt.io/development/open-source-lgpl-obligations).

## Continuidade

Consultar [testes](TEST_REPORT.md), [desempenho](BENCHMARKS.md) e [recuperação](ROLLBACK.md). A consolidação técnica não representa aprovação humana de implantação ou distribuição.

## Consolidação do código

A interface oficial é exclusivamente PySide6. Os arquivos de identificação fiscal ficam na máquina, fora da árvore publicada e do pacote. O aplicativo lê os valores locais sem executar os arquivos. A importação continua validando o destinatário. A demonstração e os testes usam identificadores fictícios. Os bancos já presentes no histórico exigem controle de acesso ao repositório. A retirada do rastreamento não apaga versões publicadas. O estado de integração deve ser conferido nas referências Git, separadamente da conclusão técnica.
