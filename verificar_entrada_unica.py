"""Testes da pesquisa. Com --navegador, compara também os painéis com o Python."""
import sys
from math import isclose
from entrada_unica import RAIZ, Perfil, indicadores, entradas, padroes, REGRAS, VOLUME
from gerar_painel import tabela


def verificar(tf):
    c = Perfil(minutos=tf)
    dias, _ = c.ler()
    ind = indicadores(c, dias)
    # Verificação independente do filtro de volume e das recorrências, incluindo a troca de pregão.
    hist = {}
    anterior = None
    n = 0
    trs = []
    for dia, x in dias:
        for b, (e, m, l, atr, vol, rel) in zip(x[:-1], ind[dia], strict=True):
            n += 1
            h = hist.setdefault(b.t, [])
            if n >= 600 and len(h) >= 20 and sum(h[-20:]) and vol and atr:
                assert isclose(rel, vol*100/(sum(h[-20:])/20))
            else:
                assert rel is None
            if vol is not None:
                h.append(vol)
            tr = b.h - b.l
            if anterior is not None:
                tr = max(tr, abs(b.h-anterior), abs(b.l-anterior))
                for valor, previo, periodo in zip((e, m, l), medias, (5, 9, 200)):
                    assert isclose(valor, (2*b.c+(periodo-1)*previo)/(periodo+1))
            trs.append(tr)
            esperado = sum(trs)/n if n <= 14 else (13*prev_atr+tr)/14
            assert isclose(atr, esperado)
            medias, anterior, prev_atr = (e,m,l), b.c, atr

    sinais = entradas(c, dias, ind)
    assert len(sinais) == len(REGRAS)*len(VOLUME)*len(c.janelas)
    for (f, v, (ini, fim)), lista in sinais.items():
        assert len(lista) == len({j for j, i, d in lista})
        for j, i, d in lista:
            dia, x = dias[j]
            assert ini <= x[i].t <= fim and 1 <= i < len(x)-1
            # O sinal continua o mesmo se toda a informação da entrada em diante for removida.
            assert (f, d) in padroes(x[:i], ind[dia][:i], i-1)
            pct = ind[dia][i-1][-1]
            assert (pct < v if v == 80 else pct >= v)
    rows = [r for r in tabela(RAIZ/'controle.csv') if r['periodo']==c.periodo]
    assert len(rows) == len(sinais)*2*len(c.stops)*len(c.alvos)
    assert len({r['id'] for r in rows}) == len(rows)
    for r in rows:
        assert r['contratos']==1 and r['operacoes']<=len(dias)
        assert r['operacoes']==r['n_treino']+r['n_validacao']
        assert isclose(r['lucro_R'],r['treino_R']+r['validacao_R'])
        if r['triagem']=='sim':
            assert r['n_validacao']>=25 and r['n_treino']>=100
            assert min(r['treino_estresse_R'],r['validacao_estresse_R'])>0
            assert 2*r['vizinhos_positivos']>r['vizinhos']
    print(c.periodo, len(rows), 'OK')


def navegador():
    from playwright.sync_api import sync_playwright
    from entrada_unica import RAIZ
    with sync_playwright() as pw:
        try: browser=pw.chromium.launch(headless=True)
        except Exception: browser=pw.chromium.launch(channel="msedge",headless=True)
        page=browser.new_page()
        page.set_default_timeout(5000)
        errors=[]
        page.on("pageerror", lambda e: (print(e),errors.append(e)))
        page.goto((RAIZ/'index.html').as_uri())
        print('inicial', page.locator('article').count(), page.locator('tbody tr').count())
        page.select_option('#all','checks')
        print('dois testes',page.locator('tbody tr').count())
        page.select_option('#all','screen')
        print('expandido',page.locator('tbody tr').count())
        assert page.evaluate("document.querySelectorAll('tbody tr').length===estudos.reduce((n,x)=>n+x.info.triagem,0)")
        page.select_option('#all','top')
        links=page.locator('article').evaluate_all("list=>list.map(x=>x.querySelector('tbody tr a').href)")
        for link in links:
            page.goto(link)
            print(page.title(),page.evaluate("active.id"))
            print(page.evaluate("""()=>{
              const seen=new Set()
              for(const list of Object.values(B.sinais)){
                let last=-1
                for(const [j,i,d] of list){
                  if(j<=last||i<1||i>=B.dias[j][1].length-1) throw Error('entrada inválida')
                  last=j
                }
              }
              for(const r of rows){
                const {operations}=simulate(r)
                const v=operations.filter(o=>o.data>=cfg.corte)
                if(v.length!==r.n_validacao||v.reduce((n,o)=>n+o.resultado_R,0)!==r.validacao_R)throw Error(r.id)
              }
              return [rows.length,cfg.triagem,document.documentElement.scrollWidth]
            }"""))
            page.locator('.opDate').first.click()
            print(page.locator('#tradeExtra').inner_text())
            assert page.locator('#bbLines .bbLine').count()==3
            page.click('#bbToggle')
            assert page.locator('#bbLines').count()==0
            page.click('#tradeClose')
            page.evaluate("go('all')")
            page.select_option('#outcome','screen')
            assert page.evaluate('matches.length===cfg.triagem')
            page.select_option('#volume','130')
            assert page.evaluate("matches.every(x=>x.parametro==130)")
            page.evaluate("go('method')")
            page.evaluate("go('portfolio')")
            assert not page.is_visible('#exportMT5')
            page.set_viewport_size(dict(width=375,height=812))
            page.evaluate("go('home')")
            print('mobile',page.evaluate('document.documentElement.scrollWidth'))
            page.set_viewport_size(dict(width=1280,height=900))
        assert not errors
        browser.close()


if __name__ == '__main__':
    for tf in (5, 15):
        verificar(tf)
    if '--navegador' in sys.argv:
        navegador()
