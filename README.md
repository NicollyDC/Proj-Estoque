# Proj-Estoque

Aplicação desktop Windows de Nicolly Dias Cruz para controle local de estoque do Hotel e do Restaurante. A interface oficial é PySide6 com Qt Widgets. Os dois estabelecimentos mantêm arquivos SQLite independentes e compartilham autenticação local.

## Execução

O ícone usado por `ProjEstoque.spec` fica em `apresentacao/assets/`. Preserve os diretórios locais `estoque_hotel/` e `estoque_restaurante/` com as configurações fiscais. Consulte o [registro da limpeza](docs/migration/FASE_8.md) antes de descartar arquivos locais.

Use Python 3.14 e PowerShell na raiz do projeto. Ambiente validado com Python 3.14.7 e PySide6 6.10.2.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py --demo
```

- **Demonstração** — `python main.py --demo` cria dados temporários, informa a senha aleatória e descarta o diretório ao sair.
- **Operação** — `python main.py` abre os bancos persistentes. No primeiro acesso a uma base de usuários vazia, crie o administrador geral. Não há senha padrão. Use as credenciais cadastradas para entrar e escolha o estabelecimento.
- **Verificação** — `python main.py --verificar` executa login e relatório com dados temporários e encerra com código 0 em caso de sucesso.

Os comandos abreviados pressupõem o ambiente virtual ativado. No Windows, o executável `dist\ProjEstoque-Qt\ProjEstoque.exe` aceita os mesmos argumentos. Preserve a pasta completa, inclusive `_internal`.

## Onde ficam os dados

A variável PROJ_ESTOQUE_DATA_DIR tem prioridade. Sem ela, o código-fonte usa a pasta dados do projeto e o executável usa `%LOCALAPPDATA%\Proj-Estoque\dados`. Os caminhos relativos são `hotel/estoque.db`, `restaurante/estoque.db` e `usuarios/usuarios.db`. Executar sem argumentos pode criar ou atualizar os bancos locais. Não há cópia automática entre essas raízes.

Para desenvolvimento persistente, use uma pasta nova e exclusiva no processo de teste.

```powershell
$env:PROJ_ESTOQUE_DATA_DIR = Join-Path $env:TEMP ([guid]::NewGuid().ToString())
.\.venv\Scripts\python.exe main.py
```

## Funcionalidades e limites

Cadastro de produtos, conversões, ajustes, entradas, vínculos de fornecedores, importação de XML, saídas, administração, dashboard e relatórios com impressão HTML A4. A fila de sincronização registra operações locais. Não há envio remoto ativo. A consulta por chave usa uma resposta XML de teste somente na demonstração. Na operação use Importar XML.

## Configuração fiscal privada

Os arquivos locais `estoque_hotel/config.py` e `estoque_restaurante/config.py` ficam fora do Git e do pacote. A instalação nesta árvore mantém a leitura da constante CNPJ_ESTABELECIMENTO como texto de 14 dígitos. Em uma instalação separada use as variáveis PROJ_ESTOQUE_CNPJ_HOTEL e PROJ_ESTOQUE_CNPJ_RESTAURANTE, que têm prioridade, ou as mesmas subpastas junto ao executável fora de dist. Na ausência de identificação, a importação fica bloqueada. O modo de demonstração usa identificadores fictícios.

## Estrutura

- `main.py` e `apresentacao/` — inicialização, sessão, telas, workers, modelos e tema.
- `dados/` — serviços de aplicação, regras de estoque, autenticação, persistência, auditoria e sincronização.
- `relatorios/` — consultas, transformações, cálculos e HTML compartilhados.
- `estoque_hotel/config.py` e `estoque_restaurante/config.py` — identificação fiscal.
- `tests/migration/` — laboratório descartável com proteção contra bancos externos e rede.
- `docs/migration/` — decisões, resultados e procedimentos de recuperação.

## Regressão e build

```powershell
.\.venv\Scripts\python.exe -I -B tests/migration/run.py
.\.venv\Scripts\python.exe -I -B tests/migration/run.py qt
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
.\.venv\Scripts\python.exe -I -B tests/migration/empacotar.py
.\.venv\Scripts\python.exe -I -B tests/migration/validar_pacote.py
```

Faça o build em uma área limpa. O validador cria uma pasta nova e preserva as anteriores. Para rever a versão já gerada, use `validar_pacote.py --retestar`. Consulte [Fase 7](docs/migration/FASE_7.md) antes de distribuir e [recuperação](docs/migration/ROLLBACK.md) antes de substituir uma versão.

## Ambiente local do Supabase

A configuração é opcional e ainda não conecta o login ou a sincronização do aplicativo ao Supabase. Para preparar o ambiente local:

1. Instale e inicie o Docker Desktop. No Windows, também é necessário WSL 2 ou outro backend compatível.
2. Instale a CLI em uma pasta de ferramentas do usuário, fora das dependências do projeto:

   ```powershell
   npm install --prefix "$env:LOCALAPPDATA\ProjEstoqueToolchain" --no-save --package-lock=false supabase
   npm install --global deno
   ```

3. Crie um arquivo local `.env`.
4. Execute a CLI local e consulte o estado:

   ```powershell
   $env:SUPABASE_TELEMETRY_DISABLED = "1"
   $env:SUPABASE_NO_UPDATE_NOTIFIER = "1"
   $supabase = "$env:LOCALAPPDATA\ProjEstoqueToolchain\node_modules\.bin\supabase.cmd"
   & $supabase start
   & $supabase status
   ```

5. Copie somente a chave pública `anon` local para `SUPABASE_ANON_KEY` no arquivo `.env`.

O cliente Python lê `.env` a partir da pasta raiz do projeto; variáveis definidas no Windows têm prioridade. Não compartilhe o conteúdo de `.env` nem coloque chaves `service_role` ou `secret` nele. A função administrativa também exige Deno para execução local. Se o Docker solicitar a ativação de um recurso do Windows, faça essa alteração em um terminal de administrador e reinicie o computador quando puder.

Esta preparação usa somente a instância local. Não execute `supabase link` ou `supabase db push` para um projeto remoto durante esta etapa.
