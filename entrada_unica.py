"""Pesquisa de entrada única com EMAs, ATR e volume relativo por horário."""
from collections import defaultdict, deque
from functools import lru_cache
from itertools import product
from statistics import median
from pathlib import Path
import json

import backtest as bt
from perfil import BASE, Perfil, hora, reais, sha

RAIZ = BASE / 'estudos' / 'entrada_unica'
REGRAS = {
    'Cruzamento': ('Cruzamento 5/9', 'EMA 5 cruza para cima da 9, fechamento acima da 200 e amplitude ≥ 0,6 ATR.'),
    'Reteste': ('Reteste da EMA 9', 'EMA 5 > 9 > 200, mínima toca ou passa a 9, candle de alta fecha acima da 5 e amplitude ≥ 0,6 ATR.'),
    'Arranque': ('Rompimento de 3 candles', 'EMA 5 > 9 > 200, fechamento supera as três máximas anteriores e corpo de alta ≥ 0,45 ATR.'),
    'Impulso': ('Impulso alinhado', 'EMA 5 > 9 > 200, candle de alta fecha acima da 5 e amplitude ≥ 0,9 ATR.'),
    'Rejeicao': ('Rejeição da EMA 200', 'EMA 5 > 9, mínima toca ou passa a 200, candle de alta fecha acima da 200 e pavio inferior ≥ 0,25 ATR.'),
    'Extensao': ('Reversão por extensão', 'EMA 5 < 9 < 200, fechamento abaixo da 5 e pelo menos 1,25 ATR abaixo da 9.'),
    'Retomada': ('Retomada da EMA 5', 'EMA 5 > 9 > 200, fechamento anterior na 5 ou abaixo, fechamento atual acima da 5 e amplitude ≥ 0,4 ATR.'),
}
VOLUME = {80: 'abaixo de 80%', 100: 'pelo menos 100%', 130: 'pelo menos 130%'}


def indicadores(c, dias):
    """Candles completos da sessão operacional. Distâncias internas em ticks."""
    historico = defaultdict(lambda: deque(maxlen=20))
    emas = {}
    anterior = None
    tr_soma = 0
    atr = 0
    n = 0
    tabela = {}
    for dia, x in dias:
        serie = []
        for b in x[:-1]:
            n += 1
            for p in (5, 9, 200):
                base = emas.get(p, b.c)
                emas[p] = base + (b.c - base) * 2 / (p + 1)
            tr = b.h - b.l if anterior is None else max(b.h, anterior) - min(b.l, anterior)
            anterior = b.c
            if n <= 14:
                tr_soma += tr
                atr = tr_soma / n
            else:
                atr += (tr - atr) / 14
            vol = c.indicadores[dia, b.t]['real_volume']
            h = historico[b.t]
            rel = None
            if n >= 600 and vol and atr > 0 and len(h) == 20 and sum(h):
                rel = 2000 * vol / sum(h)
            serie.append((emas[5], emas[9], emas[200], atr, vol, rel))
            if vol is not None:
                h.append(vol)
        tabela[dia] = serie
    return tabela


def padroes(x, serie, k):
    b = x[k]
    e, m, longa, atr, _, rel = serie[k]
    if rel is None:
        return
    amp = b.h - b.l
    for d in (1, -1):
        if (e - m) * d <= 0:
            continue
        corpo = (b.c - b.o) * d
        extremo = b.l if d > 0 else b.h
        acima = (b.c - e) * d > 0
        if k:
            ep, mp = serie[k-1][:2]
            if (ep - mp) * d <= 0 and (b.c - longa) * d > 0 and amp >= .6 * atr:
                yield 'Cruzamento', d
        if (extremo - longa) * d <= 0 < (b.c - longa) * d and corpo > 0 and (b.o - extremo) * d >= .25 * atr:
            yield 'Rejeicao', d
        if (m - longa) * d <= 0:
            continue
        if acima and (b.c - m) * d >= 1.25 * atr:
            yield 'Extensao', -d
        if k >= 3 and corpo >= .45 * atr and all((b.c - (p.h if d > 0 else p.l)) * d > 0 for p in x[k-3:k]):
            yield 'Arranque', d
        if acima:
            if corpo > 0 and (extremo - m) * d <= 0 and amp >= .6 * atr:
                yield 'Reteste', d
            if corpo > 0 and amp >= .9 * atr:
                yield 'Impulso', d
            if k and (x[k-1].c - ep) * d <= 0 and amp >= .4 * atr:
                yield 'Retomada', d


def entradas(c, dias, tabela):
    sinais = {ch: [] for ch in product(REGRAS, VOLUME, c.janelas)}
    for j, (dia, x) in enumerate(dias):
        serie = tabela[dia]
        for i in range(1, len(x)-1):
            rel = serie[i-1][-1]
            for f, d in padroes(x, serie, i-1):
                for v in VOLUME:
                    if not (rel < v if v == 80 else rel >= v):
                        continue
                    for janela in c.janelas:
                        if janela[0] <= x[i].t <= janela[1]:
                            lista = sinais[f, v, janela]
                            if not lista or lista[-1][0] != j:
                                lista.append((j, i, d))
    return sinais


def pesquisar(c, dias, sinais):
    corte = sum(d < c.corte for d, x in dias)

    @lru_cache(maxsize=250000)
    def saida(j, i, d, s, a):
        k, p, motivo = bt.executar(dias[j][1], i, d, s, a)
        return j, i, d, p, motivo, k

    ref = {}
    def obter(r):
        ent, lado, s, a = ref[r['id']]
        return [saida(j, i, d*lado, s, a) for j, i, d in ent]

    def nota(r):
        return r['treino_estresse_R'] / (200 + r['dd_treino_R'])

    rows = []
    for (f, v, (ini, fim)), ent in sinais.items():
        for lado, cod in ((1, 'D'), (-1, 'I')):
            grade = {}
            for si, s in enumerate(c.stops):
                for ai, a in enumerate(c.alvos):
                    chave = f'{f}-{v}-{ini}-{fim}-{cod}-{c.preco(s)}-{c.preco(a)}'
                    ref[chave] = ent, lado, s, a
                    ts = obter({'id': chave})
                    res = bt.avaliar(c, ts, s, corte)
                    # O prefixo da conta sob estresse independe do trecho posterior ao corte.
                    treino = round(res['estresse_R'] - res['validacao_estresse_R'], 2)
                    ok = (res['n_treino'] >= 100 and res['dd_treino_R'] <= 1000 and treino > 0
                          and sum(res[f'bloco{n}_R'] > 0 for n in (1, 2, 3)) >= 2)
                    res['elegivel'] = 'sim' if ok else 'nao'
                    r = dict(lote=c.lote, ativo=c.ativo, periodo=c.periodo, id=chave, padrao=f, parametro=v,
                             sentido='direto' if lado == 1 else 'inverso', das=hora(ini), ate=hora(fim),
                             stop=c.preco(s), alvo=c.preco(a), contratos=c.qtd, inicial_R=reais(c.capital),
                             custo_R=reais(c.custo), zeragem=hora(c.limite), inicio=dias[0][0],
                             validar_desde=c.corte, fim=dias[-1][0], **res, treino_estresse_R=treino)
                    grade[si, ai] = r
                    rows.append(r)
            for (si, ai), r in grade.items():
                viz = [q for (u, w), q in grade.items() if max(abs(u-si), abs(w-ai)) == 1]
                r['nota_treino'] = (nota(r) + median(map(nota, viz))) / 2
                r['vizinhos'] = len(viz)
                r['vizinhos_positivos'] = sum(q['treino_estresse_R'] > 0 and q['validacao_estresse_R'] > 0
                                              and q['parou_estresse'] == 'nao' for q in viz)
                passou = (r['elegivel'] == 'sim' and r['n_validacao'] >= 25 and r['validacao_estresse_R'] > 0
                          and r['interrompido'] == r['parou_estresse'] == 'nao'
                          and 2*r['vizinhos_positivos'] > len(viz))
                r['triagem'] = 'sim' if passou else 'nao'
                r['escolha'] = ''
    ordenados = sorted(rows, key=lambda r: -r['nota_treino'])
    familias = {}
    exploratorios = {}
    for r in ordenados:
        if r['elegivel'] == 'sim':
            familias.setdefault(r['padrao'], r)
        if r['triagem'] == 'sim':
            exploratorios.setdefault(r['padrao'], r)
    casos = {}
    if familias:
        casos['Treino'] = next(iter(familias.values()))
        casos['Treino']['escolha'] = 'treino'
    for f, r in exploratorios.items():
        casos['Triagem · ' + REGRAS[f][0]] = r
        r['escolha'] += ' triagem'
    casos['Histórico'] = max(rows, key=lambda r: r['lucro_R'])
    casos['Histórico']['escolha'] += ' historico'
    for r in rows:
        r['escolha'] = r['escolha'].strip()
    return rows, list(familias.values()), casos, obter


def calcular(tf):
    c = Perfil(minutos=tf)
    dias, audit = c.ler()
    if not c.mensal or c.qtd != 1 or c.p['grade'] != 'original':
        raise ValueError('Use o perfil mensal de um contrato e preços originais.')
    motor = sha(Path(__file__).read_bytes())
    c.lote += '-U' + motor[:10]
    c.pasta = RAIZ / c.lote
    tabela = indicadores(c, dias)
    sinais = entradas(c, dias, tabela)
    rows, familias, casos, obter = pesquisar(c, dias, sinais)
    c.pasta.mkdir(parents=True, exist_ok=True)
    bt.salvar(c.pasta/'pregoes.csv', audit)
    bt.salvar(c.pasta/'cenarios.csv', rows)
    bt.salvar(c.pasta/'familias.csv', familias, rows[0].keys())
    bt.detalhar(c, dias, casos, obter)
    info = dict(lote=c.lote, sha256_csv=c.dados_hash, sha256_motor=c.motor_hash, sha256_unica=motor,
                sha256_perfil=c.perfil_hash, ativo=c.ativo, periodo=c.periodo, nome=c.p['nome'],
                minutos=c.tf, fonte=c.fonte, tick=float(c.tick), cent_tick=c.cent_tick,
                valor_ponto=c.p['valor_ponto'], contratos=c.qtd, abertura=hora(c.abertura), zeragem=hora(c.limite),
                grade=c.p['grade'], capital=reais(c.capital), custo=reais(c.custo), estresse=reais(c.estresse),
                corte=c.corte, inicio=dias[0][0], fim=dias[-1][0], pregoes=len(dias), excluidos=len(audit)-len(dias),
                candles=sum(len(x)-1 for d,x in dias), incompletos=sum(d not in c.completos for d,x in dias),
                cenarios=len(rows), positivos=sum(r['lucro_R'] > 0 for r in rows),
                positivos_ambos=sum(r['treino_R'] > 0 and r['validacao_R'] > 0 for r in rows),
                elegiveis=sum(r['elegivel']=='sim' for r in rows), interrompidos=sum(r['interrompido']=='sim' for r in rows),
                triagem=sum(r['triagem']=='sim' for r in rows))
    for nome, obj in [('info', info), ('perfil', c.p), ('fontes', c.manifesto)]:
        (c.pasta / (nome+'.json')).write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf8')
    print(c.periodo, info['pregoes'], info['cenarios'], info['elegiveis'], info['triagem'])
    for nome, r in casos.items():
        print(nome, *(r[k] for k in 'id n_treino treino_R n_validacao validacao_R lucro_R dd_R estresse_R validacao_estresse_R vizinhos_positivos vizinhos'.split()))
    return c, dias, tabela, sinais, rows, casos, info
