# Entrada única no WIN

Abra o [resumo](estudos/entrada_unica/index.html) e escolha o período ou clique no nome de um padrão. Clique na data da operação para ver o candle de sinal e a execução. O botão **EMA 5 / 9 / 200** controla as três linhas do gráfico.

## Atualização

Na raiz do projeto, depois de atualizar os CSVs mensais em `data/win`, execute os comandos abaixo.

```powershell
python pesquisar_entrada_unica.py
python verificar_entrada_unica.py
```

O teste adicional `python verificar_entrada_unica.py --navegador` usa Playwright e Chromium ou Edge. O cálculo e a navegação offline dispensam Playwright. O estudo usa o perfil WIN M5 com o período ajustado para 5 e 15 minutos. A atualização é separada de `astra.py` e do laboratório.

O [controle](estudos/entrada_unica/controle.csv) reúne os dois períodos da rodada atual. Use o lote e o ID em conjunto. As subpastas preservam os cenários por lote, a configuração, o manifesto das fontes, a auditoria dos pregões e o painel. Os CSVs de operações, saldos, sensibilidade e meses são por destaque. Filtre por `caso` porque uma estratégia pode ocupar mais de um destaque. Em M5, o líder do treino também foi o maior lucro histórico. Para qualquer outra estratégia, baixe as operações no painel. O diagnóstico registra a validação sem o melhor mês e com um candle de atraso em testes separados.

## Definição dos sinais

A pesquisa usa candles completos da sessão entre 09h e a zeragem às 17h30, carregando o histórico entre sessões. Em caso de falha na grade, o leitor conserva o trecho contínuo final. A amostra contém 487 pregões, dos quais dez têm faltas na grade da fonte. Os testes dos destaques incluem uma comparação que retira os pregões incompletos.

As EMAs são calculadas pelo fechamento com peso 2/(período + 1), começando no primeiro fechamento. O ATR de Wilder começa com a média das 14 primeiras amplitudes verdadeiras e passa a usar peso 1/14. A amplitude verdadeira inclui o fechamento anterior. As séries são recalculadas no período escolhido e podem diferir das linhas importadas do MT5. O sistema espera pelo menos 600 candles e 20 referências de volume.

O volume real é somado dentro de cada candle e comparado à média dos 20 volumes disponíveis anteriores no mesmo horário. Admitimos candles com volume positivo. Os três filtros são abaixo de 80%, pelo menos 100% e pelo menos 130%. Os dois últimos podem dar o mesmo sinal.

O painel descreve os sete padrões na aba de metodologia. Cada um combina os cinco indicadores. As regras de cruzamento, reteste, rompimento, impulso, rejeição, extensão e retomada são testadas no sentido direto e invertido. O ID registra padrão, filtro de volume, início e fim da janela em minutos desde meia-noite, sentido, stop e alvo. Os horários da janela limitam a abertura de entrada. O sinal usa o candle fechado imediatamente antes. Em M15 a janela de 09h05 a 17h permite a primeira entrada às 09h15.

Há no máximo uma entrada por estratégia e pregão. Somar estratégias na carteira permite sobreposições. Cada simulação usa um contrato, R$ 2.000 iniciais e R$ 3 de custo completo. Não há reforço, parcial ou mudança de stop. O motor prioriza o stop no toque duplo, exige um tick além do alvo e respeita a abertura em gaps contra a posição. A queda máxima usa operações encerradas. Não há simulação de margem da corretora ou IR. As regras desta pesquisa ainda não têm gerador MT5.

## Como interpretar a rodada de 16/12/2026

O treino compreende 416 pregões até 31/08/2026 e a validação, 71 de 01/09 a 14/12/2026. O aquecimento reduz os dias disponíveis para sinais. A grade combina 7 padrões × 3 filtros × 6 janelas × 2 sentidos × 5 stops × 6 alvos por período. Das 15.120 combinações, 180 no M15 ficaram sem operações.

1. **Líder do treino.** Exigimos 100 entradas, queda máxima até R$ 1.000, pelo menos dois de três blocos de pregões com lucro e resultado positivo com custo de R$ 6. O índice é lucro de treino com custo maior dividido por (200 + queda de treino com custo base). A nota é a média entre esse índice e a mediana dos índices vizinhos na grade, incluindo diagonais e excluindo o próprio cenário. O líder M5 teve −R$ 307 em 12 operações de validação. O M15 teve +R$ 218 em 31.
2. **Triagem retrospectiva.** Entre os elegíveis exigimos 25 operações na validação, lucro com R$ 6 nessa fase, contas sem interrupção e maioria dos vizinhos com lucro sob estresse nas duas fases e sem interrupção sob estresse. Passaram 3 combinações no M5 e 19 no M15, com apenas seis conjuntos de sinais.
3. **Dois testes adicionais.** Das 22, oito continuaram positivas tanto atrasando a entrada um candle quanto retirando o melhor mês, em simulações separadas com custo base. São quatro conjuntos de sinais. O atraso mantém o sinal original e pode deslocar a entrada para depois da janela. Os resultados dos testes não são somados.

As etapas 2 e 3 consultaram a validação. O corte também já foi usado em outros estudos. Congele os IDs antes de avaliar dados novos e analise separadamente os pregões posteriores a 14/12/2026. Recalcular com a mesma data de corte amplia a validação existente. O resultado simulado não garante lucro.
