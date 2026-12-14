"""Pesquisa reproduzível de WIN em candles de 5 min. Execute python backtest.py."""
from pathlib import Path
from datetime import datetime, date
from collections import defaultdict, namedtuple
from statistics import median, pstdev, linear_regression
from functools import lru_cache
import csv, hashlib, json, os, random
from itertools import product

BASE = Path(__file__).resolve().parent
ARQ = BASE / "cotacoes_mini_indice.csv"
CAPITAL, CUSTO, ESTRESSE = 2000, 3, 6
CORTE = '2026-09-01'
STOPS = [150, 250, 350, 500, 700]
ALVOS = [200, 350, 500, 750, 1000, 1500]
# Janelas de ENTRADA, inclusive. Saída na abertura das 17h30 ou antes.
JANELAS = [(545,595), (600,715), (720,835), (840,955), (960,1020), (545,1020)]
LIMITE = 1050
CODIGO = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
FONTE = hashlib.sha256(ARQ.read_bytes()).hexdigest()
LOTE = FONTE[:8]+'-'+CODIGO[:8]
PASTA = BASE / 'resultados' / LOTE
Bar = namedtuple('Bar','t o h l c')
def hora(m):
    return f'{m//60:02}:{m%60:02}'
def br(x):
    if isinstance(x,float):
        return f'{x:.6f}'.rstrip('0').rstrip('.').replace('.',',')
    return x
def salvar(path,rows):
    tmp=path.with_suffix('.tmp')
    with tmp.open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f,delimiter=';')
        w.writerow(rows[0].keys())
        for row in rows:
            assert row.keys()==rows[0].keys()
            w.writerow([br(row[k]) for k in rows[0]])
    os.replace(tmp,path)

def converter(barras):
    # Estima a malha de preços apenas para recuperar a unidade, sem sinais entre dias.
    p=sorted({v for b in barras for v in b[1:]})
    dif=[b-a for a,b in zip(p,p[1:])]
    passo=median(x for x in dif if x<6)
    idx=[0]
    for x in dif: idx.append(idx[-1]+round(x/passo))
    a,b=linear_regression(idx,p)
    k=[round(b/a)+i for i in idx]
    lo=max((v-.005001)/i for v,i in zip(p,k))
    hi=min((v+.005001)/i for v,i in zip(p,k))
    if lo>hi: raise ValueError('Grade incompatível com os preços do dia')
    mapa=dict(zip(p,[i*5 for i in k]))
    return [Bar(r.t,*(mapa[x] for x in r[1:])) for r in barras],(lo+hi)/2

def ler():
    bruto=defaultdict(list)
    with ARQ.open(encoding='cp1252') as f:
        it=csv.reader(f,delimiter=';')
        next(it)
        for row in it:
            dt=datetime.strptime(row[0],'%d/%m/%y %H:%M')
            bar=Bar(dt.hour*60+dt.minute,*(float(x.replace(',','.')) for x in row[1:5]))
            assert bar.l<=min(bar.o,bar.c)<=max(bar.o,bar.c)<=bar.h and bar.t%5==0
            bruto[dt.date().isoformat()].append(bar)
    sessoes=[]; audit=[]
    for dia in sorted(bruto):
        x=sorted(bruto[dia])
        assert len({r.t for r in x})==len(x)
        barras,tick=converter(x)
        # Trabalha com o trecho contínuo que termina às 17h30.
        trechos=[]
        for r in barras:
            if r.t>LIMITE: break
            if not trechos or trechos[-1][-1].t+5!=r.t: trechos.append([])
            trechos[-1].append(r)
        assert trechos[-1][-1].t==LIMITE
        y=trechos[-1]
        sessoes.append((dia,y))
        faltas=sorted(set(range(540,1101,5))-{r.t for r in x})
        audit.append(dict(data=dia,candles=len(x),inicio=hora(x[0].t),fim=hora(x[-1].t),
                          passo_csv=tick,inicio_usado=hora(y[0].t),fim_usado=hora(y[-1].t),
                          fora_grade=sum(any(v%5 for v in r[1:]) for r in x),
                          sem_amplitude=sum(r.h==r.l for r in x),
                          faltas_09_1820=' '.join(map(hora,faltas))))
    return sessoes,audit

def sinal(x,i):
    # i é o índice de entrada. Nenhum dado deste candle entra na decisão.
    b=x[i-1]
    if b.h==b.l: return
    yield 'Cor',1,(b.c>b.o)-(b.c<b.o)
    for n in (2,3,4):
        if i<n: continue
        r=x[i-n:i]
        if all(z.c>z.o for z in r): yield 'Sequencia',n,1
        elif all(z.c<z.o for z in r): yield 'Sequencia',n,-1
    if i>=2:
        p=x[i-2]
        if b.c>p.h and b.o<=p.l: yield 'Engolfo',1,1
        if b.c<p.l and b.o>=p.h: yield 'Engolfo',1,-1
    for n in (3,6,12):
        if i<=n: continue
        r=x[i-1-n:i-1]
        h,l=max(v.h for v in r),min(v.l for v in r)
        if b.c>h: yield 'Canal',n,1
        if b.c<l: yield 'Canal',n,-1
        if l<=b.c<=h:
            if b.h>h and b.l>=l: yield 'Falso',n,-1
            if b.l<l and b.h<=h: yield 'Falso',n,1
        if x[0].t==540:
            h,l=max(v.h for v in x[:n]),min(v.l for v in x[:n])
            if b.c>h and x[i-2].c<=h: yield 'Abertura',n,1
            if b.c<l and x[i-2].c>=l: yield 'Abertura',n,-1
    for n in (60,75):
        if 100*(b.h-max(b.o,b.c))>=n*(b.h-b.l): yield 'Pavio',n,-1
        if 100*(min(b.o,b.c)-b.l)>=n*(b.h-b.l): yield 'Pavio',n,1
    if i>=20:
        c=[v.c for v in x[i-20:i]]
        m=sum(c)/20
        if abs(b.c-m)>2*pstdev(c): yield 'Bollinger',20,1 if b.c>m else -1
    if x[0].t==540:
        for n in (0,300,600):
            if abs(b.c-x[0].o)>n: yield 'Deslocamento',n,1 if b.c>x[0].o else -1

def entradas(dias):
    grupos=defaultdict(list)
    for j,(_,x) in enumerate(dias):
        vistos=set()
        for i in range(1,len(x)):
            if x[i].t>1020: break
            for f,n,d in sinal(x,i):
                if not d: continue
                for a,z in JANELAS:
                    chave=(f,n,a,z)
                    if a<=x[i].t<=z and chave not in vistos:
                        grupos[chave].append((j,i,d))
                        vistos.add(chave)
    return grupos

def executar(x,i,d,stop,alvo):
    entrada=x[i].o
    for k in range(i,len(x)):
        b=x[k]
        gap=d*(b.o-entrada)
        if gap<=-stop: return k,gap,'gap_stop'
        if gap>=alvo+5: return k,alvo,'gap_alvo'
        if b.t==LIMITE: return k,gap,'horario'
        pior,melhor=(b.l-entrada,b.h-entrada) if d==1 else (entrada-b.h,entrada-b.l)
        if pior<=-stop: return k,-stop,'duplo_stop' if melhor>=alvo+5 else 'stop'
        if melhor>=alvo+5: return k,alvo,'alvo'
    raise ValueError('Falta horário de saída')

def metricas(vals):
    pico=saldo=dd=0
    for v in vals:
        saldo+=v
        pico=max(pico,saldo)
        dd=max(dd,pico-saldo)
    return saldo,dd
def conta(trades,stop,custo):
    saldo=CAPITAL
    for k,t in enumerate(trades):
        if saldo<stop//5+custo: return trades[:k],True
        saldo+=t[3]//5-custo
    return trades,False

def avaliar(trades,stop,corte):
    ativos,pausa=conta(trades,stop,CUSTO)
    altos,fim6=conta(trades,stop,ESTRESSE)
    net=[t[3]//5-CUSTO for t in ativos]
    n=len(net)
    m=sum(t[0]<corte for t in ativos)
    lucro,dd=metricas(net)
    tr,ddt=metricas(net[:m])
    va,ddv=metricas(net[m:])
    blocos=[sum(v for t,v in zip(ativos[:m],net) if corte*b//3<=t[0]<corte*(b+1)//3) for b in range(3)]
    perda=-sum(v for v in net if v<0)
    e=[t[3]//5-ESTRESSE for t in altos]
    apto=m>=45 and ddt<=700 and tr>0 and sum(v>0 for v in blocos)>=2
    return dict(operacoes=n,lucro_R=lucro,saldo_R=CAPITAL+lucro,retorno_pct=100*lucro/CAPITAL,
        dd_R=dd,acerto_pct=100*sum(v>0 for v in net)/n if n else 0,
        fator_lucro=(lucro+perda)/perda if perda else '',media_R=lucro/n if n else 0,
        pior_R=min(net,default=0),melhor_R=max(net,default=0),duplos=sum(t[4]=='duplo_stop' for t in ativos),
        interrompido='sim' if pausa else 'nao',n_treino=m,treino_R=tr,dd_treino_R=ddt,
        bloco1_R=blocos[0],bloco2_R=blocos[1],bloco3_R=blocos[2],n_validacao=n-m,
        validacao_R=va,dd_validacao_R=ddv,estresse_R=sum(e),validacao_estresse_R=sum(v for v,t in zip(e,altos) if t[0]>=corte),
        parou_estresse='sim' if fim6 else 'nao',elegivel='sim' if apto else 'nao')

def rodar(dias):
    corte=sum(d<CORTE for d,x in dias)
    @lru_cache(maxsize=250000)
    def saida(j,i,d,s,a):
        k,p,m=executar(dias[j][1],i,d,s,a)
        return (j,i,d,p,m,k)
    rows=[]; ref={}
    for (f,n,ini,fim),ent in sorted(entradas(dias).items()):
        for direcao in (1,-1):
            grade={}
            for s,a in product(STOPS,ALVOS):
                chave=f'{f}-{n}-{ini}-{fim}-{"D" if direcao==1 else "I"}-{s}-{a}'
                trades=[saida(j,i,d*direcao,s,a) for j,i,d in ent]
                res=avaliar(trades,s,corte)
                row=dict(lote=LOTE,id=chave,padrao=f,parametro=n,sentido='direto' if direcao==1 else 'inverso',
                    das=hora(ini),ate=hora(fim),stop=s,alvo=a,contratos=1,inicial_R=CAPITAL,custo_R=CUSTO,
                    zeragem=hora(LIMITE),inicio=dias[0][0],validar_desde=CORTE,fim=dias[-1][0],**res)
                grade[s,a]=row
                rows.append(row)
                ref[chave]=(ent,direcao)
            for (s,a),row in grade.items():
                viz=[r for (u,v),r in grade.items() if abs(STOPS.index(s)-STOPS.index(u))<=1 and abs(ALVOS.index(a)-ALVOS.index(v))<=1]
                ind=lambda r:r['treino_R']/(200+r['dd_treino_R'])
                row['nota_treino']=(ind(row)+median(ind(r) for r in viz))/2
                row['escolha']=''
    candidatos=sorted((r for r in rows if r['elegivel']=='sim'),key=lambda r:-r['nota_treino'])
    familias={}
    for r in candidatos: familias.setdefault(r['padrao'],r)
    if not candidatos: raise ValueError('Nenhum cenário atende ao filtro de treino')
    lider=candidatos[0]
    lider['escolha']='treino'
    historico=max((r for r in rows if r['interrompido']=='nao'),key=lambda r:r['lucro_R'])
    historico['escolha']+=' historico'
    def obter(r):
        ent,direcao=ref[r['id']]
        return [saida(j,i,d*direcao,r['stop'],r['alvo']) for j,i,d in ent]
    return rows,list(familias.values()),lider,historico,obter


def detalhar(dias,audit,nomes,obter):
    saidas=[]; resumo=[]; mensal=[]; testes=[]; curvas=[]
    for nome,r in nomes.items():
        trades=obter(r)
        assert not conta(trades,r['stop'],CUSTO)[1]
        saldo=pico=CAPITAL
        nperdas=seq=0
        dd_pct=0
        mapa={t[0]:t for t in trades}
        diario=[]
        for j,(dia,x) in enumerate(dias):
            v=0
            if j in mapa:
                _,i,d,p,m,k=mapa[j]
                v=p//5-CUSTO
                saldo+=v
                pico=max(pico,saldo)
                dd_pct=max(dd_pct,(pico-saldo)/pico*100)
                seq=seq+1 if v<0 else 0
                nperdas=max(nperdas,seq)
                saidas.append(dict(caso=nome,id=r['id'],data=dia,fase='treino' if dia<CORTE else 'validacao',
                    sinal=hora(x[i-1].t),entrada=hora(x[i].t),lado='compra' if d==1 else 'venda',
                    preco=x[i].o,stop=x[i].o-d*r['stop'],alvo=x[i].o+d*r['alvo'],
                    saida=hora(x[k].t),preco_saida=x[i].o+d*p,motivo=m,pontos=p,bruto_R=p//5,
                    custo_R=CUSTO,resultado_R=v,saldo_R=saldo,queda_R=pico-saldo))
            diario.append(v)
            if j>=len(curvas): curvas.append(dict(data=dia))
            curvas[j][nome]=saldo
        assert saldo==r['saldo_R'] and metricas(diario)==(r['lucro_R'],r['dd_R'])
        for mes in sorted({d[:7] for d,x in dias}):
            indices=[j for j,(d,x) in enumerate(dias) if d[:7]==mes]
            vs=[diario[j] for j in indices if j in mapa]
            mensal.append(dict(caso=nome,mes=mes,operacoes=len(vs),ganhos=sum(v>0 for v in vs),perdas=sum(v<0 for v in vs),
                resultado_R=sum(vs),saldo_R=curvas[indices[-1]][nome]))
        # Atraso mantendo a direção decidida no candle do sinal original.
        atrasados=[]
        for j,i,d,p,m,k in trades:
            x=dias[j][1]
            k,p,m=executar(x,i+1,d,r['stop'],r['alvo'])
            atrasados.append((j,i+1,d,p,m,k))
        for teste,ts in [('Base',trades),('Somente dias completos',[t for t in trades if audit[t[0]]['candles']==113]),
                         ('Entrada 5 min depois',atrasados)]:
            mt=avaliar(ts,r['stop'],sum(d<CORTE for d,x in dias))
            testes.append(dict(caso=nome,id=r['id'],teste=teste,**{k:mt[k] for k in ('operacoes','treino_R','validacao_R','lucro_R','saldo_R','dd_R','estresse_R','validacao_estresse_R','interrompido','parou_estresse')}))
        resumo.append(dict(caso=nome,**r,dd_pct=dd_pct,min_saldo_R=min(CAPITAL,min(c[nome] for c in curvas)),
            perdas_seguidas=nperdas,meses_positivos=sum(m['resultado_R']>0 for m in mensal if m['caso']==nome)))
    for nome,items in [('operacoes',saidas),('resumo',resumo),('mensal',mensal),('sensibilidade',testes),('saldos',curvas)]:
        salvar(PASTA/(nome+'.csv'),items)
    return resumo

def main():
    dias,audit=ler()
    rows,familias,l,h,obter=rodar(dias)
    PASTA.mkdir(parents=True,exist_ok=True)
    salvar(PASTA/'pregoes.csv',audit)
    salvar(PASTA/'familias.csv',familias)
    # Filtro exploratório aplicado após examinar o histórico.
    baixo=max((r for r in rows if r['dd_R']<=500 and r['n_validacao']>=25 and r['validacao_estresse_R']>0
               and r['treino_R']>0 and r['interrompido']=='nao'),key=lambda r:r['lucro_R'],default=None)
    casos={'Histórico':h,'Treino':l}
    if baixo:
        baixo['escolha']+=' queda_limitada'
        casos['Queda menor']=baixo
    for r in rows: r['escolha']=r['escolha'].strip()
    resumo=detalhar(dias,audit,casos,obter)
    salvar(PASTA/'cenarios.csv',rows)
    controle=BASE/'controle_estrategias.csv'
    anteriores=[]
    if controle.exists():
        with controle.open(encoding='utf-8-sig') as f:
            it=csv.DictReader(f,delimiter=';')
            if list(rows[0])!=it.fieldnames: raise ValueError('Controle com colunas diferentes. Lote salvo em resultados.')
            anteriores=[r for r in it if r['lote']!=LOTE]
    salvar(controle,anteriores+rows)
    info=dict(lote=LOTE,sha256_csv=FONTE,sha256_script=CODIGO,capital=CAPITAL,custo=CUSTO,estresse=ESTRESSE,
              corte=CORTE,cenarios=len(rows),positivos=sum(r['lucro_R']>0 for r in rows),
              positivos_ambos=sum(r['treino_R']>0 and r['validacao_R']>0 for r in rows),
              elegiveis=sum(r['elegivel']=='sim' for r in rows),interrompidos=sum(r['interrompido']=='sim' for r in rows))
    (PASTA/'lote.json').write_text(json.dumps(info,indent=2),encoding='utf8')
    (PASTA/'motor.py.txt').write_bytes(Path(__file__).read_bytes())
    print(info)
    for r in resumo:
        print(r['caso'],r['id'],r['lucro_R'],r['validacao_R'],r['dd_R'],r['dd_pct'],r['min_saldo_R'],r['perdas_seguidas'])
if __name__=='__main__': main()

