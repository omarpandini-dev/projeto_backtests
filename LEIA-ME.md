# Mini-índice em 5 minutos | Estudo de 27/03 a 11/12/2026

A simulação começou com **R$ 2.000** e usou **1 WIN**. O lote `4a8227de-6f1e6efd` reúne 6.840 combinações. Houve lucro após custos em 1.649 e lucro em ambos os recortes em 667. As variações compartilham sinais e podem repetir as mesmas operações. Essas contagens não estimam a chance de sucesso no futuro.

## O que o período mostrou

| Critério de escolha | Até 31/08 | Desde 01/09 | Lucro | Saldo | Maior queda em reais | Pior sequência |
|---|---:|---:|---:|---:|---:|---:|
| Maior lucro histórico | R$ 3.947 | R$ 2.227 | R$ 6.174 | R$ 8.174 | R$ 1.243 | 8 perdas |
| Melhor nota no treino | R$ 3.516 | −R$ 890 | R$ 2.626 | R$ 4.626 | R$ 1.334 | 5 perdas |
| Maior lucro com filtro de queda | R$ 1.051 | R$ 867 | R$ 1.918 | R$ 3.918 | R$ 413 | 3 perdas |

**Apenas a segunda linha foi escolhida usando exclusivamente os primeiros 108 pregões.** Ela perdeu dinheiro nos 70 seguintes. Para as outras duas, os resultados de setembro a dezembro influenciaram a seleção. O teste dessas hipóteses exige novas datas. Explorar milhares de variantes aumenta a chance de encontrar resultados bons por acaso. Não há garantia de lucro. A [CVM discute os riscos do day trade](https://www.gov.br/investidor/pt-br/educacional/publicacoes-educacionais/cadernos/caderno-cvm-15-day_trade.pdf/%40%40display-file).

### Maior lucro histórico

1. Observar o primeiro candle disponível com fechamento diferente da abertura. Comprar se fechar em alta ou vender se fechar em baixa, na abertura do próximo candle, entre 09h05 e 17h00. Em 172 de 178 dias a entrada foi às 09h05.
2. Usar alvo de 1.500 pontos e stop de 700 pontos, ambos contados a partir da entrada. Sem gap, correspondem a ganho de R$ 297 ou perda de R$ 143 após custo. Essa perda equivale a 7,15% da conta inicial.
3. Encerrar o que estiver aberto às 17h30. Não reentrar no dia.

Foram 75 ganhos e 103 perdas. O lucro bruto de R$ 6.708 caiu para R$ 6.174 após R$ 534 de custos. O menor saldo foi R$ 1.222. Março e dezembro, ambos parciais, perderam R$ 239 e R$ 407. Nos 173 dias completos, o lucro foi de R$ 5.819. Com custo de R$ 6 em todos os dias, foi de R$ 5.640. Atrasar a entrada um candle, mantendo a direção e o custo de R$ 3, reduziu o lucro para R$ 4.884.

### Escolha pelo treino

A mesma regra com alvo de 500 pontos venceu a seleção no treino. Acertou 65,73% no período todo, contra 42,13% no cenário anterior. Cada alvo gerou apenas R$ 97 após custo, diante de R$ 143 por stop. Desde setembro perdeu R$ 890. A taxa de acerto isolada não indica rentabilidade.

### Alternativa com queda menor

Marcar a máxima e mínima dos 12 candles das 09h00 às 09h55. A partir do candle das 10h00, aguardar o primeiro fechamento acima da máxima ou abaixo da mínima. Vender no primeiro caso e comprar no segundo, na abertura seguinte, até 11h55 inclusive. Alvo e stop de 350 pontos. Exige início às 09h00. O filtro retrospectivo exigiu queda de até R$ 500, lucro no treino, pelo menos 25 operações na segunda parte, resultado positivo nessa parte com custo de R$ 6 e conta ativa na base. Com entrada cinco minutos depois o lucro de R$ 1.918 virou **prejuízo de R$ 322**.

### Cenários sem perda

Os 73 cenários lucrativos sem perdas fizeram no máximo seis operações. Por exemplo, `Engolfo-1-545-1020-I-250-200` ganhou seis vezes e somou R$ 222. A amostra é pequena demais para deduzir uma taxa de acerto confiável.

## Como foi feita a simulação

- Foram lidos 20.001 candles de 178 datas, em ordem cronológica, sem horários duplicados. Os horários do arquivo foram interpretados como início dos candles. Usou-se o segmento contínuo que termina às 17h30. Em 27/03 começa às 14h40, em 31/07 às 12h30, em 15/10 e 03/12 às 09h05. Em 26/10, há seis candles sem amplitude, falta 09h30 e há uma descontinuidade de 10.425 pontos. O teste usa esse dia a partir de 09h35. As regras que exigem abertura às 09h00 ignoram esses cinco dias.
- A [B3 especifica R$ 0,20 por ponto e variação mínima de 5 pontos](https://www.b3.com.br/pt_br/produtos-e-servicos/negociacao/renda-variavel/futuro-mini-de-ibovespa.htm). Em 15.371 candles algum preço está fora dessa grade. O CSV parece conter ajustes multiplicativos. Para cada data, ordenamos preços únicos e estimamos quantos passos os separam. Uma regressão linear estima o passo e a origem. Aceitamos a grade apenas se um único fator reproduzir todos os preços do dia com erro de até 0,005001 ponto. Cada passo recuperado vale 5 pontos. Essa conversão usa a grade diária como calibração da unidade. Os preços originais por vencimento não foram confirmados em outra fonte. A aba Pregões registra o passo inferido por dia.
- Sinais usam candles já fechados. Somente o primeiro sinal de cada janela gera uma entrada por dia em cada cenário. Sem preço médio, aumento de lote ou posição de um dia para o outro. A entrada usa a próxima abertura. O custo de R$ 3 por operação completa é uma hipótese de R$ 2 de deslizamento total e R$ 1 de taxas. É debitado do resultado sem mudar os gatilhos. O estresse usa R$ 6 totais. Sem IR, margem específica da corretora, fila de ordens ou liquidação compulsória.
- Stop no toque. Em gap adverso além do stop, saída na abertura. Para crédito no alvo, o preço precisa ultrapassá-lo por pelo menos 5 pontos. Gap favorável além desse limite paga só o alvo. Se ambos forem possíveis no mesmo candle, após verificar a abertura, vale o stop. A zeragem usa a abertura das 17h30. A hora de um alvo ou stop identifica o candle e não o segundo da execução.
- A conta para se o saldo antes de uma entrada for menor que o stop em reais mais o custo. Dos 6.840 cenários, 1.153 foram interrompidos. Os números dessas linhas cobrem apenas o trecho operado. A conta de estresse é independente. A queda máxima é a maior distância desde um pico de saldo realizado. A maior queda percentual pode ocorrer em outro momento. A perda durante uma operação aberta pode ser maior.
- O filtro de treino exige pelo menos 45 operações, lucro, queda de até R$ 700 e resultado positivo em ao menos dois dos três blocos sucessivos de 36 pregões. Para cada combinação calculamos lucro de treino dividido por (200 + queda de treino), em reais. A nota é a média entre essa razão e sua mediana na vizinhança da grade de alvos e stops, incluindo a própria combinação e os valores imediatamente adjacentes em cada eixo. Escolhemos a maior nota elegível. As hipóteses de custo, a divisão temporal, os filtros e a grade foram decisões deste estudo.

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

## Arquivos e continuidade

- `analise_mini_indice.xlsx` reúne o painel, saldos, meses, sensibilidade, 510 operações dos três destaques, famílias elegíveis, cenários e auditoria dos pregões.
- `controle_estrategias.csv` é o registro acumulado. Use `lote` e `id` juntos como chave. Valores com sufixo `_R` estão em reais. `dd` é a queda máxima, `duplos` conta os candles ambíguos resolvidos pelo stop e `estresse` usa o custo maior. Fator de lucro divide ganhos acumulados pelas perdas absolutas após custos. Fica vazio quando não há perdas.
- `resultados/4a8227de-6f1e6efd/` contém as tabelas deste lote, a cópia do motor e os identificadores SHA-256. O controle mantém outros lotes. Rodar de novo o mesmo arquivo com o mesmo motor substitui apenas o mesmo lote. Guarde anotações manuais separadamente.
- Para repetir, use Python 3.10 ou posterior com `openpyxl` instalado para o Excel. Execute em sequência `python backtest.py`, `python planilha.py` e `python verificar.py`. O motor de simulação usa só a biblioteca padrão. O verificador confere as regras dos três destaques desta rodada. Se os destaques mudarem, as regras do verificador e as legendas descritivas do painel precisam ser revistas.
- Para um novo teste, preserve este lote e registre as regras antes de incorporar os próximos pregões. O comportamento futuro da estratégia escolhida pelo histórico ainda está em aberto.

