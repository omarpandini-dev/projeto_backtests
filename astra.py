"""Executa estudos independentes e publica o catálogo offline."""
import argparse
from pathlib import Path
from html import escape
from datetime import date
import json
import backtest
import gerar_painel
from perfil import Perfil, PADRAO

def catalogo(raiz):
    blocos=[]
    estudos={}
    for arq in sorted(raiz.glob('*/lote.json'),key=lambda f:f.stat().st_mtime,reverse=True):
        pasta=arq.parent
        if not (pasta/'painel.html').exists():continue
        info=json.loads(arq.read_text(encoding='utf8'))
        ativo,periodo=info['ativo'],info['periodo']
        cenarios=gerar_painel.tabela(pasta/'cenarios.csv')
        estudos[pasta.name]=dict(ativo=ativo,periodo=periodo,contratos=info['contratos'],
            itens={gerar_painel.magic_number(ativo,periodo,r['id']):
                   [r['id'],r['lucro_R'],r['validacao_R'],r['dd_R']] for r in cenarios})
        slug=escape(pasta.name)
        link_excel=f'<a href="{slug}/analise.xlsx">Excel</a>' if (pasta/'analise.xlsx').exists() else ''
        extras=(f'<a href="{slug}/candles.csv" download>Candles</a><a href="{slug}/fontes.json">Fontes</a>'
                if info.get('mt5') else '')
        def data(s):return date.fromisoformat(s).strftime('%d/%m/%Y')
        blocos.append(f"""<article data-ativo="{escape(info['ativo'])}" data-periodo="{escape(info['periodo'])}">
        <div><b>{escape(info['ativo'])}</b> <strong>{escape(info['periodo'])}</strong></div>
        <h2>{escape(info['nome'])}{" · MT5" if info.get("mt5") else ""}</h2>
        <p>{data(info['inicio'])} – {data(info['fim'])} · {info['pregoes']} pregões</p>
        <p>{info['cenarios']:,} cenários · Fonte de {info['fonte']} min</p>
        <small>{slug}</small><footer><a class="button" href="{slug}/painel.html">Abrir painel →</a>
        {link_excel}<a href="{slug}/perfil.json">Perfil</a>{extras}</footer></article>""".replace(f"{info['cenarios']:,} cenários",f"{info['cenarios']:,} cenários".replace(',','.')))
    base="""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>Astra • Estudos intradiários</title><style>
    body{background:#f4f6fa;color:#16233c;margin:auto;max-width:1130px;padding:5vw;font:15px/1.6 "Segoe UI",system-ui,sans-serif}
    h1{letter-spacing:-1px;margin:24px 0 4px;font-size:32px}h2{margin:14px 0 8px;letter-spacing:-.6px}
    header,footer,nav{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
    header{border-bottom:1px solid #dfe5ee;padding-bottom:20px}header b{font-size:24px;color:#285ee5;letter-spacing:-1px}
    p,small{color:#5c6e87;margin:5px 0}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,360px),1fr));gap:18px}
    article,select{background:white;border:1px solid #dce3ed;border-radius:14px;padding:24px}
    strong{font-size:13px;background:#e9f0ff;color:#245ade;padding:4px 9px;border-radius:6px;margin-left:6px}
    footer{justify-content:flex-start;gap:22px;margin-top:24px}nav{justify-content:flex-start;margin:22px 0 16px}
    select{padding:10px;font:inherit;color:inherit;border-radius:8px}a{font-weight:600;color:#285ee5;text-decoration:none;font-size:14px}a:hover{text-decoration:underline}
    a.button{padding:9px 15px;background:#285ee5;color:white;border-radius:8px}small{font-size:11px;overflow-wrap:anywhere}
    </style></head><body><header><b>Astra</b><a class="button" href="robos.html">Meus robôs →</a><a href="controle_estrategias.csv" download>Baixar controle consolidado ↓</a></header>
    <h1>Estudos intradiários</h1><p>Escolha um ativo e um período. Cada estudo tem uma carteira própria e preserva os parâmetros da simulação.</p>
    <nav><select id="ativo" aria-label="Ativo"><option value="">Todos os ativos</option></select>
    <select id="periodo" aria-label="Período"><option value="">Todos os períodos</option></select><span id="total"></span></nav>
    <main>""" + ''.join(blocos) + """</main><footer><small>Resultados históricos após custos simulados, antes de IR. Sem garantia de lucro futuro.</small></footer>
    <script>
    const cards=[...document.querySelectorAll('article')],filters=[...document.querySelectorAll('select')];
    function update(){let n=0;for(const card of cards){card.hidden=filters.some(f=>f.value&&card.dataset[f.id]!==f.value);if(!card.hidden)n++}
    document.getElementById('total').textContent=n===0?'Nenhum estudo para essa combinação':n===1?'1 estudo':n+' estudos'}
    for(const f of filters){for(const item of new Set(cards.map(c=>c.dataset[f.id])))f.add(new Option(item,item));f.onchange=update}update();
    </script></body></html>"""
    if (raiz/'laboratorio'/'index.html').is_file():
        base=base.replace('<b>Astra</b>','<b>Astra</b><a class="button" href="laboratorio/index.html">Laboratório →</a>',1)
    if (raiz/'entrada_unica'/'index.html').is_file():
        base=base.replace('<b>Astra</b>','<b>Astra</b><a class="button" href="entrada_unica/index.html">Entrada única →</a>',1)
    (raiz/'index.html').write_text(base,encoding='utf8')
    # Inclui os lotes com gerador individual no cadastro, sem misturar as grades de pesquisa.
    ocupados={m:(s['ativo'],s['periodo'],item[0]) for s in estudos.values() for m,item in s['itens'].items()}
    for arq in sorted((raiz/'entrada_unica').glob('*/magics.json')):
        pasta=arq.parent
        if not (pasta/'painel.html').is_file():continue
        info=json.loads((pasta/'info.json').read_text(encoding='utf8'))
        magics=json.loads(arq.read_text(encoding='utf8'))
        itens={}
        for r in gerar_painel.tabela(pasta/'cenarios.csv'):
            chave=(info['ativo'],info['periodo'],r['id'])
            magic=magics[r['id']]
            if magic!=gerar_painel.magic_number(*chave) or ocupados.setdefault(magic,chave)!=chave:
                raise ValueError('Magic Number conflitante em '+pasta.name)
            itens[magic]=[r['id'],r['lucro_R'],r['validacao_R'],r['dd_R']]
        estudos[pasta.name]=dict(ativo=info['ativo'],periodo=info['periodo'],contratos=1,unica=True,itens=itens)
    modelo=gerar_painel.modelo_com_cadastro('robos_modelo.html')
    dados=json.dumps(estudos,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    (raiz/'robos.html').write_text(modelo.replace('##ESTUDOS##',dados),encoding='utf8')

def executar(c,excel=True):
    if c.tick.normalize().as_tuple().exponent < -6:
        raise ValueError('O CSV de resultados suporta até seis casas decimais no tick.')
    if not any(a<=t<=z for a,z in c.janelas for t in range(c.abertura+c.tf,c.limite,c.tf)):
        raise ValueError('Nenhuma abertura de candle para entrada nas janelas configuradas.')
    dias,info=backtest.calcular(c)
    gerar_painel.gerar(c,dias)
    if excel:
        from planilha import gerar
        gerar(c.pasta)
    catalogo(c.raiz)
    print(f"{c.ativo} {c.periodo} | {len(dias)} pregoes | {info['cenarios']} cenarios | {info['excluidos']} dias excluidos")
    print(c.raiz/'index.html')

def main():
    cli=argparse.ArgumentParser(description='Astra | Estudos intradiários por ativo e período')
    cli.add_argument('perfis',type=Path,nargs='*',default=[PADRAO],help='Caminhos para perfis JSON')
    cli.add_argument('--periodos',type=int,nargs='+',help='Períodos em minutos para cada perfil')
    cli.add_argument('--sem-excel',action='store_true',help='Gerar HTML e CSV sem openpyxl')
    args=cli.parse_args()
    try:
        estudos=[Perfil(path,t) for path in args.perfis for t in args.periodos or [None]]
        for c in {e.lote:e for e in estudos}.values():executar(c,not args.sem_excel)
    except (ValueError,OSError,ImportError,LookupError) as exc:cli.error(str(exc))

if __name__=='__main__':main()
