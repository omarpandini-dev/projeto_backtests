"""Leitura dos lotes mensais do exportador MT5 e campos dos candles fechados."""
from collections import Counter
from datetime import datetime
from hashlib import sha256
from io import StringIO
import csv
import json
import math
import re

BASE_COLS = 'symbol timeframe bar_time_server open high low close'.split()
STATUS = {'flow_status','tick_status','vwap_status'}
SOMAR = set("""real_volume tick_volume buy_volume_validated sell_volume_validated delta_validated
buy_volume_observed sell_volume_observed delta_observed unknown_side_volume_observed
trade_volume_observed ticks_observed trades_observed buy_trades_observed sell_trades_observed
unknown_side_trades trades_without_volume trades_without_price tick_count_diff_vs_bar
trade_volume_diff_vs_bar""".split())
VWAP = 'vwap_hlc3_real_volume_daily'
FLUXO = 'vwap_trade_observed_validated_daily'
PAINEL = ['real_volume','tick_volume',VWAP,FLUXO,'delta_validated','ema9','ema50','ema200','atr14_wilder']
OBRIGATORIAS = set(BASE_COLS + PAINEL) | STATUS | {'bb20_mid','bb20_upper','bb20_lower'}


def localizar(c):
    simbolo=c.p['simbolo_mt5']
    if not re.fullmatch(r'[A-Za-z0-9$_.-]+',simbolo) or c.p['grade']!='original':
        raise ValueError('Confira o símbolo MT5 e use a grade original')
    periodo='M'+str(c.fonte) if c.fonte<60 else 'H'+str(c.fonte//60)
    c.prefixo=f'{simbolo}_PERIOD_{periodo}_'
    fontes={}
    for path in sorted(c.arq.glob(c.prefixo+'*.csv')):
        if not re.fullmatch(re.escape(c.prefixo)+r'\d{4}-\d{2}\.csv',path.name):
            raise ValueError(f'Nome mensal inesperado: {path.name}')
        fontes[path.name]=sha256(path.read_bytes()).hexdigest()
    if not fontes:
        raise ValueError(f'Sem arquivos {c.prefixo}AAAA-MM.csv em {c.arq}')
    c.fontes=fontes
    return sha256(json.dumps(fontes,sort_keys=True).encode()).hexdigest()


def campo(k,v,decimal):
    if v in ('N/D',''):return None
    if k in STATUS:return v
    v=v.replace(decimal,'.')
    n=int(v) if v.lstrip('-').isdigit() else float(v)
    if not math.isfinite(n):raise ValueError(f'{k} não finito')
    if k in ('real_volume','tick_volume') and (n<0 or int(n)!=n):
        raise ValueError(f'Volume inválido em {k}')
    return n


def linhas(c):
    cabecalho=None
    c.extras={}
    c.manifesto=[]
    c.disponibilidade=Counter()
    c.indicadores={}
    for nome,digest in c.fontes.items():
        raw=(c.arq/nome).read_bytes()
        if sha256(raw).hexdigest()!=digest:
            raise ValueError(f'{nome} mudou durante a leitura. Execute novamente.')
        it=csv.DictReader(StringIO(raw.decode(c.p['codificacao'])),delimiter=c.p['delimitador'])
        cols=it.fieldnames or []
        if len(set(cols))!=len(cols) or not OBRIGATORIAS.issubset(cols):
            raise ValueError(f'{nome}: cabeçalho inválido, faltam {sorted(OBRIGATORIAS-set(cols))}')
        if cabecalho is None:
            cabecalho=set(cols)
            c.colunas=[k for k in cols if k not in BASE_COLS]
        if set(cols)!=cabecalho:raise ValueError(f'{nome}: colunas diferentes das dos outros meses')
        mes=nome[-11:-4]
        n=0
        for row in it:
            try:
                if None in row or None in row.values():raise ValueError('Quantidade de colunas inválida')
                if row['symbol']+'_'+row['timeframe']+'_'!=c.prefixo:
                    raise ValueError('Símbolo ou período divergente')
                dt=datetime.strptime(row['bar_time_server'],c.p['formato_data'])
                if dt.isoformat()[:7]!=mes:raise ValueError('Mês divergente do nome do arquivo')
                t=dt.hour*60+dt.minute
                key=dt.date().isoformat(),t
                if key in c.extras:raise ValueError(f'Horário duplicado {dt}')
                extra={k:campo(k,row[k].strip(),c.p['decimal']) for k in c.colunas}
                c.extras[key]=extra
                c.disponibilidade.update(k for k,v in extra.items() if v is not None)
                n+=1
                yield nome,it.line_num,dt,[row[k] for k in BASE_COLS[3:]]
            except ValueError as e:
                raise ValueError(f'{nome}, linha {it.line_num}: {e}') from e
        if not n:raise ValueError(f'{nome} sem cotações')
        c.manifesto.append(dict(arquivo=nome,sha256=digest,linhas=n))


def agregar(c,dia,barras):
    # Os valores de referência são os do último M5 concluído, nunca do próximo.
    for b in barras[:-1]:
        grupo=[c.extras[dia,t] for t in range(b.t,b.t+c.tf,c.fonte)]
        d=grupo[-1].copy()
        if len(grupo)>1:
            for k in SOMAR.intersection(d):
                vals=[z[k] for z in grupo]
                d[k]=None if None in vals else sum(vals)
        c.indicadores[dia,b.t]=d


def exportar(c,dias):
    from perfil import hora
    out=c.pasta/'candles.csv'
    def br(n):
        if n is None:return 'N/D'
        if isinstance(n,float):return f'{n:.6f}'.rstrip('0').rstrip('.').replace('.',',')
        return n
    with out.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';')
        nomes=[k if c.tf==c.fonte or k in SOMAR else k+'_fonte' for k in c.colunas]
        w.writerow(['data','hora','abertura','maxima','minima','fechamento',*nomes])
        for dia,x in dias:
            for b in x[:-1]:
                v=c.indicadores[dia,b.t]
                w.writerow([dia,hora(b.t),*(br(c.preco(z)) for z in b[1:]),*(br(v[k]) for k in c.colunas)])
    resumo=dict(simbolo=c.p['simbolo_mt5'],arquivos=c.manifesto,linhas=len(c.extras),
                disponiveis_na_fonte={k:c.disponibilidade[k] for k in c.colunas},
                candles_utilizados=len(c.indicadores),
                disponiveis_no_estudo={k:sum(v[k] is not None for v in c.indicadores.values()) for k in c.colunas})
    (c.pasta/'fontes.json').write_text(json.dumps(resumo,ensure_ascii=False,indent=2),encoding='utf8')
    return dict(simbolo=resumo['simbolo'],arquivos=len(c.manifesto),linhas=len(c.extras),
                vwap=resumo['disponiveis_no_estudo'][VWAP],fluxo=resumo['disponiveis_no_estudo']['delta_validated'])
