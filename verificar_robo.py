from playwright.sync_api import sync_playwright
from pathlib import Path
from gerar_painel import GERADOR_MT5
import sys

# Executa apenas a aritmética de Signal no Chromium, sem emular o terminal.
def conferir_sinais(pg):
    template=(GERADOR_MT5/'AstraIndividual.mq5.in').read_text(encoding='ascii')
    assert template==pg.evaluate('B.ea')
    timer=template.split('void OnTimer()',1)[1].split('bool Confirm(',1)[0]
    on_tick=template.split('void OnTick()',1)[1].split('void OnDeinit(',1)[0]
    assert 'Observe(now)' in timer and 'trade.' not in timer
    assert on_tick.split('{',1)[1].strip().startswith('if(!MQLInfoInteger(MQL_TESTER)) return;')
    assert 'trade.' not in template.split('string Observe(',1)[1].split('bool Confirm(',1)[0]
    body=template.split('int Signal(',1)[1].split('int OnInit()',1)[0].split('{',1)[1].strip()[:-1]
    for tipo in ('int','long','double','Candle'):
        body=body.replace(tipo+' ','let ').replace('('+tipo+')','')
    body=body.replace('MathAbs','Math.abs').replace('MathMax','Math.max').replace('MathMin','Math.min')
    return pg.evaluate("""() => {
        const signOf=Math.sign,units=v=>Math.round(v/cfg.tick);
        function signal(x,count,Setup,Param){ """+body+""" }
        const days=B.dias.map(([date,bars])=>bars.map(([t,o,h,l,c])=>({t,o,h,l,c})));
        const [hour,minute]=cfg.abertura.split(':').map(Number);
        let total=0;
        for(const [key,expected] of Object.entries(B.sinais)){
            const [setup,n,first,last]=key.split('|'), entries=[];
            days.forEach((x,j)=>{
                if(['Abertura','Deslocamento'].includes(setup) && x[0].t!==hour*60+minute) return;
                for(let i=1;i<x.length && x[i].t<=+last;i++){
                    if(x[i].t<+first)continue;
                    const d=signal(x,i,setup,+n);
                    if(d){entries.push([j,i,d]);break}
                }
            });
            if(JSON.stringify(entries)!==JSON.stringify(expected))throw Error(key);
            total+=entries.length;
        }
        return total;
    }""")

def testar(destino=None):
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True)
        pg=browser.new_page()
        pg.set_default_timeout(6000)
        erros=[]
        pg.on('pageerror',lambda e:erros.append(str(e)))
        for path in Path('estudos').glob('*/painel.html'):
            pg.goto(path.resolve().as_uri())
            assert not erros,erros
            print(conferir_sinais(pg),'sinais')
            total=pg.evaluate("""() => {
                for(const r of rows){
                    const {source,name}=individualEA(r);
                    if(!name.endsWith('_'+B.magics[r.id]+'_v102.mq5') ||
                        source.includes('@@') || !source.includes('Magic='+B.magics[r.id]+';') ||
                        !source.includes('PERIOD_'+r.periodo+';') || !source.includes(' | '+r.id+'\\n') ||
                        !source.includes('Direction='+(r.sentido==='direto'?1:-1)+',') ||
                        !source.includes('StopDist='+stamp(r.stop)+', TargetDist='+stamp(r.alvo)+';'))
                        throw Error(r.id);
                }
                return rows.length;
            }""")
            for key in ['Treino','Histórico']:
                pg.evaluate('key=>selectRow(B.casos[key])',key)
                expected=pg.evaluate('individualEA(active)')
                with pg.expect_download() as pending:
                    pg.locator('#individualEA').click()
                dl=pending.value
                assert dl.suggested_filename==expected['name']
                assert dl.path().read_text(encoding='ascii')==expected['source']
                if pg.evaluate("cfg.ativo=='WIN'"):
                    with pg.expect_download() as preset:
                        pg.locator('#testerINI').click()
                    ini=preset.value.path().read_text(encoding='utf-16')
                    original=(GERADOR_MT5/'Clear_WIN_M5_v102.ini').read_text(encoding='utf-16')
                    assert ini==original[original.index('[Tester]'):].replace(
                        'Astra_WIN_M5_818843078356_v102.ex5',expected['name'].replace('.mq5','.ex5')
                    ).replace('Period=M5','Period='+pg.evaluate('cfg.periodo'))
                if destino and key=='Treino' and pg.evaluate("cfg.periodo=='M5'"):
                    dl.save_as(Path(destino)/expected['name'])
                    print(expected['name'],pg.evaluate('active.id'))
            assert not erros,erros
            print(path,total,'OK')
        browser.close()

if __name__=='__main__':
    testar(*sys.argv[1:])
