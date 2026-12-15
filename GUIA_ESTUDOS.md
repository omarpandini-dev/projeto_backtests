# Astra | Estudos por ativo e período

Abra o [catálogo de estudos](estudos/index.html) no navegador. Ele funciona offline. Filtre por ativo e período, abra o painel e escolha estratégias na aba **Carteira**. Cada estudo tem sua própria seleção e seu próprio saldo inicial. Ao trocar de estudo, a carteira anterior continua salva no navegador de origem.

Para organizar candidatos de vários estudos, use **Cenários → + Adicionar a Meus robôs**. A [lista de robôs](estudos/robos.html) abre em outra aba. Ao voltar ao painel, a linha exibe **✓ Adicionado** e a etapa do cadastro. Clique no indicador para abrir o registro. A marcação da carteira permanece independente.

O filtro **Robôs** separa adicionados, não adicionados e arquivados. O painel confere o Magic Number de cada combinação. Um alvo, stop ou período diferente corresponde a outro cadastro. A indicação mostra a etapa salva no navegador, sem consultar o estado de execução do MT5.

**Queda máxima (R$)** limita a queda do saldo desde o pico e **Lucro mín. (R$)** define o menor lucro após custos no período inteiro. Ambos incluem o valor informado. Por exemplo, com 200 e 500, aparecem os cenários com queda de até R$ 200 e lucro a partir de R$ 500. Deixe um campo vazio para ignorar aquele limite.

Para enviar a relação de nomes e Magic Numbers ao [Astra Monitor](mt5/monitor/LEIA-ME.md), use **Exportar para o Monitor MT5**. Essa exportação é destinada ao painel de leitura e não ativa estratégias.

Em cada cadastro, edite o nome, registre a versão e as datas do teste, atualize a etapa e use **Abrir cenário e gerar** para voltar ao cenário de origem. Um Magic Number só pode aparecer uma vez. Um cenário de outro lote com o mesmo Magic Number mantém o registro original. Arquivar só muda a etapa do cadastro. A lista não controla o MT5.

Use **Salvar cópia** para guardar as anotações em JSON. Ao trocar de computador, preserve as pastas de estudos e use **Importar cópia**. A lista fica no navegador, vinculada ao endereço de `estudos/robos.html`. A importação exige que os estudos estejam no catálogo e mantém os registros já presentes.

| Estudo pronto | Pregões | Cenários | Origem |
|---|---:|---:|---|
| [WIN M5](perfis/WIN_M5.json) | 178 | 6.840 | CSV de 5 minutos, mesmos resultados do estudo original |
| [WIN M15](perfis/WIN_M15.json) | 178 | 6.060 | Grupos completos de três candles M5 |

Ambos usam R$ 2.000 iniciais e um minicontrato por operação. O [controle consolidado](estudos/controle_estrategias.csv) registra os cenários de todos os estudos. Os resultados são simulações históricas. As carteiras somam os resultados individuais, sem limites compartilhados de margem ou capital. Não há garantia de lucro.

## Revisar uma operação no gráfico

Abra uma estratégia e, na tabela **Operações**, clique na data ou em outra parte da linha. A data é um link que também pode ser aberto em outra aba. O endereço inclui o ID da estratégia e a data naquele painel. Para abrir em outro computador, copie o painel junto e use o caminho local correspondente.

- **Operação** aproxima o gráfico do sinal e da saída. **Pregão** mostra os candles disponíveis no simulador naquele dia, até a zeragem.
- A faixa violeta destaca o candle do sinal. O círculo azul marca a entrada e o losango escuro marca a saída. As linhas indicam os preços de entrada, stop e alvo. Passe o cursor, toque ou use as setas com o gráfico em foco para ler os preços.
- Leia **Sinal**, **Entrada** e **Saída** para conferir como a regra se aplicou àquela operação. Os horários representam o início dos candles. Se o mesmo candle permitir stop e alvo, a simulação assume o stop primeiro. Na zeragem há apenas o preço de abertura.
- As setas do cabeçalho percorrem as operações na ordem da tabela, respeitando o filtro. Pressione Esc ou clique no X para voltar.

## Gerar novos períodos do WIN

Execute na raiz do projeto com Python 3.10 ou mais recente. Para gerar Excel, instale a dependência uma vez. Feche as planilhas do estudo antes de regenerá-las.

```powershell
python -m pip install openpyxl
python astra.py perfis/WIN_M5.json --periodos 5 10 15 30
```

Reabra ou atualize o catálogo. Para gerar somente HTML e CSV, use `--sem-excel`. O comando sem perfis usa WIN M5. Para executar vários perfis com seus períodos individuais, use `python astra.py perfis/WIN_M5.json perfis/WIN_M15.json`.

- `--periodos` altera a duração em minutos apenas nessa execução. Cada período precisa ser múltiplo inteiro de `minutos_fonte`. Para M1, use cotações M1. Para M3, use M1 ou M3.
- O projeto aceita 1, 2, 3, 4, 5, 6, 10, 12, 15, 20, 30, 60, 120, 180, 240, 360, 480 e 720 minutos, conforme os [períodos intradiários do MT5](https://www.mql5.com/pt/docs/constants/chartconstants/enum_timeframes). A sessão precisa comportar ao menos dois candles completos antes da zeragem. Uma sessão dentro do mesmo dia limita, na prática, os períodos longos.
- A contagem começa na abertura. Com início às 09h, a zeragem às 17h30 funciona para M30. Para H1, seria preciso escolher um horário alinhado, como 17h, e encerrar todas as janelas antes dele.
- As regras contam candles. Um canal de 12 candles cobre 60 minutos no M5 e 180 minutos no M15. Para manter os mesmos 60 minutos no M15, inclua 4 em `periodos_canal`. Algumas combinações deixam de ter sinais em períodos maiores. A simulação de stops e alvos usa o candle do período estudado.

## Cadastrar outro ativo

1. Copie [perfis/EXEMPLO.json](perfis/EXEMPLO.json) para `perfis/MEU_ATIVO.json`. Os parâmetros do exemplo são fictícios. O arquivo de cotações citado no modelo deve ser fornecido por você.
2. Coloque o CSV na raiz, por exemplo `cotacoes_meu_ativo.csv`, e defina `arquivo` como `../cotacoes_meu_ativo.csv`. Caminhos relativos partem da pasta do JSON. Use um ativo e uma periodicidade de origem por arquivo.
3. Ajuste todos os campos abaixo e salve o JSON em UTF-8. Use ponto decimal nos números do JSON, inclusive quando o CSV usa vírgula.
4. Execute `python astra.py perfis/MEU_ATIVO.json`. Veja o novo estudo no [catálogo](estudos/index.html) e confira `pregoes.csv` antes de interpretar os resultados.

O CSV deve ter cabeçalho. As cinco primeiras colunas seguem a ordem abaixo, com data e hora de **início** do candle na primeira coluna. Colunas posteriores são ignoradas. Estas linhas ilustram apenas o formato do modelo.

```csv
DataHora;Abertura;Maxima;Minima;Fechamento
2026-06-01 10:00;20,10;20,15;20,08;20,12
2026-06-01 10:01;20,12;20,14;20,05;20,09
```

| Campos do perfil | O que ajustar |
|---|---|
| `ativo`, `nome` | Código iniciado por letra maiúscula, usando A–Z, números e sublinhado. O nome aparece no painel. |
| `minutos_fonte`, `minutos` | Duração original de cada candle e duração desejada, respectivamente. |
| `formato_data`, `codificacao`, `delimitador`, `decimal` | Formato Python da data e hora, codificação do arquivo e separadores. Use preços positivos sem separador de milhar. |
| `grade`, `tick` | Use `original` para preços na grade de negociação. O tick é a variação mínima de preço, com até seis casas decimais. `ajustada_win` é específica do histórico ajustado de WIN com passo de cinco pontos. |
| `valor_ponto`, `contratos`, `capital` | Valor em reais de **um ponto inteiro** por unidade, quantidade inteira fixa por entrada e saldo inicial em reais. |
| `custo`, `estresse` | Custo de entrada e saída somadas, em reais **por unidade**, no cenário normal e no cenário de custo maior. O valor do tick e cada custo, multiplicados pela quantidade, precisam resultar em centavos inteiros. |
| `abertura`, `zeragem`, `ultimo_candle_fonte` | Horários na referência do CSV. O último campo é o início do último candle esperado na fonte. A zeragem exige um registro no horário exato. |
| `janelas` | Pares de horários inclusivos para a entrada, anteriores à zeragem. O sinal precisa estar fechado. A entrada acontece na abertura seguinte. |
| `stops`, `alvos`, `deslocamentos` | Distâncias em unidades de preço, múltiplas do tick, em ordem crescente e sem repetições. Só o deslocamento admite zero. |
| `periodos_canal` | Números inteiros de candles para os setups Canal, Falso e Abertura, em ordem crescente e sem repetição. |
| `corte` | Primeiro dia da validação em `AAAA-MM-DD` ou `auto` para separar aproximadamente 60% dos pregões para treino e 40% para validação. |

No exemplo, com tick de 0,01, valor do ponto de R$ 1 e 100 unidades, um tick movimenta R$ 1 no lote. O custo de 0,015 por unidade desconta R$ 1,50 por operação completa.

## Conferir os resultados e preservar o histórico

O motor ordena as cotações por pregão e rejeita horários duplicados. Na agregação, usa a primeira abertura, a máxima, a mínima e o último fechamento. Não preenche lacunas. Se faltar um candle antes da zeragem, aproveita somente o trecho contínuo final. Na zeragem, usa exclusivamente a abertura. O arquivo `pregoes.csv` mostra faltas, trecho utilizado e exclusões.

Cada pasta em `estudos/` corresponde a um lote identificado pelo ativo, período e hashes do CSV, do motor e do perfil efetivo. O mesmo lote pode ser regenerado sem duplicar linhas no controle. Uma mudança nos dados, no motor ou nos parâmetros gera outro lote. Use `lote` e `id` juntos ao comparar estratégias. Execute os estudos em sequência para evitar gravações simultâneas no controle.

- `perfil.json` guarda os parâmetros usados. Para reutilizá-lo, copie-o para a pasta de perfis e confira o caminho do CSV. Guarde também o CSV original.
- `lote.json` registra a identificação e as contagens. `cenarios.csv` traz a grade avaliada. `operacoes.csv` detalha os destaques.
- `painel.html` e `analise.xlsx` apresentam os resultados. A [exportação MT5](EXPORTACAO_MT5.md) leva o ativo e período do estudo. O arquivo exportado ainda exige um leitor no MT5.
- Os arquivos antigos na raiz e em `resultados/` preservam a [referência WIN M5](LEIA-ME.md). Novos resultados ficam em `estudos/`.

O motor trabalha com operações intradiárias, sessão no mesmo dia e resultados em reais, sem conversão cambial. Os critérios de seleção por treino mantêm os limites originais do WIN. Revise a adequação deles ao comparar outros ativos ou capitais. A carteira de cada painel fica restrita ao próprio estudo.
