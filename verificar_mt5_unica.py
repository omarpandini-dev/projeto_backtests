"""Verifica fórmulas e interface no Chromium. Não compila MQL5 nem emula o terminal."""
import csv
import io
import json
import re
import sys
from zipfile import ZipFile, ZIP_DEFLATED
from playwright.sync_api import sync_playwright
from gerar_painel import GERADOR_MT5
from entrada_unica import RAIZ


def formula(src, name):
    body = src.split(' '+name+'(',1)[1].split('{',1)[1].split('\n}',1)[0]
    body = re.sub(r'\b(int|Candle|double|bool|long) ', 'let ', body)
    return body.replace('MathMax','Math.max').replace('MathMin','Math.min')


def conferir(pg):
    src = (GERADOR_MT5/'AstraUnica.mq5.in').read_text(encoding='ascii')
    assert pg.evaluate('B.ea') == src
    assert src.split('void OnTick()',1)[1].split('{',1)[1].strip().startswith('if(!MQLInfoInteger(MQL_TESTER)) return;')
    assert 'trade.' not in src.split('void OnTimer()',1)[1].split('bool Confirm(',1)[0]
    return pg.evaluate("""()=>{
      function advance(s,b){""" + formula(src,'Advance') + """}
      function signal(x,k,s,p,rel,Setup,Param){""" + formula(src,'Signal') + """}
      let s={n:0,sumTR:0},h={},total=0;
      const days=B.dias.map(([day,bars])=>{
        const x=bars.slice(0,-1).map(([t,o,h,l,c])=>({t,o,h,l,c}));
        for(const [i,b] of x.entries()){
          const [e,m,l,a,v,rel]=B.unica.ind[day][i];
          b.p={...s};advance(s,b);b.s={...s};
          const hist=h[b.t]??=[];
          b.rel=hist.length===20 && s.n>=600 && v ? 2000*v/hist.reduce((x,y)=>x+y,0) : 0;
          if(v!==null)hist.push(v);
          if(hist.length>20)hist.shift();
          if([s.e,s.m,s.slow,s.atr,b.rel/cfg.tick].some((z,i)=>Math.abs(z*cfg.tick-[e,m,l,a,rel][i])>0.000006))
            throw Error('Indicadores '+day+' '+b.t);
        }
        return x
      });
      for(const [key,lista] of Object.entries(B.sinais)){
        const [setup,n,a,z]=key.split('|'), found=[];
        days.forEach((x,j)=>{
          for(let i=1;i<x.length;i++){
            if(x[i].t<+a||x[i].t>+z)continue;
            const b=x[i-1], d=signal(x,i-1,b.s,b.p,b.rel,setup,+n);
            if(d){found.push([j,i,d]); break}
          }
        });
        if(JSON.stringify(found)!==JSON.stringify(lista))throw Error('Divergência '+key);
        total+=found.length;
      }
      for(const r of rows){
        const {name,source}=individualEA(r);
        for(const snippet of ['Magic='+B.magics[r.id]+';','TF=PERIOD_'+r.periodo+';',r.id,
          'StopDist='+r.stop+';', 'TargetDist='+r.alvo+';', 'Direction='+(r.sentido==='direto'?1:-1)+',',
          'Param='+r.parametro+',','HistoryStart=D\\''+cfg.inicio.replaceAll('-','.')+'\\''])
          if(source.includes('@@')||!source.includes(snippet)||!name.endsWith('_v100.mq5'))throw Error(snippet);
      }
      return [rows.length,total];
    }""")


def interface(pg,context):
    assert pg.locator('#individualEA').is_visible()
    with pg.expect_download() as dl:
        pg.click('#individualEA')
    assert dl.value.path().read_text(encoding='ascii')==pg.evaluate('individualEA(active).source')
    with context.expect_page() as popup:
        pg.locator('.infoGrid a.robotAdd').click()
    reg=popup.value
    reg.wait_for_load_state()
    magic=pg.evaluate('String(B.magics[active.id])')
    link=reg.locator('#ea'+magic+' a')
    assert link.evaluate('a=>a.href')==pg.url.split('#')[0]+'#'+pg.evaluate('active.id')
    reg.close()
    # CSV artificial de uma operação e alterações de preço, lado e parâmetros.
    pg.evaluate("""()=>{
      const t=simulate(active).operations[0],date=t.data.replaceAll('-','.'),side=t.lado==='Compra'?1:-1;
      const [f,n,a,z]=active.id.split('-');
      const top=['ASTRA_U1',cfg.lote,active.id,B.magics[active.id],date+' 09:00',date+' 17:30',a,z,1050,active.stop,active.alvo,'WIN$N'].join(';');
      const open=['IN',1,date+' '+t.entrada,side,t.preco,1].join(';');
      const exit=['OUT',1,date+' '+t.saida,-side,t.preco_saida,1].join(';');
      const audit=(p,q)=>auditTrades(active,[top,p,q].join('\\n'));
      if(audit(open,exit).diff.length || !audit(open,exit.replace(';'+t.preco_saida+';', ';1;')).diff.length ||
         !auditTrades(active,top).diff.length)throw Error('Conferência');
      let rejected=false;
      try{auditTrades(active,top.replace(';'+active.id+';',';outro;'))}catch{rejected=true}
      if(!rejected)throw Error('Identificação')
    }""")


def executar(pacote=False):
    arquivos={}
    desc=io.StringIO()
    w=csv.writer(desc,delimiter=';')
    w.writerow(['periodo','cenario','magic','arquivo','lote'])
    with sync_playwright() as pw:
        try: browser=pw.chromium.launch(headless=True)
        except Exception: browser=pw.chromium.launch(channel='msedge',headless=True)
        ctx=browser.new_context()
        errors=[]
        ctx.on('page',lambda p:p.on('pageerror',lambda e:errors.append(str(e))))
        pg=ctx.new_page()
        pg.set_default_timeout(7500)
        pg.goto((RAIZ/'index.html').as_uri())
        estudos=pg.evaluate('estudos')
        for estudo in estudos:
            info=estudo['info']
            pg.goto((RAIZ/info['lote']/'painel.html').as_uri())
            print(info['periodo'],conferir(pg))
            interface(pg,ctx)
            for r in estudo['destaques']:
                d=estudo['diagnostico'][r['id']]
                if r['triagem']!='sim' or min(d['sem_melhor_R'],d['atraso_R'])<=0: continue
                ea=pg.evaluate('id=>({...individualEA(index.get(id)), magic:B.magics[id]})',r['id'])
                arquivos[ea['name']]=ea['source'].encode('ascii')
                w.writerow([info['periodo'],r['id'],ea['magic'],ea['name'],r['lote']])
        assert not errors,errors
        browser.close()
    if pacote:
        with ZipFile(RAIZ/'robos_entrada_unica.zip','w',ZIP_DEFLATED) as z:
            for name,src in arquivos.items():z.writestr(name,src)
            z.writestr('cenarios.csv',desc.getvalue().encode('utf-8-sig'))
        print(len(arquivos),'fontes no arquivo ZIP')


if __name__=='__main__':
    executar('--pacote' in sys.argv)
