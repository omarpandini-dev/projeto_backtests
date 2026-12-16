"""Gera o laboratório offline a partir dos perfis e das regras configuráveis."""
from pathlib import Path
from dataclasses import asdict
from collections import Counter
from html import escape
import argparse, json, re
from perfil import BASE,Perfil,sha,hora,reais
from motor_lab import BASES,NOVOS,Regra,preparar,simular
from backtest import salvar,metricas,br

CONFIG=BASE/'perfis'/'laboratorio.json'
RAIZ=BASE/'estudos'/'laboratorio'
ARQUIVOS=['laboratorio.py','motor_lab.py']


def grade(c,p):
    if set(p)!={'setups','padrao','variantes'}:raise ValueError('Confira as três seções do laboratório')
    ids=set()
    for setup in p['setups']:
        f,n=setup['padrao'],setup['parametro']
        fixos={'Cor':[1],'Engolfo':[1],'Pavio':[60,75],'Sequencia':[2,3,4],
               'Bollinger':[20],'Falso':c.periodos_canal,'Canal':c.periodos_canal,
               'Abertura':c.periodos_canal,'Deslocamento':c.p['deslocamentos'],
               'PullbackEMA':[9],'CruzamentoVWAP':[1]}
        if f not in BASES+NOVOS or (f in fixos and n not in fixos[f]) or (
                f=='CanalVolume' and (type(n)!=int or n<1)):
            raise ValueError(f'Parâmetro inválido em {f} {n}')
        for var in p['variantes']:
            if not re.fullmatch('[a-zA-Z0-9_]+',var['id']):raise ValueError('ID de variante inválido')
            uid=f"{f}-{n}-{var['id']}"
            if uid in ids:raise ValueError(f'Cenário duplicado {uid}')
            ids.add(uid)
            r=Regra(**{**p['padrao'],**setup.get('ajustes',{}),**var['ajustes']})
            r.validar(c)
            yield uid,f,n,var,r


def resumo(c,lote,ctx,preparo,ops,daily,parou,stress):
    uid,f,n,var,r=ctx
    pnl=[o['liq'] for o in ops]
    lucro,dd=metricas(pnl)
    positivos=sum(v for v in pnl if v>0)
    negativos=-sum(v for v in pnl if v<0)
    treino=sum(o['liq'] for o in ops if preparo[o['dia']][0]<c.corte)
    valid=sum(preparo[o['dia']][0]>=c.corte for o in ops)
    dias=[d for d in daily if d[0]]
    motivos=Counter(d[4] for d in dias)
    return dict(lote=lote,ativo=c.ativo,periodo=c.periodo,id=uid,setup=f,parametro=n,variante=var['id'],
        sentido=r.sentido,stop=r.stop,alvo=r.alvo,contratos=r.contratos,operacoes=len(ops),dias=len(dias),
        lucro_R=reais(lucro),saldo_R=reais(c.capital+lucro),dd_R=reais(dd),
        treino_R=reais(treino),validacao_R=reais(lucro-treino),operacoes_validacao=valid,
        estresse_R=reais(sum(o['liq'] for o in stress)),custos_R=reais(sum(o['custo'] for o in ops)),
        acerto_pct=round(100*sum(v>0 for v in pnl)/len(pnl),2) if pnl else 0,
        fator=round(positivos/negativos,3) if negativos else None,
        pior_dia_R=reais(min((d[2] for d in dias),default=0)),
        melhor_dia_R=reais(max((d[2] for d in dias),default=0)),
        dias_positivos=sum(d[2]>0 for d in dias),max_posicao=max((o['pico'] for o in ops),default=0),
        reforcos=sum(len([a for a in o['ordens'] if a[3]>0])-1 for o in ops),
        recusas=sum(o['recusas'] for o in ops),parciais=sum(any(a[1]=='Parcial' for a in o['ordens']) for o in ops),
        stops_dia=motivos['Perda diária'],metas=motivos['Meta diária'],
        bloqueados=sum(d[5] for d in daily),interrompido='sim' if parou else 'nao')


def executar(c,p,raiz=RAIZ):
    if not c.mensal:raise ValueError('O laboratório precisa dos campos do exportador mensal do MT5')
    dias,_=c.ler()
    g=list(grade(c,p))
    if not g:raise ValueError('Grade vazia')
    datas=[dia for dia,_ in dias]
    contexto=list(preparar(c,dias,{ctx[-1].volume_periodos for ctx in g},{n for _,f,n,_,_ in g if f=='CanalVolume'}))
    motor=sha(b''.join((BASE/nome).read_bytes() for nome in ARQUIVOS))
    config=sha(json.dumps(p,sort_keys=True).encode())
    lote=f'{c.lote}-{motor[:8]}-{config[:8]}'
    pasta=raiz/lote
    pasta.mkdir(parents=True,exist_ok=True)
    meta=dict(lote=lote,base=c.lote,ativo=c.ativo,periodo=c.periodo,fonte=c.fonte,tick=float(c.tick),
              inicial=reais(c.capital),custo=c.p['custo'],estresse=c.p['estresse'],corte=c.corte,zeragem=hora(c.limite),
              inicio=datas[0],fim=datas[-1],pregoes=len(dias),cenarios=len(g),sha256_motor=motor,
              sha256_config=config,sha256_dados=c.dados_hash)
    linhas=[]
    itens=[]
    # Escreve os detalhes progressivamente. O painel recebe uma representação compacta.
    import csv
    with (pasta/'operacoes.csv').open('w',encoding='utf-8-sig',newline='') as fo, (
            pasta/'diario.csv').open('w',encoding='utf-8-sig',newline='') as fd, (
            pasta/'eventos.csv').open('w',encoding='utf-8-sig',newline='') as fe:
        wo,wd,we=[csv.writer(f,delimiter=';') for f in (fo,fd,fe)]
        wo.writerow('id data ordem lado sinal entrada preco saida preco_saida motivo max_posicao bruto_R custo_R resultado_R saldo_R'.split())
        wd.writerow('id data operacoes entradas liquido_R saldo_R bloqueio sinais_ignorados'.split())
        we.writerow('id data ordem hora evento preco qtd_variacao posicao_restante preco_medio'.split())
        for ctx in g:
            uid,f,n,var,r=ctx
            ops,diario,pausa=simular(c,contexto,f,n,r)
            stress,_,_=simular(c,contexto,f,n,r,True)
            info=resumo(c,lote,ctx,contexto,ops,diario,pausa,stress)
            linhas.append(info)
            curtos=[]
            for j,(q,entradas,liq,saldo,bloq,ign) in enumerate(diario):
                wd.writerow([uid,datas[j],q,entradas,br(reais(liq)),br(reais(saldo)),bloq,ign])
            for o in ops:
                base=[uid,datas[o['dia']],o['ordem']]
                wo.writerow(base+['Compra' if o['lado']==1 else 'Venda',hora(o['sinal']),hora(o['ini']),
                    br(c.preco(o['entrada'])),hora(o['fim']),br(c.preco(o['saida'])),o['motivo'],o['pico'],
                    *[br(reais(o[k])) for k in ('bruto','custo','liq','saldo')]])
                ev=sorted(o['ajustes']+o['ordens'],key=lambda e:e[0])
                for t,motivo,px,*qtd in ev:
                    we.writerow(base+[hora(t),motivo,br(c.preco(px))]+
                        ([qtd[0],qtd[1],br(float(c.tick)*qtd[2]) if qtd[2] is not None else ''] if qtd else ['','','']))
                curtos.append([o['dia'],o['ordem'],o['sinal'],o['lado'],reais(o['liq']),reais(o['saldo']),reais(o['custo']),ev])
            itens.append(dict(res=info,regra=asdict(r),nome=var['nome'],ops=curtos,
                              limites=[[j,d[4],d[5]] for j,d in enumerate(diario) if d[0] and (d[4] or d[5])]))
    salvar(pasta/'cenarios.csv',linhas)
    for nome,obj in [('estudo',meta),('config',p),('perfil',c.p),('fontes',c.manifesto)]:
        (pasta/(nome+'.json')).write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf8')
    for nome in ARQUIVOS+c.motor:
        (pasta/(nome+'.txt')).write_bytes((BASE/nome).read_bytes())
    dados=dict(meta=meta,datas=datas,itens=itens)
    html=(BASE/'laboratorio.html').read_text(encoding='utf-8-sig')
    payload=json.dumps(dados,separators=(',',':'),ensure_ascii=False,allow_nan=False).replace('<',r'\u003c')
    (pasta/'painel.html').write_text(html.replace('##LAB##',payload),encoding='utf8')
    print(c.ativo,c.periodo,len(itens),'cenarios',len(dias),'pregoes',pasta,flush=True)
    return pasta

def catalogo(raiz=RAIZ):
    cards=[]
    controle=[]
    import csv
    for arq in sorted(raiz.glob('*/estudo.json'),key=lambda a:a.stat().st_mtime,reverse=True):
        if not (arq.parent/'painel.html').exists():continue
        meta=json.loads(arq.read_text(encoding='utf8'))
        with (arq.parent/'cenarios.csv').open(encoding='utf-8-sig') as f:
            controle.extend(csv.DictReader(f,delimiter=';'))
        lote=escape(arq.parent.name)
        cards.append(f"""<article><span>{meta['pregoes']} pregões · {meta['cenarios']} cenários</span>
          <h2>{escape(meta['ativo'])} · {meta['periodo']}</h2>
          <p>{meta['inicio']} a {meta['fim']}</p><small>{lote}</small>
          <div><a class="btn" href="{lote}/painel.html">Explorar resultados →</a>
          <a href="{lote}/config.json">Configuração</a></div></article>""")
    if not cards:raise ValueError('Nenhum painel avançado disponível')
    salvar(raiz/'controle.csv',controle)
    html="""<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Astra · Laboratório</title><style>
body{margin:5vh auto;width:90%;max-width:1040px;background:#f4f6fa;font:15px/1.6 system-ui;color:#142747}
header,article div{display:flex;gap:18px;align-items:center;flex-wrap:wrap}header{justify-content:space-between;border-bottom:1px solid #d8e2f1;padding-bottom:16px}
a{color:#2053bd;font-weight:600;text-decoration:none}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,360px),1fr));gap:18px;margin:24px 0}
h1,h2{letter-spacing:-.8px;margin-bottom:6px}h2{margin-top:8px}article{background:#fff;border:1px solid #dae4f3;padding:24px;border-radius:16px;min-width:0}
small{overflow-wrap:anywhere}p,small{color:#576d89}span{color:#067762;font-weight:600}
.btn{color:white;background:#285ee5;border-radius:9px;padding:10px 16px}article div{margin-top:20px}
</style><header><a href="../index.html">← Astra · Estudos</a><a download href="controle.csv">Controle do laboratório ↓</a></header>
<h1>Laboratório de estratégias</h1><p>Compare reentradas, filtros, limites diários e gestão da posição. Cada cenário usa uma conta simulada independente.</p>
<main>"""+''.join(cards)+"""</main><p>Pesquisa histórica. Os cenários avançados estão disponíveis apenas no simulador, sem envio de ordens ou geração de robôs.</p></html>"""
    (raiz/'index.html').write_text(html,encoding='utf8')


def main():
    cli=argparse.ArgumentParser(description='Astra · Laboratório de estratégias')
    cli.add_argument('perfis',nargs='*',type=Path,default=[BASE/'perfis'/f'WIN_M{m}.json' for m in (5,15)])
    cli.add_argument('--config',default=CONFIG,type=Path)
    args=cli.parse_args()
    try:
        p=json.loads(args.config.read_text(encoding='utf-8-sig'))
        for path in args.perfis:
            executar(Perfil(path),p)
            catalogo()
        import astra
        astra.catalogo(BASE/'estudos')
    except (ValueError,OSError,KeyError,TypeError) as e:cli.error(str(e))


if __name__=='__main__':main()
