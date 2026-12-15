"""Empacota a rodada atual em um único HTML offline, sem dependências externas."""
import backtest as b
import json, csv, re, hashlib
from pathlib import Path

GERADOR_MT5=b.BASE/'mt5'/'gerador'

def modelo_com_cadastro(nome):
    base=(b.BASE/nome).read_text(encoding='utf-8-sig')
    assert base.count('/* CADASTRO_ROBOS */')==1
    return base.replace('/* CADASTRO_ROBOS */',(b.BASE/'cadastro_robos.js').read_text(encoding='utf8'))

def tabela(path):
    def parse(v):
        if re.fullmatch(r'-?\d+',v):return int(v)
        if re.fullmatch(r'-?\d+,\d+',v):return float(v.replace(',','.'))
        return v
    with path.open(encoding='utf-8-sig') as f:
        return [{k:parse(v) for k,v in x.items()} for x in csv.DictReader(f,delimiter=';')]

def magic_number(ativo,periodo,identificador):
    chave=f'astra:{ativo}:{periodo}:{identificador}'
    return int(hashlib.sha256(chave.encode('ascii')).hexdigest()[:10],16)+1

def gerar(c,dias):
    d=c.pasta
    ent=b.entradas(c,dias)
    sinais={'|'.join(map(str,k)):v for k,v in ent.items()}
    rows=tabela(d/'cenarios.csv')
    casos={r['caso']:r['id'] for r in tabela(d/'resumo.csv')}
    ids=list(dict.fromkeys(casos.values()))
    livres={r['id'] for r in rows if r['pior_R']>=0 and r['lucro_R']>0}
    assert len(rows)==len(set(r['id'] for r in rows))
    # O Magic Number acompanha o ID, independentemente do lote e da ordem da carteira.
    magics={r['id']:magic_number(c.ativo,c.periodo,r['id']) for r in rows}
    if len(set(magics.values()))!=len(rows):
        raise ValueError('Magic Number repetido no catálogo')
    from perfil import minuto
    chaves=['|'.join(map(str,(r['padrao'],r['parametro'],minuto(r['das']),minuto(r['ate'])))) for r in rows]
    if not set(chaves)<=sinais.keys():raise ValueError('Sinais incompatíveis com os cenários do lote')
    obj=dict(dias=dias,sinais=sinais,chaves=chaves,magics=magics,keys=list(rows[0]),data=[list(r.values()) for r in rows],
             ids=ids,casos=casos,sens=tabela(d/'sensibilidade.csv'),info=json.loads((d/'lote.json').read_text()))
    if c.mensal:
        from fonte_mt5 import PAINEL
        bandas=['bb20_upper','bb20_mid','bb20_lower']
        obj['bollinger']={dia:[[c.indicadores[dia,b.t][k] for k in bandas] for b in x[:-1]] for dia,x in dias}
        obj['indicadores']={dia:[[c.indicadores[dia,b.t][k] for k in PAINEL] for b in x[:-1]] for dia,x in dias}
    obj['ea']=(GERADOR_MT5/'AstraIndividual.mq5.in').read_text(encoding='ascii')
    if c.ativo=='WIN':
        obj['tester']=(GERADOR_MT5/'Clear_WIN_M5_v102.ini').read_text(encoding='utf-16')
    base=modelo_com_cadastro('painel_modelo.html')
    assert base.count('<!-- OPERACAO -->')==1
    base=base.replace('<!-- OPERACAO -->',(b.BASE/'operacao.html').read_text(encoding='utf-8-sig'))
    assert base.count('##DADOS##')==1
    dados=json.dumps(obj,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    dest=d/'painel.html'
    dest.write_text(base.replace('##DADOS##',dados),encoding='utf8')
    print(dest,len(rows),len(livres),dest.stat().st_size)
if __name__=='__main__':
    c=b.Perfil()
    gerar(c,c.ler()[0])
