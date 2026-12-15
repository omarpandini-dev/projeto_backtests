import backtest as b
from playwright.sync_api import sync_playwright
from pathlib import Path
import csv
import io
from collections import defaultdict
c=b.Perfil()
with (c.pasta/'cenarios.csv').open(encoding='utf-8-sig') as f:
    catalog={r['id']:r for r in csv.DictReader(f,delimiter=';')}
    top=sorted(catalog.values(),key=lambda r:-int(r['lucro_R']))[:10]
dias,_=c.ler()
ent=b.entradas(c,dias)
results=defaultdict(int)
for row in top:
    f,n,a,z,d,s,g=row['id'].split('-')
    s,g=c.ticks(s),c.ticks(g)
    bal=c.capital
    for j,i,side in ent[f,int(n),int(a),int(z)]:
        if bal<s*c.cent_tick+c.custo:break
        day,x=dias[j]
        k,p,m=b.executar(x,i,side if d=='D' else -side,s,g)
        bal+=p*c.cent_tick-c.custo
        results[day]+=b.reais(p*c.cent_tick-c.custo)
    assert b.reais(bal)==int(row['saldo_R'])
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True)
    pg=browser.new_page(viewport={'width':1440,'height':1000})
    pg.set_default_timeout(5500)
    errs=[]
    pg.on("pageerror",lambda e: (print(e),errs.append(str(e))))
    pg.goto((c.pasta/'painel.html').as_uri())
    assert not errs
    pg.locator('[data-tab="portfolio"]').click()
    assert pg.evaluate('data.balance')==2000
    assert pg.locator('#exportMT5').is_disabled()
    def configs(raw):
        assert raw.endswith(b'\r\n') and b'"' not in raw
        return list(csv.DictReader(io.StringIO(raw.decode('ascii')),delimiter=';'))
    configs_all=configs(pg.evaluate("mt5CSV(index.keys())").encode('ascii'))
    assert [r['id'] for r in configs_all]==list(catalog)
    assert len({int(r['magic']) for r in configs_all})==len(catalog)
    for row in configs_all:
        src=catalog[row['id']]
        assert int(row['magic'])>0
        assert [row[k] for k in ['versao','ativo_base','periodo','max_operacoes_dia','entrada']]==['1','WIN','M5','1','abertura_seguinte']
        for k in ['lote','padrao','parametro','sentido','zeragem','contratos']:
            assert row[k]==src[k]
        for k,col in [('inicio','das'),('fim','ate'),('stop_pontos','stop'),('alvo_pontos','alvo')]:
            assert row[k]==src[col]
    def check_download(ids):
        with pg.expect_download() as event:pg.locator('#exportMT5').click()
        download=event.value
        assert download.suggested_filename=='Astra_MT5.csv'
        content=configs(download.path().read_bytes())
        assert {row['id'] for row in content}==set(ids)
        assert len(content)==len(ids) and all(row in configs_all for row in content)
        assert 'Astra_MT5.csv' in pg.locator('#mt5Status').inner_text()
        print('MT5 OK',len(content))
    pg.locator('#bestTen').click()
    pg.screenshot(path=str(c.pasta/'carteira.png'))
    check_download([r['id'] for r in top])
    assert pg.evaluate('data.per.length')==10
    assert pg.evaluate('data.daily.map(d=>d.n)')==[results[day] for day,x in dias]
    expected=sum(int(r['lucro_R']) for r in top)
    print('lucro e saldo',expected,pg.evaluate('data.balance'))
    assert pg.evaluate('data.balance')==2000+expected
    monthly=defaultdict(int)
    for day,x in dias:monthly[day[:7]]+=results[day]
    assert pg.evaluate('data.monthly.map(m=>m.v)')==list(monthly.values())
    print('meses',dict(monthly))
    pg.locator('#metric button').nth(1).click()
    pg.locator('#curve').hover()
    assert pg.evaluate('portfolioView')=='monthly'
    with pg.expect_download() as dl:pg.locator('#export').click()
    with open(dl.value.path(),encoding='utf-8-sig') as f:
        exported=list(csv.DictReader(f,delimiter=';'))
        assert [int(x['lucro_R']) for x in exported]==list(monthly.values())
        assert int(exported[-1]['saldo_R'])==2000+expected
        assert all(sum(int(m[r['id']]) for r in top)==int(m['lucro_R']) for m in exported)
    pg.locator('#choices input').first.click()
    assert pg.evaluate('data.per.length')==9
    assert pg.evaluate('data.profit')==expected-int(top[0]['lucro_R'])
    pg.reload()
    pg.locator('[data-tab="portfolio"]').click()
    assert pg.evaluate('data.per.length')==9
    pg.locator('#clearPortfolio').click()
    assert pg.evaluate('data.per.length')==0
    assert pg.locator('#exportMT5').is_disabled()
    pg.locator('#clearPortfolio').click()
    assert pg.evaluate('data.per.length')==9
    pg.locator('#clearPortfolio').click()
    pg.locator('[data-tab="all"]').click()
    pg.locator('#search').fill('Falso-12-960-1020-D-500-350')
    pg.locator('#grid .tick input').check()
    pg.locator('#search').fill('Abertura-3-840-955-D-250-200')
    pg.locator('#grid .tick input').check()
    pg.locator('[data-tab="portfolio"]').click()
    print('dupla',pg.evaluate('[data.balance,data.profit,data.dd,data.overlap,data.maxSim]'))
    dupla=['Falso-12-960-1020-D-500-350','Abertura-3-840-955-D-250-200']
    saldo_dupla=2000+sum(int(catalog[k]['lucro_R']) for k in dupla)
    assert pg.evaluate('data.balance')==saldo_dupla
    pg.locator('#choiceAll').click()
    pg.locator('#find').fill('Cor-1-545-1020-D-700-1500')
    pg.locator('#choices input').check()
    assert pg.evaluate('data.balance')==saldo_dupla+int(catalog['Cor-1-545-1020-D-700-1500']['lucro_R'])
    pg.locator('#choices input').uncheck()
    check_download(['Falso-12-960-1020-D-500-350','Abertura-3-840-955-D-250-200'])
    for w in (375,768,1024,1200,1280):
        pg.set_viewport_size({'width':w,'height':1050})
        pg.wait_for_timeout(120)
        print(w,pg.evaluate('[document.body.scrollWidth,innerWidth]'))
        if w in [375,1280]:pg.screenshot(path=str(c.pasta/f'carteira{w}.png'))
        assert pg.evaluate('document.body.scrollWidth===innerWidth')
    pg.locator('#metric button').last.click()
    assert pg.evaluate('portfolioView')=='dd'
    pg.locator('[data-tab="perfect"]').click()
    pg.locator('#grid .tick input').first.check()
    assert pg.evaluate('selected.size')==3
    print('errors',errs)
    assert not errs
    browser.close()
