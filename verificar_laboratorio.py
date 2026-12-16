"""Testes determinísticos do motor e reconciliação dos estudos avançados."""
from perfil import sha
from pathlib import Path
import json, csv, sys
import backtest
from perfil import Bar, Perfil, BASE, reais, hora
from laboratorio import RAIZ, CONFIG, grade
from motor_lab import Regra, BASES, preparar, simular


def micro(c):
    # Tick do WIN = R$ 1, custo por contrato = R$ 3. Distâncias da regra em pontos.
    def caso(barras, lado=1, sinais=(1,), dias=1, **ativar):
        barras=[(1000,1001,998,1001)]+barras+[(1000,1000,1000,1000)]
        x=[Bar(540+5*i,*b) for i,b in enumerate(barras)]
        eventos={('Cor',1):[(i,lado,1,1,{10:1.5},100) for i in sinais]}
        raw=[(str(d),x,eventos) for d in range(dias)]
        return simular(c,raw,'Cor',1,Regra(**ativar))[:2]

    win=(1000,1101,980,1020)
    loss=(1000,1010,930,950)
    neutro=(1000,1005,995,1000)
    a,d=caso([win,neutro,win,neutro,win],sinais=range(1,6),max_operacoes=2,dias=2)
    assert [o['i'] for o in a]==[1,3,1,3] and all(t[2]==19400 for t in d)
    a,d=caso([win,neutro,win,neutro,win],sinais=range(1,6),espera_min=15)
    assert [o['i'] for o in a]==[1,5]
    a,d=caso([loss,neutro,loss],sinais=[1,3],max_perdas=1)
    assert len(a)==1 and d[0][4]=='Perdas consecutivas'
    a,d=caso([loss,neutro,loss],sinais=[1,3],perda_dia=100)
    assert d[0][2]==-10000 and a[-1]['motivo']=='Perda diária'
    a,d=caso([win,neutro,win],sinais=[1,3],meta_dia=125)
    assert d[0][2]==12500 and a[-1]['motivo']=='Meta diária'
    a,d=caso([neutro,(800,805,799,802)],perda_dia=50)
    assert a[0]['liq']==-20300
    a,d=caso([(1000,1101,930,945)])
    assert a[0]['liq']==-7300 and a[0]['motivo']=='Stop duplo'
    a,d=caso([(1000,1100,970,990)])
    assert a[0]['motivo']=='Zeragem'
    a,d=caso([(1000,1045,975,1020),(1020,1024,987,990)],breakeven=200)
    assert a[0]['liq']==0 and a[0]['k']==2 and a[0]['motivo']=='Breakeven'
    a,d=caso([(1000,1020,940,950),(950,980,937,965)],lado=-1,trailing_inicio=250,trailing_distancia=100)
    assert a[0]['saida']==960 and a[0]['liq']==3700
    a,d=caso([win],contratos=2,parcial=250,qtd_parcial=1)
    assert [v[3] for v in a[0]['ordens']]==[2,-1,-1] and a[0]['liq']==14400
    a,d=caso([(1000,1070,980,1050),loss],contratos=2,parcial=250,qtd_parcial=1)
    assert a[0]['liq']==-2600
    b=[(1000,1010,960,965),(960,1090,955,1070)]
    a,d=caso(b,reforco='contra',passo=150,max_reforcos=1)
    assert a[0]['ordens'][1][-1]==980 and a[0]['saida']==1080 and a[0]['liq']==19400
    for limites in [dict(perda_dia=100),dict(max_entradas=1)]:
        a,d=caso(b,reforco='contra',passo=150,max_reforcos=1,**limites)
        assert a[0]['pico']==1 and a[0]['recusas']==1
    a,d=caso([(1000,1050,988,1040),(1040,1121,1020,1100)],reforco='favor',passo=150,max_reforcos=1)
    assert a[0]['ordens'][1][-1]==1020 and a[0]['liq']==19400
    a,d=caso([win],filtros=['vwap','medias','atr','volume'],atr_min=90,volume_min=1.4)
    assert len(a)==1
    for filtro,kwargs in [('volume',{'volume_min':2}),('atr',{'atr_min':101}),('medias',{'lado':-1}),('vwap',{'lado':-1})]:
        assert not caso([win],filtros=[filtro],**kwargs)[0]
    print('OK: saídas, limites, reentradas, filtros, parciais e reforços')


def publicado(c):
    padrao=sha(json.dumps(json.loads(CONFIG.read_text(encoding='utf-8-sig')),sort_keys=True).encode())
    pastas=[]
    for p in RAIZ.glob('*/estudo.json'):
        meta=json.loads(p.read_text(encoding='utf8'))
        if meta['base']==c.lote and meta['sha256_config']==padrao:pastas.append(p.parent)
    pasta=max(pastas,key=lambda p:(p/'estudo.json').stat().st_mtime)
    s=(pasta/'painel.html').read_text(encoding='utf8')
    db=json.loads(s.split('const DB=',1)[1].split(';\n',1)[0])
    with (pasta/'cenarios.csv').open(encoding='utf-8-sig') as f:
        resumo=list(csv.DictReader(f,delimiter=';'))
    assert len(resumo)==len(db['itens'])==db['meta']['cenarios']
    assert len({r['id'] for r in resumo})==len(resumo)
    dias,_=c.ler()
    orig=backtest.entradas(c,dias)
    qtd=0
    for item,r in zip(db['itens'],resumo):
        regra=item['regra']
        assert r['id']==item['res']['id']
        saldo=c.capital
        last=-1
        ordens=0
        for j,n,sig,d,pnl,balance,custo,ev in item['ops']:
            ordens=ordens+1 if last==j else 1
            assert n==ordens and (not regra['max_operacoes'] or n<=regra['max_operacoes'])
            assert last<j or sig>fim
            assert ev[0][0]==sig+c.tf and ev[-1][0]<=c.limite
            qtd+=1
            fim=ev[-1][0]
            last=j
            pos=bruto=lots=0
            for evento in ev:
                if len(evento)==3:continue
                t,kind,p,change,held,avg=evento
                pos+=change
                assert pos==held and 0<=pos<=regra['max_contratos']
                bruto-=d*p*change
                lots+=max(0,change)
            assert pos==0 and custo==lots*c.p['custo']
            assert round(100*pnl)==bruto*c.cent_tick//c.qtd-round(custo*100)
            saldo+=round(100*pnl)
            assert saldo==round(100*balance)
        assert reais(saldo)==item['res']['saldo_R']
        if r['variante']=='Base' and r['setup'] in BASES:
            candles=orig.get((r['setup'],float(r['parametro']),545,1020),[])
            assert len(candles)==len(item['ops']) or r['interrompido']=='sim'
            for (j,i,d),op in zip(candles,item['ops']):
                x=dias[j][1]
                k,p,_=backtest.executar(x,i,d,c.ticks(regra['stop']),c.ticks(regra['alvo']))
                assert (j,x[i].t,x[k].t,d,reais(p*c.cent_tick-c.custo))==(op[0],op[7][0][0],op[7][-1][0],op[3],op[4])
    print('OK',c.periodo,len(resumo),'cenários',qtd,'operações')
    return pasta


def browser(pastas):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b=p.chromium.launch(headless=True)
        pg=b.new_page(viewport={'width':1440,'height':1000})
        pg.set_default_timeout(6000)
        errs=[]
        pg.on('pageerror',lambda e:(errs.append(e),print(e)))
        pg.goto((RAIZ.parent/'index.html').as_uri())
        pg.locator('a[href="laboratorio/index.html"]').click()
        for pasta in pastas:
            pg.goto((RAIZ/'index.html').as_uri())
            pg.locator(f'a[href="{pasta.name}/painel.html"]').click()
            pg.locator('#equity svg').wait_for()
            pg.select_option('#filter','robust')
            assert pg.evaluate("shown.every(r=>r.treino_R>0&&r.validacao_R>0&&r.estresse_R>0&&r.operacoes_validacao>=25)")
            pg.locator('#clear').click()
            pg.select_option('#setup','Cor')
            pg.select_option('#variant','Medio')
            pg.select_option('#opFilter','plus')
            pg.locator('#ops button').first.click()
            assert 'Reforço contra' in pg.locator('#events').inner_text()
            pg.keyboard.press('Escape')
            pg.select_option('#variant','Parcial')
            assert pg.evaluate("entries[$('compare').value].res.variante==='Dupla'")
            pg.select_option('#compare','')
            assert pg.locator('#equity polyline').count()==1
            pg.select_option('#opFilter','part')
            pg.locator('#ops button').first.click()
            assert 'Parcial' in pg.locator('#events').inner_text()
            pg.locator('#close').click()
            pg.locator('#clear').click()
            pg.select_option('#sort','validacao_R')
            pg.locator('#results button').first.click()
            for w in [375,768,1440]:
                pg.set_viewport_size(dict(width=w,height=950))
                pg.wait_for_timeout(140)
                assert pg.evaluate('document.body.scrollWidth<=innerWidth')
            assert pg.evaluate("""() => {
              for(let i=0;i<entries.length;i++){
                select(i);
                if(/NaN|Infinity|undefined/.test($('analysis').innerHTML))return false;
              } return true
            }""")
            assert not errs,errs
        b.close()
        print('OK: navegação, filtros, gráficos e eventos')


if __name__=='__main__':
    micro(Perfil())
    if '--micro' not in sys.argv:
        pastas=[publicado(Perfil(minutos=m)) for m in (5,15)]
        if '--navegador' in sys.argv:browser(pastas)
