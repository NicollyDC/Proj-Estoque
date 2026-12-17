# Inventário funcional da Fase 0

## Fase 7

Os fluxos Qt descritos nas etapas 4.1–4.9 são os fluxos oficiais, incluindo escrita local. O administrador inicial é cadastrado no primeiro uso. As operações remotas continuam desativadas. A consulta por chave em demonstração usa resposta XML fornecida localmente. Ver [estado vigente](FASE_7.md).

---

Implementado significa caminho identificado em código. A homologação no computador de produção permanece separada. Caminhos ui internos valem para ambos os estabelecimentos, salvo indicação.

| Área | Implementado | Parcial ou limite | Evidência |
|---|---|---|---|
| Acesso | Login local, criação do primeiro administrador, logout, sessão, seleção e alternância de estabelecimento | Auth Supabase só em modo de teste | login.py, sessao.py, main.py, ui/janela_estoque.py |
| Administração | Cadastro, ativação, desativação, redefinição de senha, perfis geral, local e operador | Permissões explícitas para usuários, preço e destinação. Cobertura de movimentações limitada | ui/usuarios.py, sessao.py |
| Painel | Totais, baixo estoque, zerados, prioridades e atividades | Revalidar atualização ao retornar | estoque_hotel/ui/dashboard.py |
| Produtos | Cadastro, edição, inativação, exclusão, mínimo, pesquisa, paginação, preço, destinação, justificativa e históricos | Fornecedores são atributos e vínculos. Unidades são campos e fatores | ui/produtos.py, dados/servicos_produtos.py |
| Estoque | Inicial, conversão, saldo, custo unitário, ajuste com motivo, histórico e responsável | Inventário é motivo de ajuste. Contagem múltipla sem fluxo confirmado | dados/estoque.py, ui/produtos.py |
| Entradas | Nota manual, cabeçalho, itens, faturamento, criação rápida, XML de arquivo ou bytes, consulta online, validação de CNPJ, chave e vínculo fornecedor/código | Duplicidade depende da chave informada. Cabeçalhos vazios não provam ciclo formal de rascunho | ui/notas.py, ui/notas_detalhes.py, consulta_nfe.py, xml_import.py |
| Saídas | Responsável, tipo perda, consumo ou venda, saldo local, subtotal, edição e exclusão | Exclusão física disponível. Estorno compensatório auditado sem confirmação | ui/saidas.py, ui/saida_detalhes.py |
| Relatórios | Estoque, seleção de relatórios, Gerencial, Compras e Saídas, dia, 24 meses, 10 anos, detalhamento por produto, fluxo individual, filtros, HTML A4 | Impressão física depende do navegador. Exportação Excel/PDF nativa sem confirmação | ui/relatorios.py, ui/relatorio_gerencial.py, ui/dashboard.py |
| Offline | SQLite separado, usuários locais, fila, indicadores, lotes, retentativas, conflitos e recuperação de interrupção | Operações locais registradas como DML. Conector remoto do desktop pendente | dados/sync.py, ui/sidebar.py |
| Nuvem | Código cliente Auth/RPC, migrações, Edge Functions, preparação de arquivos, resumo de notas e cópia SQLite | Implantação, upload automático e restauração integral não comprovados | dados/supabase, supabase/migrations, supabase/functions |

## Planejado ou sem confirmação operacional

Qt, sincronização bidirecional, atualização entre dispositivos, aprovação e bloqueio remoto no desktop, criptografia integral SQLite e chave de recuperação, múltiplas contagens, estornos compensatórios, telemetria, monitoramento de espaço, backup automático em nuvem e cadastros independentes de unidades e fornecedores. A ausência de confirmação não autoriza implementar essas funções. XML online e nuvem exigem conexão, enquanto o núcleo local funciona offline.

## Disponibilidade no PySide6 temporário • 4.5–4.9

| Fluxo | Disponível para avaliação | Limite |
|---|---|---|
| Produtos | Cadastro, edição, destinação, preço, fator, custo-base, estoque inicial, ajuste justificado, exclusão ou inativação | Histórico nos registros de auditoria |
| Notas | Busca, cabeçalho, faturamento, itens, edição, exclusão, vínculos, produto novo, XML e consulta por chave em worker | Resposta XML de teste, sem provedor real |
| Saídas | Perda, uso e consumo, venda, edição de cabeçalho, itens, exclusão, saldo, custo, relatório HTML | Sem estorno ou revalorização |
| Administração | Listagem, criação por perfil e estabelecimento, redefinição de senha, ativação e desativação | Mantidas as proteções do serviço e o escopo administrativo |
| Sincronização | Indicador, atualização ao clicar, fila, falha, tentativas e conflitos | Nenhum envio remoto |

A4 e formatação seguem os relatórios existentes. A conferência física e a equivalência visual ainda dependem de avaliação humana.
