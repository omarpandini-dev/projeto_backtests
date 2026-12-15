# Astra | Metodologia dos estudos WIN

Consulte o [catálogo](estudos/index.html), o [controle consolidado](estudos/controle_estrategias.csv) e as [instruções de atualização](GUIA_ESTUDOS.md).

A fonte dos perfis WIN é a série mensal WIN$N do MT5 em [data/win/](data/win/). O painel M5 usa as barras da fonte e o M15 reúne grupos completos de três barras. Os dois perfis utilizam R$ 2.000 iniciais e um minicontrato. Os resultados históricos não garantem lucro futuro.

## Como funciona a simulação

- Os preços são validados na grade de cinco pontos. A abertura das 17h30 serve para zeragem. Consulte a auditoria de sessões em `pregoes.csv` na pasta de cada lote.
- Sinais usam candles já fechados. Somente o primeiro sinal de cada janela gera uma entrada por dia em cada cenário. Sem preço médio, aumento de lote ou posição de um dia para o outro. A entrada usa a próxima abertura. O custo de R$ 3 por operação completa é uma hipótese de R$ 2 de deslizamento total e R$ 1 de taxas. É debitado do resultado sem mudar os gatilhos. O estresse usa R$ 6 totais. Sem IR, margem específica da corretora, fila de ordens ou liquidação compulsória.
- Stop no toque. Em gap adverso além do stop, saída na abertura. Para crédito no alvo, o preço precisa ultrapassá-lo por pelo menos 5 pontos. Gap favorável além desse limite paga só o alvo. Se ambos forem possíveis no mesmo candle, após verificar a abertura, vale o stop. A zeragem usa a abertura das 17h30. A hora de um alvo ou stop identifica o candle e não o segundo da execução.
- A conta para se o saldo antes de uma entrada for menor que o stop em reais mais o custo. Os números dessas linhas cobrem apenas o trecho operado. A conta de estresse é independente. A queda máxima é a maior distância desde um pico de saldo realizado. A maior queda percentual pode ocorrer em outro momento. A perda durante uma operação aberta pode ser maior.
- O filtro de treino exige pelo menos 45 operações, lucro, queda de até R$ 700 e resultado positivo em ao menos dois dos três blocos sucessivos do treino. Para cada combinação calculamos lucro de treino dividido por (200 + queda de treino), em reais. A nota é a média entre essa razão e sua mediana na vizinhança da grade de alvos e stops, incluindo a própria combinação e os valores imediatamente adjacentes em cada eixo. Escolhemos a maior nota elegível. As hipóteses de custo, a divisão temporal, os filtros e a grade foram decisões deste estudo.

## Leitura do controle

Cada identificador registra padrão, parâmetro, minutos inicial e final desde meia-noite, sentido D ou I, stop e alvo em pontos. O sentido direto segue a indicação abaixo. O inverso a troca. Os horários das colunas `das` e `ate` são inclusivos e se referem à entrada.

| Padrão | Parâmetro e indicação direta |
|---|---|
| Cor | Direção do corpo do candle. Ignora corpo zero. |
| Sequencia | Direção de 2, 3 ou 4 candles consecutivos com corpo de mesmo sinal. |
| Engolfo | Alta se abre na mínima anterior ou abaixo e fecha acima da máxima anterior. Baixa no espelho. |
| Canal | Direção do fechamento fora da máxima ou mínima dos 3, 6 ou 12 candles anteriores. |
| Falso | Reversão se a cotação supera só um extremo do canal e volta a fechar dentro dele. |
| Abertura | Direção do cruzamento por fechamento de um extremo dos primeiros 3, 6 ou 12 candles das 09h00 em diante. |
| Pavio | Contra o pavio que represente ao menos 60% ou 75% da amplitude. |
| Bollinger | Direção do fechamento além de dois desvios-padrão populacionais da média de 20 fechamentos. Recalculado só no dia, incluindo o candle de sinal. |
| Deslocamento | Direção do fechamento em relação à abertura das 09h00, com distância superior a 0, 300 ou 600 pontos. |

A grade combina stops de 150, 250, 350, 500 e 700 com alvos de 200, 350, 500, 750, 1.000 e 1.500. Janelas de entrada de 09h05 a 09h55, 10h00 a 11h55, 12h00 a 13h55, 14h00 a 15h55, 16h00 a 17h00 e 09h05 a 17h00. Combinações de sinal e janela sem nenhuma ocorrência não geram linhas.
