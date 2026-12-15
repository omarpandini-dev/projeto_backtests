"""Confere a lista local em um navegador isolado, sem tocar no terminal."""
from pathlib import Path
import json
from perfil import Perfil
from playwright.sync_api import sync_playwright, expect

root=Path(__file__).resolve().parent/'estudos'

def conferir_limites(panel):
    dd=panel.locator('#maxDD')
    lucro=panel.locator('#minProfit')
    dd.fill('200')
    lucro.fill('500')
    panel.locator('#nmin').fill('10')
    assert panel.evaluate("""matches.length===rows.filter(r=>
        r.dd_R<=200 && r.lucro_R>=500 && r.operacoes>=10).length""")
    dd.fill('0')
    lucro.fill('')
    assert panel.evaluate('matches.length===rows.filter(r=>r.dd_R===0 && r.operacoes>=10).length')
    dd.fill('-5')
    expect(panel.locator('#limitError')).to_be_visible()
    dd.fill('1.000,50')
    lucro.fill('-25,50')
    assert panel.evaluate("""matches.length===rows.filter(r=>
        r.dd_R<=1000.5 && r.lucro_R>=-25.5 && r.operacoes>=10).length""")
    panel.locator('#filters button').click()
    expect(dd).to_have_value('')
    expect(lucro).to_have_value('')
    assert panel.evaluate('matches.length===rows.length')

with sync_playwright() as p:
    browser=p.chromium.launch(headless=True)
    ctx=browser.new_context()
    ctx.set_default_timeout(5000)
    errors=[]
    ctx.on('page',lambda pg:pg.on('pageerror',lambda err:errors.append(str(err))))
    panel=ctx.new_page()
    for i,tf in enumerate(('M15','M5')):
        panel.goto((Perfil(minutos=int(tf[1:])).pasta/'painel.html').as_uri())
        panel.locator('[data-tab=all]').click()
        expect(panel.locator('#filters #robotFilter')).to_have_accessible_name('Robôs')
        conferir_limites(panel)
        panel.locator('#search').fill('Abertura-3-840-955-D-700-200')
        if tf=='M5':
            dd,lucro=panel.evaluate('[matches[0].dd_R,matches[0].lucro_R]')
            panel.locator('#maxDD').fill(str(dd))
            panel.locator('#minProfit').fill(str(lucro))
            expect(panel.locator('#grid .pick')).to_have_count(1)
            panel.locator('#maxDD').fill(f'{dd-0.01:.2f}'.replace('.',','))
            expect(panel.locator('#grid .pick')).to_have_count(0)
            panel.locator('#maxDD').fill('')
            panel.locator('#minProfit').fill(f'{lucro+0.01:.2f}'.replace('.',','))
            expect(panel.locator('#grid .pick')).to_have_count(0)
            panel.locator('#minProfit').fill('')
        expected='Adicionado · Testado no MT5' if tf=='M5' else 'Adicionar a Meus robôs'
        expect(panel.locator('#grid .robotAdd')).to_contain_text(expected)
        panel.locator('#search').fill('Abertura-3-840-955-D-250-200')
        expect(panel.locator('#grid .robotAdd')).to_contain_text('Adicionar a Meus robôs')
        panel.locator('#search').fill('')
        link=panel.locator('#grid .robotAdd').first
        expect(link).to_contain_text('Adicionar a Meus robôs')
        panel.locator('#grid input[type=checkbox]').first.check()
        expect(link).to_contain_text('Adicionar a Meus robôs')
        with ctx.expect_page() as popup:
            link.click()
        reg=popup.value
        expect(reg.locator('article')).to_have_count(2 if not i else 4)
        expect(reg.locator('#warning')).to_be_empty()
        expect(link).to_contain_text('Adicionado · Candidato')
        panel.bring_to_front()
        link.click()
        expect(reg.locator('#msg')).to_contain_text('Cadastro localizado')
        expect(reg.locator('article')).to_have_count(2 if not i else 4)
        if not i:
            panel.locator('#grid .robotAdd').nth(1).click()
            expect(reg.locator('article')).to_have_count(3)
            reg.locator('#study').select_option(label='WIN M15')
            expect(reg.locator('article')).to_have_count(2)
            reg.close()
    card=reg.locator('article').first
    card.locator('select').select_option(label='Em teste')
    expect(link).to_contain_text('Adicionado · Em teste')
    panel.locator('#robotFilter').select_option('added')
    expect(panel.locator('#grid .robotAdd')).to_have_count(2)
    panel.locator('#robotFilter').select_option('missing')
    assert panel.evaluate('matches.length===rows.length-2')
    panel.locator('#robotFilter').select_option('archived')
    expect(panel.locator('#grid .robotAdd')).to_have_count(0)
    card.locator('summary').click()
    card.locator('input').fill('Meu robô')
    card.locator('textarea').fill('<b>Teste</b>')
    card.locator('form button').click()
    reg.reload()
    expect(card.locator('h2')).to_have_text('Meu robô')
    expect(card.locator('.note')).to_have_text('<b>Teste</b>')
    reg.locator('#stage').select_option(label='Em teste')
    expect(reg.locator('article')).to_have_count(1)
    with ctx.expect_page() as detail:
        card.locator('a').click()
    detail.value.wait_for_selector('#individualEA')
    assert detail.value.evaluate('active.id')==card.locator('code').inner_text()
    reg.set_viewport_size(dict(width=375,height=760))
    assert reg.evaluate('document.documentElement.scrollWidth<=innerWidth')
    with reg.expect_download() as dl:
        reg.locator('#backup').click()
    reg.evaluate('localStorage.clear()')
    reg.reload()
    expect(reg.locator('article')).to_have_count(1)
    reg.locator('#file').set_input_files(dl.value.path())
    expect(reg.locator('article')).to_have_count(4)
    expect(reg.locator('#msg')).to_contain_text('3 cadastro')
    reg.locator('#ea818843078356 select').select_option(label='Arquivado')
    expect(panel.locator('#grid .robotAdd')).to_have_text('Arquivado · Ver cadastro')
    panel.reload()
    panel.locator('[data-tab=all]').click()
    panel.locator('#robotFilter').select_option('archived')
    expect(panel.locator('#grid .robotAdd')).to_have_text('Arquivado · Ver cadastro')
    reg.locator('#stage').select_option(label='Em teste')
    panel.locator('#filters button').click()
    expect(panel.locator('#robotFilter')).to_have_value('')
    with reg.expect_download() as monitor:
        reg.locator('#monitor').click()
    assert monitor.value.suggested_filename=='AstraMonitor.csv'
    lines=monitor.value.path().read_text(encoding='utf8').splitlines()
    assert lines[0]=='magic;ativo;periodo;nome' and len(lines)==4
    assert all(len(line.split(';'))==4 for line in lines)
    assert any(line.endswith(';Meu robô') for line in lines)
    assert all('818843078356' not in line for line in lines)
    # Testa apenas o armazenamento deste contexto isolado do Chromium.
    remove=reg.locator('article .remove').first
    confirm=reg.locator('#confirmRemove')
    remove.click()
    expect(reg.locator('#removeName')).to_have_text('Meu robô')
    expect(reg.locator('#cancelRemove')).to_be_focused()
    assert reg.evaluate("document.querySelector('dialog').scrollWidth<=document.querySelector('dialog').clientWidth")
    reg.locator('#cancelRemove').click()
    expect(card.locator('h2')).to_have_text('Meu robô')
    remove.click()
    reg.keyboard.press('Escape')
    expect(reg.locator('#removeDialog')).not_to_be_visible()
    magic=card.get_attribute('id')[2:]
    scenario=card.locator('code').inner_text()
    remove.click()
    confirm.click()
    expect(reg.locator('#count')).to_have_text('0 de 3 robô(s)')
    panel.locator('#search').fill(scenario)
    panel.locator('#robotFilter').select_option('missing')
    expect(panel.locator('#grid .robotAdd')).to_contain_text('Adicionar a Meus robôs')
    with reg.expect_download() as backup:
        reg.locator('#backup').click()
    remaining=json.loads(backup.value.path().read_text(encoding='utf8'))['robots']
    assert len(remaining)==3 and all(r['magic']!=magic for r in remaining)
    with reg.expect_download() as monitor:
        reg.locator('#monitor').click()
    lines=monitor.value.path().read_text(encoding='utf8').splitlines()
    assert len(lines)==3 and all(not line.startswith(magic+';') for line in lines)
    reg.reload()
    expect(reg.locator('#ea'+magic)).to_have_count(0)
    reg.locator('#stage').select_option(label='Arquivado')
    expect(reg.locator('#ea818843078356')).to_be_visible()
    remove.click()
    confirm.click()
    reg.locator('#stage').select_option('')
    expect(reg.locator('article')).to_have_count(2)
    for _ in range(2):
        remove.click()
        confirm.click()
    reg.reload()
    expect(reg.locator('article')).to_have_count(0)
    assert reg.evaluate("localStorage.getItem(robotStore.key)")=='[]'
    panel.locator('#grid .robotAdd').click()
    expect(reg.locator('#ea'+magic+' select')).to_have_value('Candidato')
    expect(reg.locator('#ea'+magic+' .note')).to_be_empty()
    expect(reg.locator('article')).to_have_count(1)
    # Um navegador com registros dos dois períodos deve manter nomes e anotações.
    reg.evaluate('''() => {
        const saved=[...replacementLots].map(([old,lot],i)=>({
            lot:old, magic:Object.keys(studies[lot].itens)[0], name:'Nome '+i,
            date:new Date().toISOString(),stage:'Em teste',note:'Nota '+i
        }));
        localStorage.setItem(key,JSON.stringify(saved))
    }''')
    reg.reload()
    expect(reg.locator('article')).to_have_count(2)
    assert reg.evaluate('''() => JSON.parse(localStorage.getItem(key)).every((r,i)=>
        known(r.lot,r.magic) && !replacementLots.has(r.lot) && r.stage==='Em teste'
        && r.name==='Nome '+i && r.note==='Nota '+i)''')
    assert not errors,errors
    print('Lista M5 e M15, cadastro, etapas, retorno ao painel, duplicidade, backup e remoção OK')
    browser.close()
