"""Empacota a rodada atual em um único HTML offline, sem dependências externas."""
import backtest as b
import json, csv, re, hashlib
from pathlib import Path

def tabela(path):
    def parse(v):
        if re.fullmatch(r'-?\d+',v):return int(v)
        if re.fullmatch(r'-?\d+,\d+',v):return float(v.replace(',','.'))
        return v
    with path.open(encoding='utf-8-sig') as f:
        return [{k:parse(v) for k,v in x.items()} for x in csv.DictReader(f,delimiter=';')]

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
    magics={r['id']:int(hashlib.sha256((f'astra:{c.ativo}:{c.periodo}:'+r['id']).encode('ascii')).hexdigest()[:10],16)+1 for r in rows}
    if len(set(magics.values()))!=len(rows):
        raise ValueError('Magic Number repetido no catálogo')
    from perfil import minuto
    chaves=['|'.join(map(str,(r['padrao'],r['parametro'],minuto(r['das']),minuto(r['ate'])))) for r in rows]
    if not set(chaves)<=sinais.keys():raise ValueError('Sinais incompatíveis com os cenários do lote')
    obj=dict(dias=dias,sinais=sinais,chaves=chaves,magics=magics,keys=list(rows[0]),data=[list(r.values()) for r in rows],
             ids=ids,casos=casos,sens=tabela(d/'sensibilidade.csv'),info=json.loads((d/'lote.json').read_text()))
    base=(b.BASE/'painel_modelo.html').read_text(encoding='utf-8-sig')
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
