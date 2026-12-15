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

def conferir_pastas(tmp,win):
    # Mesmo CSV em dois locais, com um terceiro ativo em uma pasta irmã.
    origem=win.arq/next(iter(win.fontes))
    pasta=tmp/'data'/'win'
    pasta.mkdir(parents=True)
    (pasta/origem.name).write_bytes(origem.read_bytes())
    outro=tmp/'data'/'outro'
    outro.mkdir()
    (outro/origem.name).write_text('arquivo fora da pasta configurada',encoding='utf8')
    perfil=tmp/'mensal.json'
    def abrir(caminho,**mudancas):
        perfil.write_text(json.dumps({**win.p,'arquivo':caminho,**mudancas}),encoding='utf8')
        return Perfil(perfil,saida=tmp/'publicados')
    inicial=abrir('data/win')
    assert inicial.fontes=={origem.name:win.fontes[origem.name]}
    inicial.pasta.mkdir(parents=True)
    (inicial.pasta/'perfil.json').write_text(json.dumps(inicial.p),encoding='utf8')
    (inicial.pasta/'lote.json').write_text(json.dumps(dict(lote=inicial.lote,
        sha256_csv=inicial.dados_hash,sha256_motor=inicial.motor_hash)),encoding='utf8')
    copia=tmp/'nova'/'win'
    copia.mkdir(parents=True)
    (copia/origem.name).write_bytes(origem.read_bytes())
    assert abrir('nova/win').lote==inicial.lote
    assert abrir('nova/win',capital=win.p['capital']+1).lote!=inicial.lote
    rejeitar(lambda:abrir('data/ausente'))

def main():
    m5,m15=Perfil(),Perfil(BASE/'perfis'/'WIN_M15.json')
    assert m5.arq==m15.arq==BASE/'data'/'win'
    assert m15.lote==Perfil(minutos=15).lote
    rejeitar(lambda:Perfil(minutos=1))
    dias=dict(m5.ler()[0])
    maiores=dict(m15.ler()[0])
    assert maiores.keys()==dias.keys() and len(dias)>0
    assert len(m5.extras)==sum(arq['linhas'] for arq in m5.manifesto)
    assert len(m5.indicadores)==sum(len(x)-1 for x in dias.values())
    for dia,x in maiores.items():
        orig={r.t:r for r in dias[dia]}
        for t,o,h,l,v in x[:-1]:
            a,b,c=[orig[t+offset] for offset in (0,5,10)]
            assert (o,h,l,v)==(a.o,max(a.h,b.h,c.h),min(a.l,b.l,c.l),c.c)
            partes=[m5.indicadores[dia,t+offset] for offset in (0,5,10)]
            agregado=m15.indicadores[dia,t]
            for col in ('real_volume','tick_volume','delta_validated'):
                vals=[p[col] for p in partes]
                assert agregado[col]==(None if None in vals else sum(vals))
            for col in ('ema9','vwap_hlc3_real_volume_daily','vwap_trade_observed_validated_daily'):
                assert agregado[col]==partes[-1][col]
        assert x[-1].o==orig[m15.limite].o
    for c in (m5,m15):
        info=json.loads((c.pasta/'lote.json').read_text(encoding='utf8'))
        assert len(dados(c.pasta/'cenarios.csv'))==info['cenarios']>0
        assert info['candles']==len(c.indicadores)
        assert info['mt5']['linhas']==len(c.extras)
        with (c.pasta/'candles.csv').open(encoding='utf-8-sig') as f:
            for row,((dia,t),vals) in zip(csv.DictReader(f,delimiter=';'),c.indicadores.items(),strict=True):
                assert row['data']==dia and row['hora']==hora(t)
                for k in ('real_volume','tick_volume','delta_validated','vwap_hlc3_real_volume_daily'):
                    col=k+('_fonte' if c.tf!=c.fonte and k.startswith('vwap') else '')
                    v=row[col]
                    assert (None if v=='N/D' else float(v.replace(',','.')))==vals[k]
    with TemporaryDirectory(dir=BASE) as pasta:
        conferir_pastas(Path(pasta),m5)
        teste=exemplo(Path(pasta))
        if '--navegador' in sys.argv:testar_browser([m5,m15,teste])
    print('OK: WIN M5, WIN M15, EXEMPLO M10')

if __name__=='__main__':main()
