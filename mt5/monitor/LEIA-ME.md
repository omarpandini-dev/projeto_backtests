# Astra Monitor

O [AstraMonitor.ex5](AstraMonitor.ex5) consulta a conta atual do terminal e os gráficos locais. O [código-fonte](AstraMonitor.mq5) não envia ordens, altera posições ou ativa estratégias. A versão 1.02 do robô individual pode ser carregada em um gráfico separado para observar sinais, sem enviar ordens.

## Abrir na Clear

1. Abra **Arquivo → Abrir Pasta de Dados** e confira se `AstraMonitor.ex5` está em `MQL5/Experts`.
2. No **Navegador** (Ctrl+N), atualize a lista de Expert Advisors. Abra um gráfico novo, separado dos robôs, e maximize-o. Arraste **AstraMonitor** para esse gráfico. Não é preciso habilitar negociação automática para o painel.
3. A lista inicial inclui a estratégia WIN M5 de abertura, Magic Number 818843078356. Para incluir seus nomes e estratégias, abra [Meus robôs](../../estudos/robos.html), use **Exportar para o Monitor MT5**, salve como `AstraMonitor.csv` na pasta `MQL5/Files` da mesma instalação e clique em **Atualizar** no monitor. Repita quando mudar a lista. O CSV leva os cadastros não arquivados, independentemente dos filtros.

## Leitura

- **Em gráfico** indica que o MT5 informou um EA com nome Astra compatível em um gráfico deste terminal. Não garante negociação habilitada ou processamento de sinais. Dois gráficos com o mesmo Magic aparecem em uma única linha com a quantidade de gráficos. A identificação automática usa o nome `Astra_ATIVO_PERIODO_MAGIC`, inclusive com sufixo de versão como `_v102`. Um arquivo apenas instalado pode aparecer como **Sem gráfico**.
- **Hoje**, **Semana**, **Mês** e **Total** somam os negócios de compra e venda registrados no período, incluindo lucro ou prejuízo, comissão, taxas e swap associados. Semana começa segunda-feira à meia-noite. Mês começa no primeiro dia. As datas usam o relógio do servidor. Total cobre o histórico disponível da conta conectada para os Magic Numbers do painel. Valores na moeda da conta. Depósitos, retiradas, lançamentos avulsos de custos e resultados do testador ficam de fora.
- **Em aberto** exibe lucro flutuante mais swap das posições atuais em conta hedging. Esse valor fica separado dos resultados registrados. Em conta netting, a coluna fica indisponível e os negócios são agrupados pelo Magic de cada execução.
- Em hedging, quando a entrada consta no histórico, o monitor associa as saídas pelo identificador da posição, inclusive se fechadas manualmente. Evite reutilizar o mesmo Magic em outros EAs. As métricas abrangem os IDs cadastrados e os detectados nos gráficos, inclusive um robô arquivado no navegador que permaneça em um gráfico. Depois de removê-lo do gráfico, use **Atualizar** para recarregar a lista.
- A consulta de gráficos e posições ocorre a cada 5 segundos por padrão. O histórico é recalculado ao receber eventos de negociação, na virada do dia, ao atualizar ou em até cerca de um minuto. Um traço indica dado indisponível. Confira o Diário se a leitura do CSV falhar.

Referências do MQL5 sobre [gráficos](https://www.mql5.com/en/docs/constants/chartconstants/enum_chart_property), [histórico](https://www.mql5.com/pt/docs/trading/historyselect) e [valores de cada negócio](https://www.mql5.com/pt/docs/constants/tradingconstants/dealproperties).
