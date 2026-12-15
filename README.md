# Astra | Estudos de day trade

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
