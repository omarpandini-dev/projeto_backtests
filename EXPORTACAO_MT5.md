# Carteira do Astra para MT5

Para gerar um Expert Advisor do cenário aberto, consulte o [guia do robô individual](mt5/LEIA-ME.md). A exportação CSV da carteira continua separada.

Abra o painel do ativo e período no [catálogo](estudos/index.html), marque os cenários e escolha **Carteira → Exportar estratégias para MT5**. O navegador baixa `Astra_MT5.csv` com uma linha por ID marcado, inclusive os ocultos pela busca. Para mudar a carteira, altere as marcações e exporte novamente.

O CSV contém configurações para um futuro Expert Advisor que leia o formato Astra v1. O botão não instala um robô, não configura a conta e não envia ordens. O arquivo não é um preset nativo `.set`.

## Formato Astra v1

O arquivo usa UTF-8 sem BOM, campos ASCII sem aspas, ponto e vírgula como separador, quebras CRLF e uma linha de cabeçalho. Todos os horários têm o formato `HH:MM`. O futuro leitor deverá conferir o cabeçalho e a versão antes de aceitar a carteira.

| Campo | Interpretação |
|---|---|
| `versao` | 1 |
| `lote` | Identificador do conjunto de cotações, simulador e perfil |
| `id` | Identificador do cenário no controle de estratégias |
| `magic` | Inteiro positivo fixo para o ID da estratégia neste catálogo. É calculado a partir dos primeiros 10 dígitos hexadecimais do SHA-256 de `astra:<ativo>:<periodo>:` (por exemplo, `astra:WIN:M5:`) concatenado ao ID, convertido para inteiro e somado a 1. |
| `ativo_base`, `periodo` | Código do ativo e período do perfil, como WIN e M15. O símbolo negociável, incluindo eventual vencimento, deve ser definido separadamente. |
| `padrao`, `parametro` | Regra e parâmetro conforme a tabela abaixo |
| `sentido` | `direto` usa o sinal da regra. `inverso` troca compra por venda e vice-versa. |
| `inicio`, `fim` | Janela inclusiva de entrada, nos horários das cotações. A conversão para o relógio do servidor depende da corretora. |
| `zeragem` | Horário de saída obrigatória do simulador |
| `stop_pontos`, `alvo_pontos` | Distâncias em unidades de preço do ativo, com ponto decimal quando necessário, medidas desde a entrada. Não são quantidades de ticks. |
| `contratos` | Quantidade por entrada |
| `max_operacoes_dia` | Uma entrada por dia por estratégia |
| `entrada` | `abertura_seguinte` usa a abertura após o primeiro sinal fechado que permita entrar na janela. |

## Significado de parametro

| Padrão | Unidade ou convenção |
|---|---|
| Cor, Engolfo | 1 identifica a regra padrão. O engolfo também consulta o candle anterior. |
| Sequencia | Número de candles consecutivos |
| Abertura | Número de candles iniciais a partir da sessão |
| Canal, Falso | Número de candles anteriores ao candle de sinal |
| Pavio | Percentual mínimo da amplitude |
| Deslocamento | Distância mínima em pontos que precisa ser ultrapassada desde a abertura da sessão |
| Bollinger | Janela de 20 fechamentos do pregão, incluindo o sinal, com dois desvios-padrão populacionais |

As regras completas estão em `backtest.py`, nas funções `sinal`, `entradas` e `executar`. A lista exportada não estabelece prioridade, margem compartilhada, política de sobreposição ou limites de risco da conta. O Magic Number distingue as estratégias do catálogo e pode coincidir com o de outros robôs externos.

Guarde o `perfil.json` do lote junto da exportação. O CSV v1 não inclui todos os parâmetros da sessão e do cálculo financeiro. Um futuro leitor deve conferir também esses parâmetros antes de reproduzir as regras. Duas configurações com o mesmo ativo, período e ID compartilham o Magic Number mesmo em lotes diferentes.

## Leitura futura

Uma opção para o leitor MQL5 é usar `FileOpen("Astra_MT5.csv", FILE_READ|FILE_CSV|FILE_ANSI, ';', CP_UTF8)` na pasta de arquivos do terminal. Verifique os campos e as duplicidades antes de carregar a configuração. Consulte a [referência de FileOpen](https://www.mql5.com/pt/docs/files/fileopen) e o [campo magic de MqlTradeRequest](https://www.mql5.com/pt/docs/constants/structures/mqltraderequest).
