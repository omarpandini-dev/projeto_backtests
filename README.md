# Astra | Estudos de day trade

## Entrada única com volume, EMA 5, EMA 9, EMA 200 e ATR

Abra o [painel M5 e M15](estudos/entrada_unica/index.html) para comparar as regras de uma entrada por pregão e por estratégia. Atualize essa pesquisa na raiz do projeto com `python pesquisar_entrada_unica.py` e confira os resultados com `python verificar_entrada_unica.py`. Consulte o [método e os limites](ENTRADA_UNICA.md) e o [controle em CSV](estudos/entrada_unica/controle.csv).

Os cenários de entrada única têm o botão **Gerar robô individual** para o testador do MT5. Veja o [guia de instalação e conferência](ENTRADA_UNICA.md#robôs-individuais-de-entrada-única) e os [oito códigos-fonte da rodada inicial](estudos/entrada_unica/robos_entrada_unica.zip).

## Laboratório de estratégias

Abra o [laboratório](estudos/laboratorio/index.html) para comparar múltiplas entradas, limites diários, filtros, gestão de stops, parciais e reforços nos estudos M5 e M15. Para atualizar essa área separadamente, execute `python laboratorio.py` na raiz do projeto. Consulte o [guia do laboratório](LABORATORIO.md) e a [grade de testes](perfis/laboratorio.json).

## Como atualizar o WIN M5 e M15

1. Salve os arquivos mensais do MT5 em [data/win/](data/win/), seguindo o padrão `WIN$N_PERIOD_M5_AAAA-MM.csv`. Para atualizar um mês existente, use o arquivo completo desse mês. Mantenha o cabeçalho original, a codificação UTF-16 com BOM, o separador de ponto e vírgula e a vírgula decimal.
2. Feche as planilhas do estudo que estiverem abertas. No terminal do VS Code, na raiz do projeto, execute o comando abaixo. Salvar os CSVs na pasta não inicia o processamento automaticamente.

   ```powershell
   python astra.py perfis/WIN_M5.json perfis/WIN_M15.json
   ```

3. Abra ou recarregue o [catálogo de estudos](estudos/index.html). Confira a data final nos cartões **Mini-índice · MT5** de M5 e M15. Em **Fontes**, confira quais meses foram lidos.

O Astra gera o M15 a partir dos candles M5. Quando as cotações mudam, ele cria novos lotes e preserva os anteriores. As seleções de carteira ficam vinculadas ao lote de origem.

## Organização por ativo

Cada ativo usa uma subpasta de `data/`. Os perfis WIN M5 e M15 leem a mesma pasta `data/win/`. Para o futuro estudo do minidólar, use `data/wdo/` e um perfil próprio. Veja [como cadastrar outro ativo](GUIA_ESTUDOS.md#cadastrar-outro-ativo).

## Documentação

- [Guia de instalação, perfis e indicadores](GUIA_ESTUDOS.md)
- [Contexto do projeto](CONTEXTO_PROJETO.md)
- [Metodologia dos estudos WIN](LEIA-ME.md)
