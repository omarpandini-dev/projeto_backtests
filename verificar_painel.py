from playwright.sync_api import sync_playwright
from pathlib import Path
from perfil import Perfil
pasta=Perfil().pasta
import csv
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True)
    pg=browser.new_page(viewport={'width':1440,'height':970})
    errs=[]
    pg.on("pageerror",lambda e: (print(e),errs.append(str(e))))
    pg.goto((pasta/'painel.html').as_uri())
    assert not errs
    pg.screenshot(path=str(pasta/'desktop.png'))
    print(pg.evaluate("rows.map(r=>simulate(r).operations.length).length"))
    pg.locator('#curve').hover()
    assert pg.locator('#curve .tooltip').inner_text().strip()
    pg.locator('#metric button').last.click()
    pg.locator('#opSel').select_option('neg')
    assert pg.evaluate("ops().length===data.operations.filter(t=>t.resultado_R<0).length")
    pg.locator('nav button').nth(2).click()
    assert pg.evaluate('matches.length===rows.filter(r=>r.pior_R>=0&&r.lucro_R>0).length')
    n=pg.evaluate('Math.min(6, Math.max(...perfect.map(r=>r.operacoes)))')
    pg.locator('#nmin').fill(str(n))
    expected=pg.evaluate('n=>perfect.filter(r=>r.operacoes>=n).length',n)
    assert pg.evaluate('matches.length')==expected
    with pg.expect_download() as dl:pg.locator('#export').click()
    with open(dl.value.path(),encoding='utf-8-sig') as f:
        assert len(list(csv.DictReader(f,delimiter=';')))==expected
    first=pg.evaluate('matches[0].id')
    pg.locator('#grid .pick').first.click()
    assert pg.evaluate('active.id')==first
    pg.locator('nav button').nth(1).click()
    pg.locator('#outcome').select_option('both')
    assert pg.evaluate('matches.length===rows.filter(r=>r.treino_R>0&&r.validacao_R>0).length')
    pg.locator('.pag button').last.click()
    pg.locator('#search').fill('xyz')
    assert pg.evaluate('matches.length')==0
    pg.locator('nav button').last.click()
    assert pg.locator('#export').is_enabled()
    pg.locator('nav button').first.click()
    pg.locator('.control select').select_option(index=0)
    for width in (375,412,768,1024,1280):
        pg.set_viewport_size({'width':width,'height':920})
        pg.wait_for_timeout(130)
        print(width,pg.evaluate('[document.body.scrollWidth,innerWidth]'))
        if width in [375,1280]:pg.screenshot(path=str(pasta/f'layout{width}.png'))
    print('errors',errs)
    assert not errs
    browser.close()
