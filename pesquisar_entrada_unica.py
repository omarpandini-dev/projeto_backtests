"""Gera a pesquisa de entrada única e os painéis offline. Execute python pesquisar_entrada_unica.py."""
import json
from entrada_unica import RAIZ, REGRAS, VOLUME, calcular
from perfil import BASE, minuto
from gerar_painel import modelo_com_cadastro, tabela, GERADOR_MT5, magic_number
from backtest import salvar


def painel(c, dias, tabela_ind, sinais, rows, casos, info):
    def chave(f, v, a, b):
        return f'{f}|{v}|{a}|{b}'
    chaves = [chave(r['padrao'], r['parametro'], minuto(r['das']), minuto(r['ate'])) for r in rows]
    ent = {chave(f, v, a, b): lista for (f, v, (a, b)), lista in sinais.items()}
    assert set(chaves) == set(ent)
    assert len({r['id'] for r in rows}) == len(rows)
    ids = {n: r['id'] for n, r in casos.items()}
    def preco(n):
        return round(n * float(c.tick), 5)
    ind = {dia: [[preco(e), preco(m), preco(l), preco(atr), vol, round(rel, 5) if rel is not None else None]
                  for e, m, l, atr, vol, rel in serie] for dia, serie in tabela_ind.items()}
    if c.ativo != 'WIN' or c.tf not in (5, 15) or c.fonte != 5 or c.qtd != 1:
        raise ValueError('O gerador de entrada única requer WIN M5 ou M15 com fonte M5 e um contrato.')
    magics = {r['id']: magic_number(c.ativo, c.periodo, r['id']) for r in rows}
    if len(set(magics.values())) != len(rows):
        raise ValueError('Magic Number repetido.')
    obj = dict(magics=magics, ea=(GERADOR_MT5/'AstraUnica.mq5.in').read_text(encoding='ascii'),
               dias=dias, sinais=ent, chaves=chaves, keys=list(rows[0]), data=[list(r.values()) for r in rows],
               ids=list(dict.fromkeys(ids.values())), casos=ids, sens=tabela(c.pasta/'sensibilidade.csv'),
               info={**info, 'nome':'Entrada única · volume, EMAs e ATR'},
               unica=dict(ind=ind, volume=VOLUME, nomes={k:v[0] for k,v in REGRAS.items()},
                          regras={k:v[1] for k,v in REGRAS.items()}))
    modelo = modelo_com_cadastro('painel_modelo.html')
    for marca, arq in [('/* ENTRADA_UNICA */', 'entrada_unica.js'), ('<!-- OPERACAO -->', 'operacao.html')]:
        assert modelo.count(marca) == 1
        modelo = modelo.replace(marca, (BASE/arq).read_text(encoding='utf-8-sig'))
    dados = json.dumps(obj, ensure_ascii=False, separators=(',', ':')).replace('<', r'\u003c')
    (c.pasta/'painel.html').write_text(modelo.replace('##DADOS##', dados), encoding='utf8')
    (c.pasta/'magics.json').write_text(json.dumps(magics), encoding='utf8')


def diagnosticar(c, dias, sinais, usados):
    """Variações exploratórias após a seleção, sem alterar a classificação."""
    from backtest import executar, conta, avaliar
    from perfil import reais
    from collections import Counter
    corte = sum(dia < c.corte for dia, _ in dias)
    relatorio = {}
    for r in usados.values():
        chave = r['padrao'], r['parametro'], (minuto(r['das']), minuto(r['ate']))
        stop, alvo = c.ticks(r['stop']), c.ticks(r['alvo'])
        cenarios = [[], []]
        for j, i, lado in sinais[chave]:
            d = lado if r['sentido'] == 'direto' else -lado
            x = dias[j][1]
            for atraso, lista in enumerate(cenarios):
                if i + atraso < len(x)-1:
                    k, p, m = executar(x, i+atraso, d, stop, alvo)
                    lista.append((j, i+atraso, d, p, m, k))
        mensal = Counter()
        ativos, _ = conta(c, cenarios[0], stop, c.custo)
        for j, _, _, p, _, _ in ativos:
            if j >= corte:
                mensal[dias[j][0][:7]] += p*c.cent_tick - c.custo
        assert reais(sum(mensal.values())) == r['validacao_R']
        melhor = max(mensal, key=mensal.get, default='')
        atraso = avaliar(c, cenarios[1], stop, corte)
        relatorio[r['id']] = dict(periodo=c.periodo, id=r['id'], validacao_R=r['validacao_R'],
                                  melhor_mes=melhor, melhor_mes_R=reais(mensal[melhor]),
                                  sem_melhor_R=reais(sum(mensal.values())-mensal[melhor]),
                                  atraso_R=atraso['validacao_R'], n_atraso=atraso['n_validacao'])
    salvar(c.pasta/'diagnostico.csv', list(relatorio.values()))
    return relatorio


def publicar():
    from astra import catalogo
    controle = []
    modelos = []
    for tf in (5, 15):
        resultado = calcular(tf)
        painel(*resultado)
        c, dias, _, sinais, rows, casos, info = resultado
        controle.extend(rows)
        usados = {r['id']: r for r in casos.values()}
        for r in sorted(rows, key=lambda x: -x['nota_treino']):
            if r['triagem'] == 'sim':
                usados[r['id']] = r
        modelos.append(dict(info=info, destaques=list(usados.values()), nomes={k:v[0] for k,v in REGRAS.items()},
                            diagnostico=diagnosticar(c, dias, sinais, usados)))
    salvar(RAIZ/'controle.csv', controle)
    modelo = (BASE/'resumo_entrada_unica.html').read_text(encoding='utf8')
    dados = json.dumps(modelos, ensure_ascii=False).replace('<', r'\u003c')
    (RAIZ/'index.html').write_text(modelo.replace('##ESTUDOS##', dados), encoding='utf8')
    catalogo(RAIZ.parent)


if __name__ == '__main__':
    publicar()
