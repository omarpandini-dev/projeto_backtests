"""Motor de pesquisa intradiária em ticks inteiros. CLI em astra.py."""
from collections import defaultdict
from statistics import median, pstdev
from functools import lru_cache
import csv, json, os
from itertools import product
from perfil import BASE, Perfil, hora, reais

def br(x):
    if isinstance(x,float):
        return f'{x:.6f}'.rstrip('0').rstrip('.').replace('.',',')
    return x
def salvar(path,rows,colunas=None):
    tmp=path.with_suffix('.tmp')
    with tmp.open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f,delimiter=';')
        w.writerow(rows[0].keys() if rows else colunas)
        for row in rows:
            assert row.keys()==rows[0].keys()
            w.writerow([br(row[k]) for k in rows[0]])
    os.replace(tmp,path)

def sinal(c,x,i):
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
    for n in c.periodos_canal:
        if i<=n: continue
        r=x[i-1-n:i-1]
        h,l=max(v.h for v in r),min(v.l for v in r)
        if b.c>h: yield 'Canal',n,1
        if b.c<l: yield 'Canal',n,-1
        if l<=b.c<=h:
            if b.h>h and b.l>=l: yield 'Falso',n,-1
            if b.l<l and b.h<=h: yield 'Falso',n,1
        if x[0].t==c.abertura:
            h,l=max(v.h for v in x[:n]),min(v.l for v in x[:n])
            if b.c>h and x[i-2].c<=h: yield 'Abertura',n,1
            if b.c<l and x[i-2].c>=l: yield 'Abertura',n,-1
    for n in (60,75):
        if 100*(b.h-max(b.o,b.c))>=n*(b.h-b.l): yield 'Pavio',n,-1
        if 100*(min(b.o,b.c)-b.l)>=n*(b.h-b.l): yield 'Pavio',n,1
    if i>=20:
        closes=[v.c for v in x[i-20:i]]
        m=sum(closes)/20
        if abs(b.c-m)>2*pstdev(closes): yield 'Bollinger',20,1 if b.c>m else -1
    if x[0].t==c.abertura:
        for n in c.deslocamentos:
            if abs(b.c-x[0].o)>n: yield 'Deslocamento',c.preco(n),1 if b.c>x[0].o else -1

def entradas(c,dias):
    grupos=defaultdict(list)
    ultimo=max(z for a,z in c.janelas)
    for j,(_,x) in enumerate(dias):
        vistos=set()
        for i in range(1,len(x)):
            if x[i].t>ultimo: break
            for f,n,d in sinal(c,x,i):
                if not d: continue
                for a,z in c.janelas:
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
        if gap>=alvo+1: return k,alvo,'gap_alvo'
        if k==len(x)-1: return k,gap,'horario'
        pior,melhor=(b.l-entrada,b.h-entrada) if d==1 else (entrada-b.h,entrada-b.l)
        if pior<=-stop: return k,-stop,'duplo_stop' if melhor>=alvo+1 else 'stop'
        if melhor>=alvo+1: return k,alvo,'alvo'
    raise ValueError('Falta horário de saída')

def metricas(vals):
    pico=saldo=dd=0
    for v in vals:
        saldo+=v
        pico=max(pico,saldo)
        dd=max(dd,pico-saldo)
    return saldo,dd
def conta(c,trades,stop,custo):
    saldo=c.capital
    for k,t in enumerate(trades):
        if saldo<stop*c.cent_tick+custo: return trades[:k],True
        saldo+=t[3]*c.cent_tick-custo
    return trades,False

def avaliar(c,trades,stop,corte):
    ativos,pausa=conta(c,trades,stop,c.custo)
    altos,fim6=conta(c,trades,stop,c.estresse)
    net=[t[3]*c.cent_tick-c.custo for t in ativos]
    n=len(net)
    m=sum(t[0]<corte for t in ativos)
    lucro,dd=metricas(net)
    tr,ddt=metricas(net[:m])
    va,ddv=metricas(net[m:])
    blocos=[sum(v for t,v in zip(ativos[:m],net) if corte*b//3<=t[0]<corte*(b+1)//3) for b in range(3)]
    perda=-sum(v for v in net if v<0)
    e=[t[3]*c.cent_tick-c.estresse for t in altos]
    apto=m>=45 and ddt<=70000 and tr>0 and sum(v>0 for v in blocos)>=2
    res=dict(operacoes=n,lucro_R=lucro,saldo_R=c.capital+lucro,retorno_pct=100*lucro/c.capital,
        dd_R=dd,acerto_pct=100*sum(v>0 for v in net)/n if n else 0,
        fator_lucro=(lucro+perda)/perda if perda else '',media_R=lucro/n if n else 0,
        pior_R=min(net,default=0),melhor_R=max(net,default=0),duplos=sum(t[4]=='duplo_stop' for t in ativos),
        interrompido='sim' if pausa else 'nao',n_treino=m,treino_R=tr,dd_treino_R=ddt,
        bloco1_R=blocos[0],bloco2_R=blocos[1],bloco3_R=blocos[2],n_validacao=n-m,
        validacao_R=va,dd_validacao_R=ddv,estresse_R=sum(e),validacao_estresse_R=sum(v for v,t in zip(e,altos) if t[0]>=corte),
        parou_estresse='sim' if fim6 else 'nao',elegivel='sim' if apto else 'nao')

    return {k:reais(v) if k.endswith('_R') else v for k,v in res.items()}

def rodar(c,dias):
    corte=sum(d<c.corte for d,x in dias)
    @lru_cache(maxsize=250000)
    def saida(j,i,d,s,a):
        k,p,m=executar(dias[j][1],i,d,s,a)
        return (j,i,d,p,m,k)
    rows=[]; ref={}
    for (f,n,ini,fim),ent in sorted(entradas(c,dias).items()):
        for direcao in (1,-1):
            grade={}
            for s,a in product(c.stops,c.alvos):
                chave=f'{f}-{n}-{ini}-{fim}-{"D" if direcao==1 else "I"}-{c.preco(s)}-{c.preco(a)}'
                trades=[saida(j,i,d*direcao,s,a) for j,i,d in ent]
                res=avaliar(c,trades,s,corte)
                row=dict(lote=c.lote,ativo=c.ativo,periodo=c.periodo,id=chave,padrao=f,parametro=n,sentido='direto' if direcao==1 else 'inverso',
                    das=hora(ini),ate=hora(fim),stop=c.preco(s),alvo=c.preco(a),contratos=c.qtd,inicial_R=reais(c.capital),custo_R=reais(c.custo),
                    zeragem=hora(c.limite),inicio=dias[0][0],validar_desde=c.corte,fim=dias[-1][0],**res)
                grade[s,a]=row
                rows.append(row)
                ref[chave]=(ent,direcao,s,a)
            for (s,a),row in grade.items():
                viz=[r for (u,v),r in grade.items() if abs(c.stops.index(s)-c.stops.index(u))<=1 and abs(c.alvos.index(a)-c.alvos.index(v))<=1]
                ind=lambda r:r['treino_R']/(200+r['dd_treino_R'])
                row['nota_treino']=(ind(row)+median(ind(r) for r in viz))/2
                row['escolha']=''
    candidatos=sorted((r for r in rows if r['elegivel']=='sim'),key=lambda r:-r['nota_treino'])
    familias={}
    for r in candidatos: familias.setdefault(r['padrao'],r)
    if not rows:raise ValueError('Nenhum sinal nas janelas. Confira horários e período.')
    lider=candidatos[0] if candidatos else None
    if lider:lider['escolha']='treino'
    ativos=[r for r in rows if r['interrompido']=='nao']
    historico=max(ativos or rows,key=lambda r:r['lucro_R'])
    historico['escolha']+=' historico'
    def obter(r):
        ent,direcao,s,a=ref[r['id']]
        return [saida(j,i,d*direcao,s,a) for j,i,d in ent]
    return rows,list(familias.values()),lider,historico,obter

def detalhar(c,dias,nomes,obter):
    saidas=[]; resumo=[]; mensal=[]; testes=[]; curvas=[]
    corte=sum(d<c.corte for d,x in dias)
    for nome,r in nomes.items():
        s,a=c.ticks(r['stop']),c.ticks(r['alvo'])
        trades=obter(r)
        ativos,_=conta(c,trades,s,c.custo)
        saldo=pico=c.capital
        nperdas=seq=0
        dd_pct=0
        mapa={t[0]:t for t in ativos}
        diario=[]
        for j,(dia,x) in enumerate(dias):
            v=0
            if j in mapa:
                _,i,d,p,m,k=mapa[j]
                v=p*c.cent_tick-c.custo
                saldo+=v
                pico=max(pico,saldo)
                dd_pct=max(dd_pct,(pico-saldo)/pico*100)
                seq=seq+1 if v<0 else 0
                nperdas=max(nperdas,seq)
                saidas.append(dict(caso=nome,id=r['id'],data=dia,fase='treino' if dia<c.corte else 'validacao',
                    sinal=hora(x[i-1].t),entrada=hora(x[i].t),lado='compra' if d==1 else 'venda',
                    preco=c.preco(x[i].o),stop=c.preco(x[i].o-d*s),alvo=c.preco(x[i].o+d*a),
                    saida=hora(x[k].t),preco_saida=c.preco(x[i].o+d*p),motivo=m,pontos=c.preco(p),
                    bruto_R=reais(p*c.cent_tick),custo_R=reais(c.custo),resultado_R=reais(v),
                    saldo_R=reais(saldo),queda_R=reais(pico-saldo)))
            diario.append(v)
            if j>=len(curvas):curvas.append(dict(data=dia))
            curvas[j][nome]=reais(saldo)
        assert reais(saldo)==r['saldo_R'] and reais(metricas(diario)[1])==r['dd_R']
        for mes in sorted({d[:7] for d,x in dias}):
            indices=[j for j,(d,x) in enumerate(dias) if d[:7]==mes]
            vs=[diario[j] for j in indices if j in mapa]
            mensal.append(dict(caso=nome,mes=mes,operacoes=len(vs),ganhos=sum(v>0 for v in vs),perdas=sum(v<0 for v in vs),
                resultado_R=reais(sum(vs)),saldo_R=curvas[indices[-1]][nome]))
        atrasados=[]
        for j,i,d,p,m,k in trades:
            x=dias[j][1]
            if i+1>=len(x)-1:continue
            k,p,m=executar(x,i+1,d,s,a)
            atrasados.append((j,i+1,d,p,m,k))
        for teste,ts in [('Base',trades),('Somente dias completos',[t for t in trades if dias[t[0]][0] in c.completos]),
                         (f'Entrada {c.tf} min depois',atrasados)]:
            mt=avaliar(c,ts,s,corte)
            testes.append(dict(caso=nome,id=r['id'],teste=teste,**{k:mt[k] for k in ('operacoes','treino_R','validacao_R','lucro_R','saldo_R','dd_R','estresse_R','validacao_estresse_R','interrompido','parou_estresse')}))
        resumo.append(dict(caso=nome,**r,dd_pct=dd_pct,min_saldo_R=min(reais(c.capital),min(curva[nome] for curva in curvas)),
            perdas_seguidas=nperdas,meses_positivos=sum(m['resultado_R']>0 for m in mensal if m['caso']==nome)))
    cabecalho='caso id data fase sinal entrada lado preco stop alvo saida preco_saida motivo pontos bruto_R custo_R resultado_R saldo_R queda_R'.split()
    for nome,items in [('operacoes',saidas),('resumo',resumo),('mensal',mensal),('sensibilidade',testes),('saldos',curvas)]:
        salvar(c.pasta/(nome+'.csv'),items,cabecalho)

def calcular(c):
    dias,audit=c.ler()
    rows,familias,l,h,obter=rodar(c,dias)
    pasta=c.pasta
    pasta.mkdir(parents=True,exist_ok=True)
    salvar(pasta/'pregoes.csv',audit)
    baixo=max((r for r in rows if r['dd_R']<=500 and r['n_validacao']>=25 and r['validacao_estresse_R']>0
               and r['treino_R']>0 and r['interrompido']=='nao'),key=lambda r:r['lucro_R'],default=None)
    casos={'Histórico':h}
    if l:casos['Treino']=l
    if baixo:
        baixo['escolha']+=' queda_limitada'
        casos['Queda menor']=baixo
    for r in rows:r['escolha']=r['escolha'].strip()
    detalhar(c,dias,casos,obter)
    salvar(pasta/'familias.csv',familias,rows[0].keys())
    salvar(pasta/'cenarios.csv',rows)
    controle=c.raiz/'controle_estrategias.csv'
    anteriores=[]
    if controle.exists():
        with controle.open(encoding='utf-8-sig') as f:
            it=csv.DictReader(f,delimiter=';')
            if list(rows[0])!=it.fieldnames:raise ValueError('Controle com colunas diferentes. Lote salvo em estudos.')
            anteriores=[r for r in it if r['lote']!=c.lote]
    salvar(controle,anteriores+rows)
    info=dict(lote=c.lote,sha256_csv=c.dados_hash,sha256_motor=c.motor_hash,sha256_perfil=c.perfil_hash,
              ativo=c.ativo,periodo=c.periodo,nome=c.p['nome'],minutos=c.tf,fonte=c.fonte,
              tick=float(c.tick),cent_tick=c.cent_tick,valor_ponto=c.p['valor_ponto'],contratos=c.qtd,
              abertura=hora(c.abertura),zeragem=hora(c.limite),grade=c.p['grade'],
              capital=reais(c.capital),custo=reais(c.custo),estresse=reais(c.estresse),
              corte=c.corte,inicio=dias[0][0],fim=dias[-1][0],pregoes=len(dias),excluidos=len(audit)-len(dias),
              candles=sum(len(x)-1 for d,x in dias),incompletos=sum(d not in c.completos for d,x in dias),
              cenarios=len(rows),positivos=sum(r['lucro_R']>0 for r in rows),
              positivos_ambos=sum(r['treino_R']>0 and r['validacao_R']>0 for r in rows),
              elegiveis=sum(r['elegivel']=='sim' for r in rows),interrompidos=sum(r['interrompido']=='sim' for r in rows))
    if c.mensal:
        import fonte_mt5
        info['mt5']=fonte_mt5.exportar(c,dias)
    for nome,obj in [('lote',info),('perfil',c.p)]:
        (pasta/(nome+'.json')).write_text(json.dumps(obj,indent=2,ensure_ascii=False),encoding='utf8')
    for nome in c.motor:
        (pasta/(nome+'.txt')).write_bytes((BASE/nome).read_bytes())
    return dias,info

if __name__=='__main__':
    from astra import main
    main()
