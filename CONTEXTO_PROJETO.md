# Astra | Continuidade dos estudos intradiários

**Prioridade em 16/12/2026.** Seguir com uma entrada diária por estratégia, um WIN e saídas fixas. O [estudo de volume, EMA 5, EMA 9, EMA 200 e ATR](ENTRADA_UNICA.md) tem [resumo próprio](estudos/entrada_unica/index.html). Execute `python pesquisar_entrada_unica.py` para atualizar os dois períodos. Dos 15.120 cenários, 22 passaram na triagem retrospectiva e oito continuaram positivos nos dois testes adicionais separados. A validação já foi consultada até 14/12/2026. Os painéis de entrada única geram robôs individuais v1.00 para o testador, com observação no gráfico, cadastro e comparação local do CSV de execuções. O modelo fica em `mt5/gerador/AstraUnica.mq5.in`. Para conferir os downloads e atualizar o pacote dos destaques, execute `python verificar_mt5_unica.py --pacote`. A compilação e a execução dentro do MT5 ainda estão pendentes. O laboratório anterior foi preservado.

**Atualização sobre o MT5** — Os painéis M5 e M15 já geram um [robô individual para o Testador de Estratégias](mt5/LEIA-ME.md). O teste de abertura M5 na Clear com a versão 1.01 registrou 69 entradas. O cadastro [Meus robôs](estudos/robos.html) reúne candidatos e testes de vários estudos, com etapas manuais e cópia em JSON. A versão 1.01 da abertura M5 foi retirada. Na versão 1.02, o gráfico comum permite observar sinais e o envio de ordens permanece restrito ao testador. O AstraMonitor é um painel de leitura separado. A execução em conta, o controle compartilhado e o leitor do CSV de carteira continuam pendentes.

**Laboratório em 16/12/2026.** As seis fases avançadas foram implementadas em [motor_lab.py](motor_lab.py) e [laboratorio.py](laboratorio.py) com visualização offline em [laboratorio.html](laboratorio.html). Execute `python laboratorio.py` para atualizar a [área de pesquisa](estudos/laboratorio/index.html). A rodada inicial combina nove setups existentes e três novos com 14 variantes em cada período, totalizando 336 cenários. Os parâmetros e as limitações estão no [guia](LABORATORIO.md). Use `python verificar_laboratorio.py --navegador` para conferir o motor e a interface. O laboratório tem controle separado e não gera robôs. As regras de uma entrada por dia e os totais abaixo se referem aos estudos clássicos.

**Atualizado em 16/12/2026** · [Catálogo](estudos/index.html) · [Guia para configurar ativos e períodos](GUIA_ESTUDOS.md)

**Ponto de retomada.** O Astra executa os nove setups em perfis separados por ativo e período. Os perfis WIN leem os CSVs mensais do MT5 em [data/win/](data/win/). A migração de 15/12/2026 processou 24 arquivos com 54.868 candles M5 de 02/01/2025 a 14/12/2026. Nos dois lotes novos foram usados 487 pregões, 477 completos e dez com faltas pela grade de referência. Foram avaliados 6.960 cenários M5 e 6.180 M15, mantendo 01/09/2026 como início da validação. O catálogo contém somente os dois lotes MT5. O controle consolidado reúne 13.140 cenários. O teste de outro ativo usou dados fictícios. A seleção da carteira e a exportação para MT5 pertencem a cada estudo. Nenhuma carteira definitiva foi escolhida para operação real.

Em **Meus robôs**, o botão **Remover** exclui o cadastro e as anotações do navegador após confirmação. **Arquivado** continua sendo uma etapa separada. O arquivo `robos_modelo.html` gera [estudos/robos.html](estudos/robos.html). O teste `verificar_lista_robos.py` cobre a remoção e o recadastro em navegador isolado.

## 1. Como continuar em outro computador

1. No computador original, abra cada painel usado pelo [catálogo](estudos/index.html) no mesmo navegador e perfil usados para montar a carteira. Se houver estratégias marcadas, exporte `Astra_MT5.csv` e guarde o download em uma pasta identificada pelo lote. Para conferir os saldos depois, exporte também o relatório mensal.
2. Copie a pasta `projeto_backtests` inteira, incluindo `data/`, `perfis/`, `mt5/` e `estudos/`. Abra a pasta no VS Code do outro PC. A pasta `__pycache__` é dispensável. O HTML pronto funciona offline, sem Python ou servidor.
3. As marcações ficam no `localStorage`, com a chave `astra-carteira-<lote>`. A cópia do HTML não leva a seleção. No novo navegador, abra o mesmo lote antes de buscar os IDs. Procure os IDs da coluna `id` do CSV em **Cenários** e marque-os. O painel ainda não tem botão para importar essa carteira. Ao redigir este documento, não havia `Astra_MT5.csv` na pasta do projeto.
4. Para retomar com o Codex, use a mensagem abaixo e acrescente a tarefa desejada.

> Leia CONTEXTO_PROJETO.md, GUIA_ESTUDOS.md, LEIA-ME.md e EXPORTACAO_MT5.md. Confira o lote e os arquivos atuais antes de editar. Preserve os resultados históricos e as regras dos cenários existentes. Se houver um Astra_MT5.csv, use seus IDs para identificar a carteira. Diferencie o que foi implementado do que ficou em discussão.

## 2. Onde encontrar cada parte

| Arquivo | Função |
|---|---|
| [astra.py](astra.py) e [perfil.py](perfil.py) | Entrada do projeto, catálogo, configuração, leitura, validação de preços e agregação dos candles. |
| [perfis/](perfis/) | WIN M5 e M15 e modelo EXEMPLO para outro ativo. |
| [Controle consolidado](estudos/controle_estrategias.csv) | Uma linha por `lote` e `id`, com ativo e período. As pastas ao lado guardam os estudos gerados. |
| [fonte_mt5.py](fonte_mt5.py) e [data/win/](data/win/) | Leitor mensal de WIN$N. Preserva 39 campos adicionais. Veja as convenções de agregação e de valores ausentes no guia. Cada lote MT5 inclui `fontes.json` e `candles.csv`. |
| [backtest.py](backtest.py) | Motor Python. Consulte `sinal` e `entradas` para os setups, `executar` para as saídas e `avaliar` e `rodar` para a seleção. |
| [LEIA-ME.md](LEIA-ME.md) | Metodologia, critérios de seleção, janelas, hipóteses, ressalvas e resultados de sensibilidade. |
| [planilha.py](planilha.py) | Gera o relatório `analise.xlsx` de cada estudo. |
| [painel_modelo.html](painel_modelo.html) e [gerar_painel.py](gerar_painel.py) | Fontes do painel. Edite o modelo e execute `astra.py` com os perfis desejados para gerar os painéis em `estudos/`. Alterações feitas só no HTML gerado serão perdidas. |
| [EXPORTACAO_MT5.md](EXPORTACAO_MT5.md) | Especificação do CSV Astra v1, incluindo o cálculo do Magic Number. |
| [operacao.html](operacao.html) e [verificar_operacoes.py](verificar_operacoes.py) | Gráfico e explicação individual para os nove setups. O gerador incorpora o componente no HTML offline. O controle Bollinger exibe as curvas da fonte MT5, com preferência salva por lote. A referência pontilhada do setup usa o período do estudo. A data em Operações aponta para `#operacao/<id>/<AAAA-MM-DD>`. |
| [verificar.py](verificar.py), [verificar_painel.py](verificar_painel.py) e [verificar_carteira.py](verificar_carteira.py) | Conferências do lote, da planilha, das telas, das operações e das exportações. Os PNGs da pasta são capturas feitas durante os testes. |

### Pastas dos ativos

O caminho `arquivo` no perfil é relativo a `perfis/`. Os perfis WIN apontam para `../data/win`. Reserve uma pasta e um perfil separados para cada ativo, por exemplo `data/wdo/` para o minidólar. Uma mudança de pasta dos CSVs mensais mantém os IDs publicados quando o conteúdo das fontes, o motor e os demais parâmetros coincidem. Preserve as pastas de estudo para manter esses vínculos.

### Conferência da base MT5

Os 49.496 candles M5 completos utilizados no novo estudo têm volume real. Destes, 49.225 têm VWAP HLC3, 174 têm VWAP de negócios validado e 724 têm delta validado. Ausência de dado não indica valor zero. Os indicadores importados não mudaram as regras de sinal.

## 3. Estudos ativos e cadastros

A lista [Meus robôs](estudos/robos.html) redireciona os cadastros dos lotes retirados para os lotes de 487 pregões pelo período e pelo Magic Number. O vínculo é atualizado ao abrir a lista no navegador e também ao importar uma cópia. As anotações, datas e etapas são mantidas. As métricas mostradas passam a ser as dos estudos ativos. As carteiras do painel continuam específicas de cada lote.

- **Pesquisa inicial.** O usuário definiu R$ 2.000 iniciais e lote padrão de um minicontrato. Pediu liberdade para variar alvos, stops, padrões e horários, mantendo um controle que permita testar novos cenários.
- **Painel.** A primeira versão permitia consultar cenários individuais. A aba Carteira passou a somar as estratégias marcadas e a exibir saldo acumulado, barras mensais, queda, taxa de acerto e contribuição individual. A seleção pode mudar sem alterar o catálogo.
- **Automação.** O usuário informou que tem conta no BTG Pactual e demonstrou interesse em controlar as estratégias de forma independente. Foram discutidos Hedging, Netting, prioridade e bloqueio de entradas simultâneas.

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
- Os preços da fonte WIN$N são validados em múltiplos de cinco pontos. Consulte `pregoes.csv` para identificar os dez pregões com lacunas ou início parcial.

## 5. Conferência dos resultados

O controle consolidado deve corresponder aos arquivos `cenarios.csv` dos lotes publicados. A base de 02/01/2025 a 14/12/2026 contém 49.496 candles M5 e 16.495 candles M15 fechados utilizados. Os resultados históricos não garantem desempenho futuro.

## 6. Como interpretar a carteira

A função `aggregate` soma os resultados líquidos por data e acrescenta os R$ 2.000 iniciais uma vez. Cada ID entra uma vez. IDs diferentes podem gerar entradas iguais ou opostas, que são contabilizadas separadamente. O gráfico acumulado inclui o capital inicial. As barras mensais mostram só o resultado do mês.

**A carteira atual é uma soma teórica.** Cada estratégia mantém sua própria regra de interrupção. O conjunto não bloqueia sinais por margem, risco ou saldo compartilhado e pode continuar com saldo negativo. A contagem de simultaneidade inclui o candle de saída inteiro, por isso dois trades no mesmo candle podem não ter coincidido no mesmo instante.

## 7. Integração com MT5 e decisões pendentes

O botão da carteira baixa um CSV Astra v1 com todos os IDs marcados, inclusive os ocultos por filtros. O Magic Number é estável para a combinação de ativo, período e ID. O formato está em [EXPORTACAO_MT5.md](EXPORTACAO_MT5.md). O arquivo exige um leitor próprio.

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
python verificar_lista_robos.py
```

- O lote usa hashes dos arquivos de origem, do motor (`backtest.py`, `perfil.py` e, para lotes mensais, `fonte_mt5.py`) e do perfil efetivo. Alterar os bytes de uma dessas entradas pode criar outro lote. Preserve o histórico e os arquivos de cotações.
- `verificar.py` compara o controle com os estudos publicados e confere as saídas dos destaques M5. [verificar_perfis.py](verificar_perfis.py) cobre a agregação M15, os volumes e VWAP, os arquivos de candles, os perfis, valores decimais, um ativo fictício e a exportação. Sem `--navegador`, pula a etapa de Chromium.
- A validação no navegador cobre as carteiras e o CSV exportado. A compatibilidade com execução real ainda depende da implementação e dos testes no MT5.
