"""Confere o gráfico de operações offline nos estudos de referência e no painel original."""
from playwright.sync_api import sync_playwright
from perfil import BASE, Perfil
from tempfile import TemporaryDirectory
from verificar_perfis import exemplo
from pathlib import Path


def conferir(pg, arquivo, sintetico=False):
    pg.goto(arquivo.as_uri())
    pg.locator('#opTable .opDate').first.wait_for()
    pg.locator('#opTable .opDate').first.click()
    dialog = pg.locator('#trade')
    assert dialog.is_visible()
    assert pg.locator('#tradePlot .candle').count()
    toggle=pg.locator('#bbToggle')
    if sintetico:
        assert not toggle.is_visible()
    else:
        assert toggle.is_visible() and toggle.get_attribute('aria-checked')=='true'
        assert pg.locator('#tradePlot .bbLine').count()==3
        assert pg.locator('#bbValues span').count()==3
        toggle.click()
        assert not pg.locator('#bbLines').count() and not pg.locator('#bbValues').inner_text()
        pg.keyboard.press('Escape')
        pg.reload()
        pg.locator('#opTable .opDate').first.click()
        assert toggle.get_attribute('aria-checked')=='false' and not pg.locator('#bbLines').count()
        toggle.click()
        assert pg.locator('#tradePlot .bbLine').count()==3
    dia = pg.locator('#opTable .opDate').first.inner_text()
    assert dia in pg.locator('#tradeTitle').inner_text()
    pg.locator('#tradePlot').focus()
    pg.keyboard.press('ArrowRight')
    assert 'Entrada' in pg.locator('#tradeInfo').inner_text()
    pg.locator('#tradeDay').click()
    assert pg.locator('#tradeDay').get_attribute('aria-pressed') == 'true'
    if not sintetico:
        assert pg.locator('#bbLines .bbLine').count()==3
        assert pg.evaluate('''() => {
          const t=ops().at(-1),bands=B.bollinger[t.data];
          return [...document.querySelectorAll('.bbLine')].every(p=>
            p.getAttribute('d').match(/[ML]/g).length===bands.length)
        }''')
    if pg.locator('#tradeNext').is_enabled():
        pg.locator('#tradeNext').click()
        assert dia not in pg.locator('#tradeTitle').inner_text()
        pg.locator('#tradePrev').click()
        assert dia in pg.locator('#tradeTitle').inner_text()
    pg.keyboard.press('Escape')
    assert not dialog.is_visible()
    if pg.evaluate("!!B.indicadores"):
        pg.locator('#opTable .opDate').first.click()
        assert 'VWAP diário HLC3' in pg.locator('#tradeExtra').inner_text()
        assert pg.evaluate("""() => {
          const t=ops().at(-1),x=B.dias.find(([d])=>d===t.data)[1];
          const v=B.indicadores[t.data][x.findIndex(b=>time(b[0])===t.sinal)];
          return $('tradeExtra').innerText.includes(fmt(v[0])) && $('tradeExtra').innerText.includes(v[2]==null?'N/D':fmt(v[2],2))
        }""")
        pg.keyboard.press('Escape')
    if sintetico:
        return
    pg.locator('#opSel').select_option('neg')
    pg.locator('#opTable .pag button').last.click()
    pg.locator('#opTable .opRow td').nth(3).click()
    assert pg.locator('#opTable .opDate').first.inner_text() in pg.locator('#tradeTitle').inner_text()
    pg.locator('#tradeClose').click()
    # Confere as duas direções de cada padrão e cada motivo de saída presente no lote.
    res = pg.evaluate("""() => {
      const seen=new Set(), exits=new Set();
      for(const r of rows){
        const key=r.padrao+' '+r.sentido;
        if(seen.has(key)&&exits.size===6)continue;
        const list=simulate(r).operations.reverse();
        for(let j=0;j<list.length;j++){
          const t=list[j];
          if(seen.has(key) && exits.has(t.motivo))continue;
          seen.add(key);exits.add(t.motivo);
          selectRow(r.id);abrirOperacao(j);
          const text=$('trade').innerText;
          if(/undefined|NaN|Infinity/.test($('trade').innerHTML) ||
            !text.includes(dt(t.data)) || !text.includes(fmt(t.preco_saida)) ||
            !text.includes(t.motivo) || !text.includes(money(t.resultado_R)) ||
            !$('tradeInfo').textContent.includes(t.sinal) || !$('tradePlot').querySelector('.candle'))
            throw Error(r.id+' '+text);
          $('trade').close();
        }
      }
      return [seen.size,[...exits]]
    }""")
    print(arquivo.parent.name, res)
    assert res[0]==18
    if 'WIN_M15' in arquivo.parent.name:
        pg.goto(arquivo.as_uri()+'#operacao/Bollinger-20-960-1020-D-700-1000/2026-12-09')
        pg.locator('#trade[open]').wait_for()
        assert 'M15' in pg.locator('#tradeRef').inner_text()
        assert pg.locator('#bbValues span b').all_text_contents()==['170.242,99','168.860,50','167.478,01']
        pg.keyboard.press('Escape')
        pg.goto(arquivo.as_uri()+'#operacao/Abertura-6-720-835-D-700-200/2026-12-11')
        pg.locator('#trade[open]').wait_for()
        assert '166.095 → 165.895' in pg.locator('#tradeSummary').inner_text()
        assert 'R$ 37' in pg.locator('#tradeSummary').inner_text()
        assert 'mesmo candle' in pg.locator('#tradeHint').inner_text()
    else:
        pg.evaluate("selectRow(rows[0].id);abrirOperacao(0)")
    for w in (375,768,1366):
        pg.set_viewport_size(dict(width=w,height=900))
        pg.wait_for_timeout(150)
        assert dialog.evaluate('d=>d.scrollWidth<=d.clientWidth+1')
        assert pg.locator('#tradePlot').evaluate("p=>Math.abs(p.clientWidth-p.querySelector('svg').clientWidth)<2")
    pg.keyboard.press('Escape')


if __name__=='__main__':
    with sync_playwright() as p, TemporaryDirectory(dir=BASE) as tmp:
        browser=p.chromium.launch(headless=True)
        pg=browser.new_page(viewport=dict(width=1366,height=900))
        pg.set_default_timeout(5000)
        erros=[]
        pg.on('pageerror',lambda err: (print(err),erros.append(str(err))))
        for arquivo in [Perfil(minutos=m).pasta/'painel.html' for m in (15,5)]:
            conferir(pg,arquivo)
        c=exemplo(Path(tmp))
        conferir(pg,c.pasta/'painel.html',True)
        assert not erros,erros
        browser.close()
        print('OK')
