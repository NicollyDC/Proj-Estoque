# Controle de Estoque

Sistema desktop para controle de estoque desenvolvido em Python, com interface gráfica Tkinter e banco de dados SQLite.

O sistema possui módulos independentes para diferentes estabelecimentos, permitindo que cada um mantenha seus próprios produtos, notas, movimentações e banco de dados.

## 🏢 Estabelecimentos

Atualmente o sistema possui:

* **Hotel**
* **Restaurante**

Cada estabelecimento possui seu próprio banco de dados SQLite, mantendo os dados completamente separados.

## 🛠️ Tecnologias

* Python
* Tkinter / ttk
* SQLite
* XML
* Git / GitHub
* PyInstaller

## 📁 Estrutura do projeto

```text
Proj-Estoque/
│
├── main.py
│
├── dados/
│   ├── hotel/
│   │   └── database.py
│   │
│   └── restaurante/
│       └── database.py
│
├── estoque_hotel/
│   ├── main.py
│   ├── app_state.py
│   ├── utils.py
│   ├── xml_import.py
│   ├── consulta_nfe.py
│   └── ui/
│       ├── components.py
│       ├── notas.py
│       ├── notas_detalhes.py
│       ├── produtos.py
│       ├── saidas.py
│       ├── saida_detalhes.py
│       └── relatorios.py
│
├── estoque_restaurante/
│   ├── main.py
│   ├── app_state.py
│   ├── utils.py
│   ├── xml_import.py
│   └── ui/
│       ├── components.py
│       ├── notas.py
│       ├── notas_detalhes.py
│       ├── produtos.py
│       ├── saidas.py
│       ├── saida_detalhes.py
│       └── relatorios.py
│
├── .gitignore
└── ControleEstoque.spec
```

## 📦 Funcionalidades

### Produtos

* Cadastro de produtos
* Código interno
* Nome
* Unidade
* Estoque mínimo
* Finalidade
* Ativação/inativação de produtos

### Notas fiscais

* Cadastro e importação de notas fiscais
* Importação de itens através de XML
* Armazenamento da chave de acesso da NF-e
* Vinculação de produtos do fornecedor aos produtos internos
* Controle de fator de conversão

O XML da NF-e é utilizado durante a importação, mas não é armazenado permanentemente no banco de dados.

### Controle de estoque

O estoque é calculado a partir das entradas e saídas registradas no sistema.

As movimentações consideram:

* Quantidade recebida
* Fator de conversão
* Quantidade em estoque
* Valor total
* Valor unitário
* Saídas realizadas

### Custo médio

O sistema utiliza custo médio ponderado para determinar o valor unitário das saídas.

O custo utilizado em uma saída é registrado junto à movimentação, preservando o histórico mesmo quando o custo médio do estoque muda posteriormente.

### Saídas

Permite registrar movimentações de:

* Perda
* Uso e consumo
* Venda

O sistema impede a realização de uma saída superior ao estoque disponível.

### Relatórios

Possui relatórios de movimentação e estoque com filtros por:

* Semana
* Mês
* Ano
* Tipo de movimentação
* Produto

## 📦 Dependências Python

Instale as dependências no mesmo Python usado para iniciar o sistema (Python 3.14):

```powershell
py -3.14 -m pip install -r requirements.txt
py -3.14 main.py
```

Se o comando `py -3.14` não estiver disponível, use o executável completo do Python 3.14:

```powershell
& "$env:LOCALAPPDATA\Programs\Python\Python314\python.exe" -m pip install -r requirements.txt
& "$env:LOCALAPPDATA\Programs\Python\Python314\python.exe" main.py
```

## Ambiente local do Supabase

A configuração é opcional e ainda não conecta o login ou a sincronização do aplicativo ao Supabase. Para preparar o ambiente local:

1. Instale e inicie o Docker Desktop. No Windows, também é necessário WSL 2 ou outro backend compatível.
2. Instale a CLI em uma pasta de ferramentas do usuário, fora das dependências do projeto:

   ```powershell
   npm install --prefix "$env:LOCALAPPDATA\ProjEstoqueToolchain" --no-save --package-lock=false supabase
   npm install --global deno
   ```

3. Copie `.env.example` para `.env`.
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

## 🧾 NF-e

A importação de NF-e utiliza a chave de acesso de 44 dígitos para consultar os dados da nota.

Cada estabelecimento possui validação própria do destinatário, evitando que notas destinadas a outro estabelecimento sejam importadas para o banco incorreto.

Os dados dos dois estabelecimentos são mantidos separados.

## Executável Windows

Instale as dependências de build e gere o pacote em uma pasta:

```powershell
python -m pip install -r requirements-build.txt
python -m PyInstaller --noconfirm --clean ProjEstoque.spec
```

O executável ficará em `dist/Proj-Estoque/Proj-Estoque.exe`. Distribua a pasta completa `dist/Proj-Estoque`, não apenas o arquivo `.exe`.

No executável, os bancos ficam em `%LOCALAPPDATA%\Proj-Estoque\dados`, separados dos arquivos do programa para sobreviver a atualizações. Os bancos não são embutidos no pacote. Para esta máquina, copie os bancos existentes para essa pasta antes do primeiro uso; em um novo computador, o aplicativo cria bancos locais vazios e permite cadastrar o primeiro administrador.

A sincronização com Supabase ainda não está conectada ao login ou à fila local. Portanto, cada instalação do executável opera somente com seus bancos SQLite locais até a integração remota ser concluída. Não distribua cópias dos bancos atuais para vários computadores como forma de sincronização.

## 🚧 Próximos passos

O projeto está sendo desenvolvido de forma incremental.

Entre os próximos recursos planejados estão:

* Sistema de login e controle de acesso
* Registro de operações
* Sessões de usuário
* Sincronização com banco de dados em nuvem
* Controle de alterações
* Integração mais completa com serviços fiscais
* Melhorias na distribuição do aplicativo

## 👩‍💻 Desenvolvimento

Projeto desenvolvido por **Nicolly Dias Cruz**.

GitHub:

**NicollyDC/Proj-Estoque**
