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

def gerar():
    d=b.PASTA
    dias,_=b.ler()
    ent=b.entradas(dias)
    sinais={'-'.join(map(str,k)):v for k,v in ent.items()}
    rows=tabela(d/'cenarios.csv')
    ids=[r['id'] for r in tabela(d/'resumo.csv')]
    livres={r['id'] for r in rows if r['pior_R']>=0 and r['lucro_R']>0}
    original=b.BASE/'73_combinacoes.csv'
    if original.exists() and tabela(original)[0]['lote']==b.LOTE:
        assert livres=={r['id'] for r in tabela(original)}
    assert len(rows)==len(set(r['id'] for r in rows))
    # O Magic Number acompanha o ID, independentemente do lote e da ordem da carteira.
    magics={r['id']:int(hashlib.sha256(('astra:WIN:M5:'+r['id']).encode('ascii')).hexdigest()[:10],16)+1 for r in rows}
    if len(set(magics.values()))!=len(rows):
        raise ValueError('Magic Number repetido no catálogo')
    obj=dict(dias=dias,sinais=sinais,magics=magics,keys=list(rows[0]),data=[list(r.values()) for r in rows],
             ids=ids,sens=tabela(d/'sensibilidade.csv'),info=json.loads((d/'lote.json').read_text()))
    base=(b.BASE/'painel_modelo.html').read_text(encoding='utf-8-sig')
    assert base.count('##DADOS##')==1
    dados=json.dumps(obj,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    dest=b.BASE/'painel_mini_indice.html'
    dest.write_text(base.replace('##DADOS##',dados),encoding='utf8')
    print(dest,len(rows),len(livres),dest.stat().st_size)
if __name__=='__main__':gerar()
