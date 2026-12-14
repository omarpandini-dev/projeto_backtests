"""Confere o lote ativo, a planilha e as operações sem chamar o simulador de saídas."""
from backtest import BASE, Perfil, hora, csv, json
from perfil import Bar, reais
c=Perfil()
PASTA,LOTE,CAPITAL,CUSTO,LIMITE=c.pasta,c.lote,reais(c.capital),reais(c.custo),c.limite
from openpyxl import load_workbook
from collections import Counter
from zipfile import ZipFile

def dados(arq):
    with arq.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f,delimiter=';'))

info=json.loads((PASTA/'lote.json').read_text())
controle=dados(c.raiz/'controle_estrategias.csv')
assert len({(x['lote'],x['id']) for x in controle})==len(controle)
cenarios=[r for r in controle if r['lote']==LOTE]
assert len(cenarios)==info['cenarios']
assert cenarios==dados(PASTA/'cenarios.csv')
for row in cenarios:
    assert int(row['treino_R'])+int(row['validacao_R'])==int(row['lucro_R'])==int(row['saldo_R'])-CAPITAL
    assert int(row['n_treino'])+int(row['n_validacao'])==int(row['operacoes'])
antigo=dados(BASE/'resultados'/'4a8227de-6f1e6efd'/'cenarios.csv')
assert len(antigo)==len(cenarios)==6840
for antes,agora in zip(antigo,cenarios):
    assert all(agora[k]==v for k,v in antes.items() if k!='lote'),antes['id']
dias,audit=c.ler()
dias=[(dia,[Bar(b.t,*(c.preco(v) for v in b[1:])) for b in x]) for dia,x in dias]
oper=dados(PASTA/'operacoes.csv')
res=dados(PASTA/'resumo.csv')
for r in res:
    nome=r['caso']
    trades={t['data']:t for t in oper if t['caso']==nome}
    assert len(trades)==int(r['operacoes'])
    saldo=pico=CAPITAL
    dd=0
    for dia,x in dias:
        sinal=None
        for i in range(1,len(x)):
            if not r['das']<=hora(x[i].t)<=r['ate']:continue
            if r['padrao']=='Cor':
                corpo=x[i-1].c-x[i-1].o
                if corpo:sinal=1 if corpo>0 else -1
            elif r['padrao']=='Abertura':
                if x[0].t!=540 or i<13:continue
                teto=max(c.h for c in x[:12])
                piso=min(c.l for c in x[:12])
                if x[i-1].c>teto>=x[i-2].c:sinal=-1
                if x[i-1].c<piso<=x[i-2].c:sinal=1
            else:raise ValueError('Atualize o verificador para a família '+r['padrao'])
            if sinal:break
        if not sinal:
            assert dia not in trades
            continue
        t=trades[dia]
        assert hora(x[i].t)==t['entrada'] and x[i].o==int(t['preco'])
        assert (t['lado']=='compra')==(sinal==1)
        stop=x[i].o-sinal*int(r['stop'])
        alvo=x[i].o+sinal*int(r['alvo'])
        # Comparação em preços absolutos. Abertura antes dos extremos, stop antes do alvo.
        for b in x[i:]:
            extremos=[b.o] if b.t==LIMITE else [b.o,b.l,b.h] if sinal==1 else [b.o,b.h,b.l]
            preco=None
            for j,v in enumerate(extremos):
                if (v-stop)*sinal<=0:
                    preco=stop if j else v
                    break
                if (v-alvo)*sinal>=5:
                    preco=alvo
                    break
            if preco is None and b.t==LIMITE:preco=b.o
            if preco is not None:break
        assert hora(b.t)==t['saida'] and preco==int(t['preco_saida'])
        pl=(preco-x[i].o)*sinal//5-CUSTO
        saldo+=pl
        assert pl==int(t['resultado_R']) and saldo==int(t['saldo_R'])
        pico=max(pico,saldo)
        dd=max(dd,pico-saldo)
    assert saldo==int(r['saldo_R']) and dd==int(r['dd_R'])
    print(nome,saldo,dd)
arquivo=PASTA/'analise.xlsx'
with ZipFile(arquivo) as z:assert z.testzip() is None and 'xl/charts/chart1.xml' in z.namelist()
wb=load_workbook(arquivo,read_only=True)
assert wb['Cenários'].max_row==len(cenarios)+2 and wb['Operações'].max_row==len(oper)+2
for j,r in enumerate(res,6):assert wb['Painel']['I'+str(j)].value==int(r['saldo_R'])
print(wb.sheetnames,len(cenarios),len(oper),'OK')
wb.close()

