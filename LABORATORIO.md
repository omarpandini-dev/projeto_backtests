# Laboratório de estratégias do Astra

Abra o [laboratório](estudos/laboratorio/index.html) pelo navegador. O painel funciona offline. Esta área é dedicada a backtests. Os estudos clássicos, suas carteiras e o gerador de robôs continuam separados. O código de execução do MT5 ainda não implementa as regras avançadas.

## Como explorar

Escolha o período, depois o setup e a variante. Ao selecionar uma linha, confira a regra, o saldo no fim de cada dia, os meses e os resultados por ordem da operação diária. Em **Comparar com**, selecione uma segunda variante do mesmo setup. A linha cinza serve de referência. A diferença compara os lucros líquidos do período completo. A linha vertical indica o início da validação.

Em **Operações**, clique na data para ver o sinal, as execuções, quantidades, preço médio, atualizações do stop, saída e custos. Operações da mesma data têm números distintos. O evento de reforço pertence à mesma operação. Os horários são os de início dos candles. O sinal usa o candle já fechado que antecede a entrada.

## Gerar e personalizar

Na raiz do projeto, execute com Python 3.10 ou superior. O laboratório usa a biblioteca padrão.

```powershell
python laboratorio.py
```

O comando gera os dois períodos WIN e atualiza o acesso pelo catálogo. A atualização dos estudos clássicos com `python astra.py` continua independente. Para executar apenas um período ou uma cópia ajustada das regras, use, por exemplo,

```powershell
Copy-Item -LiteralPath perfis/laboratorio.json -Destination perfis/meu_teste.json
python laboratorio.py perfis/WIN_M5.json --config perfis/meu_teste.json
```

Edite a cópia antes do segundo comando. O [arquivo de configuração](perfis/laboratorio.json) define três seções.

- `setups` contém `padrao` e `parametro`. Cada item também aceita `ajustes`, por exemplo `{"sentido":"inverso","inicio":"14:00","fim":"15:55"}`.
- `padrao` define os valores comuns. O capital inicial, custos, duração da sessão, fonte e data de corte vêm do perfil do ativo.
- `variantes` aplica os ajustes finais sobre cada setup. O ID de cada combinação deve ser único dentro do lote. É possível combinar recursos numa mesma variante. Exemplo de um item para inserir na lista de variantes,

```json
{
  "id": "MediaProtegida",
  "nome": "Médias com proteção móvel",
  "ajustes": {
    "filtros": ["medias", "vwap"],
    "max_operacoes": 2,
    "breakeven": 200,
    "trailing_inicio": 300,
    "trailing_distancia": 150
  }
}
```

Use horários HH:MM e distâncias em pontos múltiplos do tick. Os limites de quantidade, meta, perda e gatilhos de gestão usam zero para desativar a regra. O estudo precisa de arquivos mensais com os campos do exportador MT5 e valor monetário do tick e custo por contrato em centavos inteiros.

## Regras da primeira rodada

Os nove [setups originais](LEIA-ME.md) usam a função de sinal do motor clássico. O laboratório acrescenta três. Inicialmente cada um dos 12 tem um parâmetro, janela das 09h05 às 17h00, sentido direto, stop de 350 pontos e alvo de 500 pontos. Os preços e os gatilhos de gestão são analisados nos candles do próprio estudo. No M15, as EMAs, a VWAP HLC3 diária e o ATR 14 vêm do último M5 fechado no grupo. O volume real é somado. O setup Bollinger continua usando 20 fechamentos do próprio período dentro do pregão.

| Fase | Variantes e condições |
|---|---|
| 1 | **Base** aceita uma operação por dia. **Reentradas** aceita até três. Uma posição por vez e por cenário. A primeira nova entrada possível usa um candle de sinal completo posterior ao de saída. Sinais durante a posição ou o intervalo não entram em fila. |
| 2 | **Limites** também impõe até quatro ordens de entrada por dia incluindo reforços, duas perdas líquidas consecutivas, espera de pelo menos dez minutos desde o fim do candle de saída, perda de R$ 150 e meta de R$ 200. O limite financeiro considera o resultado do dia e a posição aberta após custos. As demais variantes partem dessas regras. |
| 3 | **EMA** exige EMA 9 > 50 > 200 para compra e o inverso para venda. **VWAP** exige fechamento acima para compra e abaixo para venda. **Volume** exige ao menos 1,2 vez a média dos dez candles anteriores do pregão, excluindo o sinal. **ATR** aceita de 100 a 450 pontos na fonte. **Conjunto** exige os quatro. Valores ausentes impedem os sinais que dependem deles. |
| 4 | **PullbackEMA** exige alinhamento das três médias, toque da EMA 9 e corpo e fechamento na direção da tendência, do lado correto da EMA 9 e da VWAP. **CanalVolume** exige fechamento além do canal de seis candles, amplitude pelo menos igual ao ATR e volume relativo suficiente. **CruzamentoVWAP** exige cruzamento entre os dois últimos fechamentos e alinhamento das EMAs 9 e 50. |
| 5 | **BE** ativa a proteção após 200 pontos e tenta cobrir os custos. **Trailing** inicia após 250 pontos, com distância de 150. O stop só se move na direção favorável. **Parcial** começa com dois contratos e realiza um em 250 pontos. Compare com **Dupla**, que inicia com dois sem parcial. |
| 6 | **Medio** inclui um contrato após movimento contrário de 150 pontos. **Piramide** inclui um após movimento favorável de 150 pontos. Exige confirmação no fechamento e na próxima abertura dentro da janela. O máximo é dois contratos. O preço médio altera o alvo e mantém o stop original ou uma proteção mais restrita. O reforço é recusado se o risco no stop superar o saldo ou a perda diária disponível. |

Os gatilhos de reforço usam o último preço de entrada. A regra não adiciona contratos após uma saída parcial. O limite de operações conta ciclos completos. O de entradas conta ordens de abertura e reforço. A perda ou meta diária pode encerrar uma posição em andamento. Se a posição já estiver fora do nível na abertura, o stop usa o preço de abertura. A execução favorável é limitada ao objetivo. Os limites financeiros são arredondados ao tick e podem divergir em gaps.

O stop prevalece em candles ambíguos depois da verificação da abertura. O alvo e a parcial exigem um tick de ultrapassagem. A meta financeira é verificada no toque. A nova proteção de breakeven ou trailing só vale a partir da próxima abertura. Os ajustes no histórico de eventos trazem a hora em que passaram a valer. A zeragem obrigatória usa a abertura das 17h30. A sequência exata dos negócios dentro do candle é desconhecida.

Cada cenário começa com R$ 2.000, sem compartilhamento de saldo ou margem. Se o saldo não cobrir o próximo stop e seu custo, a simulação para. A queda máxima usa saldos de operações encerradas e pode subestimar a perda flutuante. O teste de estresse simula tudo novamente com R$ 6 em vez de R$ 3 por contrato na operação completa. Custos distintos podem mudar as entradas, metas e a data da interrupção. Não há modelagem de margem da corretora, fila, IR, hedge simultâneo ou execução por ticks.

## Resultados e conferência

Na rodada de 02/01/2025 a 14/12/2026 foram avaliados 168 cenários M5 e 168 M15, com validação desde 01/09/2026. O parâmetro de 25 operações na validação é uma triagem exploratória. Entre os 12 cenários positivos em treino e validação, sete alcançaram essa quantidade e todos os sete apresentaram resultado total negativo sob o custo maior. Esse histórico já foi consultado e a seleção de estratégias exige cautela com sobreajuste.

O [controle do laboratório](estudos/laboratorio/controle.csv) reúne os lotes por período. Cada pasta contém `config.json`, `perfil.json`, `fontes.json`, `estudo.json`, cópias dos motores e quatro tabelas.

- `cenarios.csv` contém os resultados, a validação, custos, queda máxima, interrupções e contagens.
- `diario.csv` contém saldo, resultado, motivo de bloqueio e sinais ignorados após os filtros, incluindo os ocorridos durante posições ou intervalos.
- `operacoes.csv` identifica cada operação pelo cenário, dia e ordem.
- `eventos.csv` detalha as movimentações e alterações do stop. Uma variação positiva de quantidade aumenta a posição do lado informado em `operacoes.csv`.

Para verificar o motor e a rodada padrão, execute `python verificar_laboratorio.py`. Para incluir o painel com Playwright e Chromium instalados, execute `python verificar_laboratorio.py --navegador`. Para conferir só os exemplos artificiais, use `--micro`.
