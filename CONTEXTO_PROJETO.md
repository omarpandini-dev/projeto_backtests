# Astra | Continuidade dos estudos intradiários

**Atualização sobre o MT5** — Os painéis M5 e M15 já geram um [robô individual para o Testador de Estratégias](mt5/LEIA-ME.md). O teste de abertura M5 na Clear com a versão 1.01 registrou 69 entradas. O cadastro [Meus robôs](estudos/robos.html) reúne candidatos e testes de vários estudos, com etapas manuais e cópia em JSON. A versão 1.01 da abertura M5 foi retirada. Na versão 1.02, o gráfico comum permite observar sinais e o envio de ordens permanece restrito ao testador. O AstraMonitor é um painel de leitura separado. A execução em conta, o controle compartilhado e o leitor do CSV de carteira continuam pendentes.

**Atualizado em 14/12/2026** · [Catálogo](estudos/index.html) · [Guia para configurar ativos e períodos](GUIA_ESTUDOS.md)

**Ponto de retomada.** O Astra executa os nove setups em perfis separados por ativo e período. A base disponível é WIN M5. Já há dois estudos com os mesmos 178 pregões, WIN M5 com 6.840 cenários e WIN M15 com 6.060 cenários agregados a partir do M5. O teste de outro ativo usou dados fictícios. A seleção da carteira e a exportação para MT5 pertencem a cada estudo. Nenhuma carteira definitiva foi escolhida para operação real.

## 1. Como continuar em outro computador

1. No computador original, abra cada painel usado pelo [catálogo](estudos/index.html) ou o [painel original](painel_mini_indice.html) no mesmo navegador e perfil usados para montar a carteira. Se houver estratégias marcadas, exporte `Astra_MT5.csv` e guarde o download em uma pasta identificada pelo lote. Para conferir os saldos depois, exporte também o relatório mensal.
2. Copie a pasta `teste_astra` inteira, inclusive `perfis/`, `estudos/`, os CSVs de origem e `resultados/`. Abra a pasta no VS Code do outro PC. A pasta `__pycache__` é dispensável. O HTML pronto funciona offline, sem Python ou servidor.
3. As marcações ficam no `localStorage`, com a chave `astra-carteira-<lote>`. A cópia do HTML não leva a seleção. No novo navegador, abra o mesmo lote antes de buscar os IDs. Procure os IDs da coluna `id` do CSV em **Cenários** e marque-os. O painel ainda não tem botão para importar essa carteira. Ao redigir este documento, não havia `Astra_MT5.csv` na pasta do projeto.
4. Para retomar com o Codex, use a mensagem abaixo e acrescente a tarefa desejada.

> Leia CONTEXTO_PROJETO.md, GUIA_ESTUDOS.md, LEIA-ME.md e EXPORTACAO_MT5.md. Confira o lote e os arquivos atuais antes de editar. Preserve os resultados históricos e as regras dos cenários existentes. Se houver um Astra_MT5.csv, use seus IDs para identificar a carteira. Diferencie o que foi implementado do que ficou em discussão.

## 2. Onde encontrar cada parte

| Arquivo | Função |
|---|---|
| [astra.py](astra.py) e [perfil.py](perfil.py) | Entrada do projeto, catálogo, configuração, leitura, validação de preços e agregação dos candles. |
| [perfis/](perfis/) | WIN M5 e M15 e modelo EXEMPLO para outro ativo. |
| [Controle consolidado](estudos/controle_estrategias.csv) | Uma linha por `lote` e `id`, com ativo e período. As pastas ao lado guardam os estudos gerados. |
| [cotacoes_mini_indice.csv](cotacoes_mini_indice.csv) | Entrada original em ordem decrescente, codificação Windows-1252, separador de ponto e vírgula e decimais com vírgula. Preserve os bytes originais. |
| [backtest.py](backtest.py) | Motor Python. Consulte `sinal` e `entradas` para os setups, `executar` para as saídas e `avaliar` e `rodar` para a seleção. |
| [controle_estrategias.csv](controle_estrategias.csv) | Controle histórico do WIN M5. |
| [Resultados do lote](resultados/4a8227de-6f1e6efd/) | `lote.json` contém os hashes e contagens. `motor.py.txt` é a cópia do simulador. `cenarios.csv` traz a grade inteira. `operacoes.csv` contém as 510 operações dos três destaques originais. |
| [LEIA-ME.md](LEIA-ME.md) | Metodologia, critérios de seleção, janelas, hipóteses, ressalvas e resultados de sensibilidade. |
| [analise_mini_indice.xlsx](analise_mini_indice.xlsx) e [planilha.py](planilha.py) | Relatório Excel e gerador. As 73 variantes sem perdas também estão em [Excel](73_combinacoes.xlsx) e [CSV](73_combinacoes.csv). |
| [painel_modelo.html](painel_modelo.html) e [gerar_painel.py](gerar_painel.py) | Fontes do painel. Edite o modelo e execute `astra.py` com os perfis desejados para gerar os painéis em `estudos/`. Alterações feitas só no HTML gerado serão perdidas. |
| [EXPORTACAO_MT5.md](EXPORTACAO_MT5.md) | Especificação do CSV Astra v1, incluindo o cálculo do Magic Number. |
| [operacao.html](operacao.html) e [verificar_operacoes.py](verificar_operacoes.py) | Gráfico e explicação individual para os nove setups. O gerador incorpora o componente no HTML offline. A data em Operações aponta para `#operacao/<id>/<AAAA-MM-DD>`. A interface também foi incluída no painel original da raiz, preservando os dados dele. |
| [verificar.py](verificar.py), [verificar_painel.py](verificar_painel.py) e [verificar_carteira.py](verificar_carteira.py) | Conferências do lote, da planilha, das telas, das operações e das exportações. Os PNGs da pasta são capturas feitas durante os testes. |

## 3. Histórico e decisões do estudo original WIN M5

As seções 3 a 5 documentam a referência `4a8227de-6f1e6efd`. Horários, valores, números de candles e resultados aqui descritos dizem respeito ao WIN M5. Nos novos estudos, confira o `perfil.json` do lote.

- **Pesquisa inicial.** O usuário definiu R$ 2.000 iniciais e lote padrão de um minicontrato. Pediu liberdade para variar alvos, stops, padrões e horários, mantendo um controle que permita testar novos cenários.
- **Primeira rodada.** O simulador leu 20.001 candles de 178 pregões entre 27/03 e 11/12/2026. Separou os 108 pregões até agosto dos 70 seguintes. Março e dezembro são parciais. A grade produziu 6.840 combinações, das quais 1.649 tiveram lucro, 667 tiveram lucro nos dois recortes e 1.153 foram interrompidas por saldo insuficiente.
- **Investigação dos 100% de acerto.** As 73 variantes sem perdas são de engolfo e compartilham seis sinais distintos. Cada uma teve de uma a seis operações. A amostra não permite concluir que o padrão garante lucro.
- **Painel.** A primeira versão permitia consultar cenários individuais. A aba Carteira passou a somar as estratégias marcadas e a exibir saldo acumulado, barras mensais, queda, taxa de acerto e contribuição individual. A seleção pode mudar sem alterar o catálogo.
- **Automação.** O usuário informou que tem conta no BTG Pactual e demonstrou interesse em controlar as estratégias de forma independente. Foram discutidos Hedging, Netting, prioridade e bloqueio de entradas simultâneas. A única integração implementada até aqui é a exportação do CSV.

## 4. Regras que devem ser reproduzidas

O ID segue `padrao-parametro-inicio-fim-sentido-stop-alvo`. Os horários no ID são minutos desde meia-noite. Em `Falso-12-960-1020-D-500-350`, a janela vai de 16h00 a 17h00, o stop é de 500 pontos e o alvo de 350. A letra `D` segue a indicação da tabela. A letra `I` inverte compra e venda.

| Código | Sinal direto no fechamento do candle |
|---|---|
| `Cor` | Compra se fechar acima da abertura e vende se fechar abaixo. Ignora corpo zero. |
| `Sequencia` | Segue a direção de 2, 3 ou 4 corpos consecutivos de mesmo sinal. |
| `Engolfo` | Compra se abrir na mínima anterior ou abaixo e fechar acima da máxima anterior. Venda na condição espelhada. |
| `Canal` | Segue o fechamento fora da faixa formada pelos 3, 6 ou 12 candles anteriores, excluindo o candle de sinal. |
| `Falso` | Vende se ultrapassar apenas a máxima do canal e fechar dentro da faixa. Compra se ultrapassar apenas a mínima e voltar. Fechar sobre a linha vale. Tocar sem ultrapassar ou romper os dois lados invalida o sinal. |
| `Abertura` | Segue um novo cruzamento por fechamento da faixa fixa dos primeiros 3, 6 ou 12 candles a partir das 09h. O fechamento anterior precisa estar do outro lado da linha ou sobre ela. |
| `Pavio` | Opera contra o pavio superior ou inferior que alcance pelo menos 60% ou 75% da amplitude. |
| `Bollinger` | Segue o fechamento fora de dois desvios-padrão populacionais da média dos últimos 20 fechamentos do pregão, incluindo o sinal. As bandas são recalculadas. |
| `Deslocamento` | Segue a direção em relação à abertura das 09h quando a distância supera 0, 300 ou 600 pontos. |

### Execução e qualidade dos dados

- O horário identifica o início do candle. A decisão usa candles fechados e entra na abertura seguinte. A janela inclusiva se aplica à **entrada**. Assim, o sinal das 15h55 pode gerar entrada às 16h00. Vale o primeiro sinal elegível por estratégia por dia. Um candle sem amplitude não gera sinal.
- Um contrato por entrada, sem preço médio, reentrada na mesma estratégia, trailing stop ou breakeven. Zeragem na abertura das 17h30. A rodada usou R$ 0,20 por ponto, passo de 5 pontos, custo estimado de R$ 3 por operação completa e cenário de estresse de R$ 6, antes de IR.
- Stop no toque ou na abertura em gap adverso. Para computar o alvo, o preço deve ultrapassá-lo por pelo menos 5 pontos. O ganho fica limitado ao alvo. Após verificar a abertura, o stop prevalece se os dois disparos forem possíveis no mesmo candle.
- A simulação individual para quando o saldo antes da entrada não cobre o stop em reais mais o custo. O painel replica o cálculo em JavaScript na função `simulate`. Qualquer mudança nas regras exige conferir Python e JavaScript juntos.
- A série aparenta ajustes de preço. O motor reconstrói uma grade diária de 5 pontos. Os dados originais por vencimento ainda não foram confrontados. Cinco pregões têm lacunas ou início parcial. Consulte [pregoes.csv](resultados/4a8227de-6f1e6efd/pregoes.csv) antes de comparar com o histórico do MT5.

## 5. Números para conferir a continuidade

Valores em reais após o custo base. A queda é a maior distância entre um pico de saldo realizado e um saldo posterior. Resultados históricos não garantem desempenho futuro.

| Cenário | Operações | Até agosto | Desde setembro | Lucro total | Queda máxima |
|---|---:|---:|---:|---:|---:|
| `Cor-1-545-1020-D-700-1500` | 178 | 3.947 | 2.227 | 6.174 | 1.243 |
| `Cor-1-545-1020-D-700-500` | 178 | 3.516 | −890 | 2.626 | 1.334 |
| `Abertura-12-600-715-I-350-350` | 154 | 1.051 | 867 | 1.918 | 413 |
| `Engolfo-1-545-1020-I-500-750` | 6 | 236 | 226 | 462 | 0 |
| `Abertura-3-840-955-D-250-200` | 51 | 247 | −70 | 177 | 159 |
| `Falso-12-960-1020-D-500-350` | 156 | 809 | 519 | 1.328 | 261 |

**A segunda linha foi a escolhida pelo treino.** Ela perdeu R$ 890 nas datas reservadas. A primeira obteve o maior lucro quando se consultou o período inteiro. A terceira foi selecionada com um limite retrospectivo de queda e deu prejuízo de R$ 322 quando a entrada atrasou cinco minutos. Os resultados já consultados precisam de novos pregões para uma validação independente.

As duas últimas linhas foram analisadas a pedido do usuário e servem como exemplo de carteira. Juntas somam 207 operações, R$ 1.505 de lucro, R$ 3.505 de saldo final e R$ 322 de queda pelos saldos diários. O teste registrou um pregão com possível sobreposição.

## 6. Como interpretar a carteira

A função `aggregate` soma os resultados líquidos por data e acrescenta os R$ 2.000 iniciais uma vez. Cada ID entra uma vez. IDs diferentes podem gerar entradas iguais ou opostas, que são contabilizadas separadamente. O gráfico acumulado inclui o capital inicial. As barras mensais mostram só o resultado do mês.

**A carteira atual é uma soma teórica.** Cada estratégia mantém sua própria regra de interrupção. O conjunto não bloqueia sinais por margem, risco ou saldo compartilhado e pode continuar com saldo negativo. A contagem de simultaneidade inclui o candle de saída inteiro, por isso dois trades no mesmo candle podem não ter coincidido no mesmo instante.

No teste com a carteira inicialmente vazia, **Adicionar 10 maiores lucros** reuniu até dez operações no mesmo candle. O saldo teórico chegou a −R$ 6.949 e terminou em R$ 50.626. Esses números mostram por que o resultado acumulado, sozinho, não comprova que uma conta de R$ 2.000 conseguiria executar essa seleção.

## 7. Integração com MT5 e decisões pendentes

O botão da carteira baixa um CSV Astra v1 com todos os IDs marcados, inclusive os ocultos por filtros. O Magic Number é estável para a combinação de ativo, período e ID. O formato está em [EXPORTACAO_MT5.md](EXPORTACAO_MT5.md). O arquivo exige um leitor próprio. Até agora não foram produzidos `.mq5`, `.ex5` ou `.set`, nem executados testes no terminal.

O [BTG descreveu a oferta de Hedging e Netting em resposta pública de outubro de 2025](https://www.reclameaqui.com.br/btg-pactual-digital/dificuldade-de-contato-e-resolucao-de-duvidas-sobre-plataforma-operacional-por-telefone-e-e-mail_NUuALVbHBnIChaVj/). A disponibilidade atual para WIN e o modo da conta do usuário continuam sem confirmação. O planejamento prevê consultar `ACCOUNT_MARGIN_MODE` e `ACCOUNT_HEDGE_ALLOWED` no terminal e validar as permissões da corretora.

**Identificar uma estratégia e bloquear sobreposição são decisões separadas.** O Magic Number identifica a origem das ordens. Hedging pode manter posições separadas por ticket. Netting consolida a posição por símbolo. Nos dois casos, impedir novas entradas simultâneas depende de uma regra global do robô. Consulte os [sistemas de registro de posições do MT5](https://www.metatrader5.com/pt/terminal/help/trading/general_concept).

### Sequência sugerida para uma próxima etapa

1. Definir a política da carteira. Foram discutidos um contrato por vez, limite configurável de posições ou estratégias independentes. Resolver empates, sinais opostos, ordens pendentes e o destino de sinais bloqueados. Essas escolhas ainda estão abertas.
2. Se a carteira passar a ter limites compartilhados, simular as operações em ordem cronológica, recalcular o saldo e registrar entradas bloqueadas. Manter a soma atual disponível para comparação. Candles M5 não esclarecem toda a sequência intrabar.
3. Se for solicitado o robô, começar pelo leitor Astra v1 e pelo registro de sinais. Validar versão, duplicidades, símbolo com vencimento, relógio do servidor, conta, volume e limites. A proposta discutida é um único Expert Advisor com estratégia por ID, rastreamento por ticket, controle central e recuperação após reinício.
4. Comparar entradas, saídas e custos no testador do MT5 com o motor Python. Validar em ambiente de simulação quando disponível. O trabalho feito até aqui se limita a pesquisa, relatórios e exportação de configurações.

## 8. Reprodução e manutenção

O [guia](GUIA_ESTUDOS.md) mostra como cadastrar um ativo e usar outros períodos. Para reproduzir os dois estudos e executar as conferências a partir da raiz, use Python 3.10 ou posterior. Playwright e Chromium são opcionais para quem só gera relatórios.

```powershell
python -m pip install openpyxl playwright
python -m playwright install chromium
python astra.py perfis/WIN_M5.json perfis/WIN_M15.json
python verificar.py
python verificar_perfis.py --navegador
python verificar_painel.py
python verificar_carteira.py
python verificar_operacoes.py
```

- O lote usa hashes do CSV, do motor (`backtest.py` e `perfil.py`) e do perfil efetivo. Alterar os bytes de uma dessas entradas pode criar outro lote. Preserve o histórico e os arquivos de cotações. Os relatórios originais na raiz e os arquivos `73_combinacoes.*` ficam como referência.
- `verificar.py` compara os 6.840 cenários do WIN M5 com o lote original e confere 510 operações dos destaques. [verificar_perfis.py](verificar_perfis.py) cobre a agregação M15, os perfis, valores decimais, um ativo fictício e a exportação. Sem `--navegador`, pula a etapa de Chromium.
- A validação no navegador cobre as carteiras e o CSV exportado. A compatibilidade com execução real ainda depende da implementação e dos testes no MT5.
