# Astra individual para o gráfico e o Testador de Estratégias

## Acompanhar sinais no gráfico

A versão 1.02 abre em um gráfico do ativo e período da estratégia. Para a faixa de abertura, use o [EX5 de observação e teste](robos/WIN_M5_Abertura_818843078356/Astra_WIN_M5_818843078356_v102.ex5) em WIN M5. Deixe o AstraMonitor em outro gráfico. Não é preciso habilitar negociação automática.

No gráfico, o EA consulta os candles da sessão a cada cinco segundos e mostra o primeiro sinal do dia, inclusive se o gráfico foi aberto depois da janela. O texto exibe a janela no horário do estudo e o sinal no horário do servidor. O EA não abre, altera nem fecha posições na conta. O monitor pode identificá-lo como **Em gráfico** sem registrar negócios.

No testador, a versão 1.02 mantém a simulação.

Para acompanhar a conta no terminal, abra o [guia do Astra Monitor](monitor/LEIA-ME.md). O monitor é um EA de leitura independente dos robôs de estratégia.

## Onde encontrar cada arquivo

| Pasta | Conteúdo | Quando usar |
|---|---|---|
| [robos](robos/) | Uma pasta por estratégia escolhida, identificada por ativo, período, padrão e Magic Number | Para localizar a versão testada e seu código-fonte |
| [gerador](gerador/) | Modelo MQL5 e configuração da Clear usados pelo painel | Para manter o gerador de novos robôs |
| [arquivo/exemplos](arquivo/exemplos/) | Cor M5 e Abertura M15 | Para consultar exemplos anteriores |
| `arquivo/logs/` | Registros locais de compilação | Para investigar erros |

**Faixa de abertura · WIN M5 · versão 1.02** — [EX5 para a Clear](robos/WIN_M5_Abertura_818843078356/Astra_WIN_M5_818843078356_v102.ex5) · [Código MQ5](robos/WIN_M5_Abertura_818843078356/Astra_WIN_M5_818843078356_v102.mq5). O EX5 corresponde ao nome indicado no perfil atual da Clear.

Para executar no testador basta o EX5. Guarde o MQ5 correspondente para revisar ou recompilar a versão. O painel gera arquivos na pasta de downloads do navegador. Ao guardar outra versão em `robos/`, preserve o par MQ5 e EX5 com o mesmo nome e confira o campo `Expert` do INI se renomear o executável. Os logs e exemplos são opcionais.

## Padrão salvo da Clear para WIN

O botão **Configuração do testador · Clear (.ini)** baixa o perfil com o nome do EX5 e o período do cenário atual. Carregue o INI no testador após compilar o robô e confira o nome selecionado. O MQ5 sozinho não configura o testador.

O [perfil atual](gerador/Clear_WIN_M5_v102.ini) aponta para o robô M5 com sufixo v102. Usa WIN$, Último ano, OHLC de 1 minuto, R$ 1.000, alavancagem 1:1, latência de 16 ms, deslocamento zero, sem otimização, teste futuro ou visualização. A janela de datas muda com o tempo. Em 14/12/2026 o intervalo foi de 01/01 a 13/12/2026. O diário da versão 1.01 registrou 69 entradas confirmadas, passo de preço 1 no terminal e 5 no estudo. Preserve a compatibilidade com grades mais finas nos próximos robôs.

## Gerar e testar

1. Abra o [catálogo](../estudos/index.html) e escolha o estudo. Em **Cenários**, clique no nome da estratégia. A caixa de seleção é exclusiva da carteira.
2. Na **Visão geral**, confira o ID, janela, stop e alvo no cartão abaixo do comparativo. Clique em **Gerar robô individual**. O arquivo MQ5 contém os parâmetros e o Magic Number do cenário. Dispensa CSV e SET.
3. No terminal, use **Arquivo → Abrir Pasta de Dados**. Salve o MQ5 em `MQL5/Experts`. Abra o arquivo no MetaEditor e compile com F7. O EX5 fica ao lado do código. Atualize a lista de robôs no terminal.
4. Abra o Testador de Estratégias com Ctrl+R. Selecione o robô, o símbolo correspondente ao contrato e o período do estudo. Prefira cada tick baseado em ticks reais. Confira o vencimento, a disponibilidade de histórico, a grade de preço e o volume. Para comparar com o WIN estudado, use depósito inicial de R$ 2.000 e observe os custos configurados no testador.
5. Ajuste `ServerOffsetMinutes` para a diferença em minutos entre o relógio do servidor e o do estudo. Use 0 se coincidirem ou 60 se o servidor estiver uma hora à frente. Confira no diário o horário e o sentido de cada sinal.

O [exemplo compilado](arquivo/exemplos/Astra_WIN_M5_763321540390.ex5) corresponde ao [fonte M5](arquivo/exemplos/Astra_WIN_M5_763321540390.mq5) da escolha pelo treino, `Cor-1-545-1020-D-700-500`. É um exemplo técnico da versão 1.01. Essa escolha perdeu R$ 890 na validação histórica.

## Como interpretar o resultado

- O robô usa os candles fechados do servidor e tenta entrar a mercado no primeiro tick disponível da barra seguinte. O primeiro sinal consome a oportunidade do dia mesmo se a ordem for rejeitada. A zeragem ocorre no primeiro tick disponível a partir do horário limite.
- O stop inicial parte da cotação enviada e é ajustado ao preço executado no próximo tick caso haja diferença. O alvo dispara o fechamento a mercado após ultrapassagem de um tick pelo preço do gráfico. O Python credita o alvo exato e assume stop primeiro em candles ambíguos. O caminho dos ticks e os preços de execução podem alterar as saídas.
- O MT5 usa saldo, margem e custos do testador. O custo fixo, a interrupção por saldo do Python e os ajustes da série contínua podem diferir. Lacunas futuras no histórico são desconhecidas pelo EA. Compare primeiro os sinais em sessões completas com candles equivalentes.
- O código usa a biblioteca padrão Trade do MQL5. O gerador está em [painel_modelo.html](../painel_modelo.html) e o modelo em [AstraIndividual.mq5.in](gerador/AstraIndividual.mq5.in). O arquivo .in contém marcadores para substituição pelo painel.
- Execute `python verificar_robo.py` na raiz com Playwright e Chromium para conferir os downloads, parâmetros e sinais dos estudos WIN. A comparação da aritmética de Signal usa uma adaptação para JavaScript. A execução de ordens precisa ser conferida no testador.
