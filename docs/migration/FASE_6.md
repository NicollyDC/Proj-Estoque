# Preparação de homologação • 17/12/2026

## Executar localmente

Na raiz do projeto, abrir `.venv\fase6\Homologacao\EstoqueLab.exe`. Manter a pasta `_internal` ao lado do executável. Usar o usuário laboratorio e a senha de uso temporário mostrada na abertura. A senha muda ao reiniciar. Apenas dados sintéticos, descartados ao sair. Usar XML fictício. Para verificação sem interação no PowerShell:

```powershell
$processo = Start-Process -FilePath ".\.venv\fase6\Homologacao\EstoqueLab.exe" -ArgumentList "--verificar" -Wait -PassThru -WindowStyle Hidden
$processo.ExitCode
```

Resultado esperado 0 após autenticação, seleção de Hotel, carga do Gerencial e encerramento. O parâmetro --local é rejeitado com saída 2. A verificação não envia eventos de sincronização nem consulta serviços.

## Compilação e integridade

Windows, Python 3.14.7, PyInstaller 6.22.3, PySide6 e Shiboken 6.10.2, requests 2.34.2. pip check sem dependências quebradas. Usar um ambiente virtual em checkout de desenvolvimento limpo com as dependências do projeto e requirements-qt-build.txt. Os scripts não substituem um pacote existente. Manter a versão anterior de laboratório em .venv/qt-dist/EstoqueLaboratorio para o teste de atualização.

```powershell
.\.venv\Scripts\python.exe -I -B tests/migration/empacotar.py
.\.venv\Scripts\python.exe -I -B tests/migration/validar_pacote.py
```

Usar somente a pasta Homologacao validada. Não distribuir a saída intermediária dist. O formato portátil onedir mantém as bibliotecas dinâmicas separadas. Foram excluídos plugins de teclado virtual e PDF e bibliotecas não necessárias ao fluxo. 209 arquivos, 99,32 MiB, manifesto SHA-256 em .venv/fase6/manifesto.json. Executável desta compilação:

`f29bec2bd35ae4ec920f29db1eaaf3495398439730ac20dc0123ed1953070eaa`

Inspeção dos arquivos por extensão, conteúdo do zip da biblioteca padrão e módulos Python incorporados. Nenhum banco, .env ou arquivo de credenciais encontrado. O PEM é o conjunto de certificados públicos do certifi. Senha ativa gerada em memória. O manifesto local permite detectar diferenças e não equivale a assinatura digital. [Recuperação](ROLLBACK.md).

## Licenças e distribuição

Os metadados de PySide6 Essentials declaram opções LGPLv3, GPLv2 e GPLv3. DLLs Qt6 presentes na pasta final incluem Core, Gui, Widgets, Svg e Network. Antes de distribuir, revisar as licenças de cada módulo e dependência, incluir textos e avisos aplicáveis, garantir as condições de substituição das bibliotecas e providenciar fontes correspondentes ou oferta válida conforme a modalidade escolhida. Avaliar licença comercial se necessário. Este protótipo interno não está liberado para distribuição.

- [Qt for Python — licenças](https://doc.qt.io/qtforpython-6/licenses.html)
- [Obrigações apresentadas pelo Qt](https://www.qt.io/development/open-source-lgpl-obligations)

## Checklist manual

- [ ] Conferir a [galeria](TABELAS_6.html) e os dois estabelecimentos com dados fictícios.
- [ ] Testar administradores e operadores, logout, sessão restrita e alternância enquanto há carregamento.
- [ ] Conferir Tab, Shift+Tab, Enter, Escape, foco, leitor de tela e textos longos em monitores reais a 100%, 150% e 200%.
- [ ] Comparar cadastros, ajustes, XML, vínculos, entradas, saídas e históricos com o Tkinter. Conferir saldos, custos e fila offline.
- [ ] Imprimir relatórios curtos e longos em A4 paisagem. Verificar margens, cabeçalhos, rodapés e valores.
- [ ] Testar Windows limpo sem Python, antivírus, reinicialização e execução ao longo de um turno.
- [ ] Confirmar recuperação em cópias protegidas, assinatura e licenciamento antes de autorizar distribuição.

Escrita operacional, distribuição e retirada do Tkinter exigem decisões posteriores. A Fase 7 não foi iniciada.
