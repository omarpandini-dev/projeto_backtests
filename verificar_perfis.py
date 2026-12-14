"""Verifica M5 → M15 e um ativo fictício M1 → M10, sem registrar dados fictícios no controle real."""
from pathlib import Path
from tempfile import TemporaryDirectory
import csv, json, sys
from perfil import BASE, Perfil, Bar, hora
import astra
import backtest

def dados(path):
    with path.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f,delimiter=';'))

def rejeitar(fn):
    try:fn()
    except ValueError:return
    raise AssertionError('Esperava rejeição da configuração inválida')

def exemplo(tmp):
    p=json.loads((BASE/'perfis'/'EXEMPLO.json').read_text(encoding='utf-8-sig'))
    p.update(arquivo='teste.csv',abertura='10:00',zeragem='11:00',ultimo_candle_fonte='11:00',
             janelas=[['10:10','10:50']],stops=[0.1],alvos=[0.15],capital=500,valor_ponto=2)
    file=tmp/'teste.json'
    file.write_text(json.dumps(p),encoding='utf8')
    path=tmp/'teste.csv'
    dias=['2025-01-02','2025-12-30','2026-01-02','2026-01-05','2026-01-06']
    with path.open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f,delimiter=';')
        w.writerow(['Data','Abertura','Maxima','Minima','Fechamento'])
        for j,dia in enumerate(dias):
            for k in range(61):
                if (j,k) in [(3,12),(4,60)]:continue
                v=1000+k
                w.writerow([dia+' '+hora(600+k),v/100,(v+1)/100,(v-1)/100,(v+1)/100])
    c=Perfil(file,saida=tmp/'out')
    x,audit=c.ler()
    assert len(x)==4 and audit[-1]['exclusao']=='sem zeragem'
    assert len(x[0][1])==7 and x[0][1][0]==Bar(600,1000,1010,999,1010)
    assert x[3][1][0].t==620 and audit[3]['faltas']=='10:12'
    assert c.cent_tick==200 and c.custo==150
    rejeitar(lambda:Perfil(file,7))
    d=tmp/'invalido.json'
    for mod in [dict(stops=[0.015]),dict(zeragem='10:59'),dict(grade='ajustada_win')]:
        d.write_text(json.dumps({**p,**mod}),encoding='utf8')
        rejeitar(lambda:Perfil(d))
    astra.executar(c)
    rows=dados(c.pasta/'cenarios.csv')
    r=next(x for x in rows if x['padrao']=='Cor' and x['sentido']=='direto')
    assert r['lucro_R']=='114' and r['saldo_R']=='614' and r['operacoes']=='4',r
    assert r['custo_R']=='1,5' and r['stop']=='0,1'
    astra.executar(c,excel=False)
    assert len(dados(c.raiz/'controle_estrategias.csv'))==len(rows)
    return c

def testar_browser(casos):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True)
        pg=browser.new_page(viewport=dict(width=1366,height=900))
        erros=[]
        pg.on('pageerror',lambda e:erros.append(str(e)))
        for c in casos:
            print('Navegador:',c.ativo,c.periodo)
            pg.goto((c.raiz/'index.html').resolve().as_uri())
            pg.select_option('#periodo',c.periodo)
            pg.locator(f'a[href="{c.lote}/painel.html"]').click(timeout=4000)
            pg.wait_for_url('**/painel.html',timeout=10000)
            pg.locator('#curve svg').wait_for(timeout=10000)
            assert not erros,erros
            assert pg.evaluate("rows.every(r=>simulate(r).operations.length===r.operacoes)")
            assert pg.evaluate("cfg.ativo+' '+cfg.periodo")==c.ativo+' '+c.periodo
            pg.locator('[data-tab="portfolio"]').click()
            pg.locator('#bestTen').click()
            assert pg.evaluate("Math.abs(data.per.reduce((s,t)=>s+t.r.lucro_R,0)-data.profit)<1e-6")
            if c.ativo=='EXEMPLO':assert pg.evaluate('data.monthly.length')==3
            with pg.expect_download() as dl:pg.locator('#exportMT5').click()
            content=dados(dl.value.path())
            assert content and all(x['ativo_base']==c.ativo and x['periodo']==c.periodo for x in content)
            if c.ativo=='EXEMPLO':assert content[0]['stop_pontos']=='0.1'
            for aba in ['method','perfect','all','home']:
                pg.locator('[data-tab="'+aba+'"]').click()
            assert not erros,erros
        browser.close()

def main():
    m5,m15=Perfil(),Perfil(minutos=15)
    rejeitar(lambda:Perfil(minutos=1))
    dias=dict(m5.ler()[0])
    maiores=dict(m15.ler()[0])
    assert len(maiores)==len(dias)==178
    for dia,x in maiores.items():
        orig={r.t:r for r in dias[dia]}
        for t,o,h,l,v in x[:-1]:
            a,b,c=[orig[t+offset] for offset in (0,5,10)]
            assert (o,h,l,v)==(a.o,max(a.h,b.h,c.h),min(a.l,b.l,c.l),c.c)
        assert x[-1].o==orig[m15.limite].o
    assert len(dados(m15.pasta/'cenarios.csv'))==6060
    with TemporaryDirectory(dir=BASE) as pasta:
        teste=exemplo(Path(pasta))
        if '--navegador' in sys.argv:testar_browser([m5,m15,teste])
    print('OK: WIN M5, WIN M15, EXEMPLO M10')

if __name__=='__main__':main()
