"""Perfis intradiários. Internamente preços em ticks, dinheiro em centavos."""
from pathlib import Path
from datetime import date, datetime
from statistics import linear_regression, median
from collections import defaultdict, namedtuple, Counter
from decimal import Decimal, InvalidOperation
import csv, hashlib, json, re
import fonte_mt5

BASE = Path(__file__).resolve().parent
PADRAO = BASE / 'perfis' / 'WIN_M5.json'
Bar = namedtuple('Bar','t o h l c')
D = lambda n: Decimal(str(n))

def hora(m):
    return f'{m//60:02}:{m%60:02}'

def minuto(s):
    if not isinstance(s,str) or not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',s):
        raise ValueError(f'Horário inválido {s!r}, use HH:MM')
    return int(s[:2])*60+int(s[3:])

def inteiro(n,nome,minimum=1):
    n=D(n)
    if not n.is_finite() or n!=n.to_integral_value() or n<minimum:
        raise ValueError(f'{nome} deve ser inteiro >= {minimum}. Valor recebido {n}')
    return int(n)

def numero(n):
    return int(n) if int(n)==n else float(n)

def reais(c):
    return c//100 if c%100==0 else c/100

def sha(dados):
    return hashlib.sha256(dados).hexdigest()

class Perfil:
    def __init__(self,caminho=PADRAO,minutos=None,saida=None):
        self.caminho=Path(caminho).resolve()
        p=json.loads(self.caminho.read_text(encoding='utf-8-sig'))
        campos=set('ativo nome arquivo minutos_fonte minutos formato_data codificacao delimitador decimal grade tick valor_ponto contratos capital custo estresse abertura zeragem ultimo_candle_fonte corte janelas stops alvos deslocamentos periodos_canal'.split())
        if not isinstance(p,dict):raise ValueError('Perfil deve ser um objeto JSON')
        self.mensal='simbolo_mt5' in p
        if self.mensal:campos.add('simbolo_mt5')
        if set(p)!=campos:
            raise ValueError(f'Confira os campos do perfil. Faltam {sorted(campos-set(p))}, extras {sorted(set(p)-campos)}')
        if minutos is not None:p['minutos']=minutos
        self.p=p
        self.arq=(self.caminho.parent/p['arquivo']).resolve()
        if not re.fullmatch('[A-Z][A-Z0-9_]{0,29}',p['ativo']) or not re.fullmatch(r'[\w .()/+-]{1,60}',p['nome']):
            raise ValueError('Ativo deve ser um código em maiúsculas e nome deve ser um texto simples')
        if p['decimal'] not in ('.',',') or len(p['delimitador'])!=1 or p['decimal']==p['delimitador']:
            raise ValueError('Delimitador e separador decimal incompatíveis')
        self.ativo=p['ativo']
        self.fonte=inteiro(p['minutos_fonte'],'minutos_fonte')
        self.tf=inteiro(p['minutos'],'minutos')
        if self.tf not in (1,2,3,4,5,6,10,12,15,20,30,60,120,180,240,360,480,720):
            raise ValueError('Escolha um período intradiário nativo do MT5 em minutos')
        if self.tf%self.fonte:
            raise ValueError('O período desejado precisa ser múltiplo inteiro do período de origem. Use dados mais finos.')
        self.periodo=f'M{self.tf}' if self.tf<60 else f'H{self.tf//60}'
        self.abertura,self.limite,self.fim=map(minuto,(p['abertura'],p['zeragem'],p['ultimo_candle_fonte']))
        if not (self.abertura+self.tf<self.limite<=self.fim) or (self.fim-self.abertura)%self.fonte or (self.limite-self.abertura)%self.tf:
            raise ValueError('Confira a sessão. A zeragem deve coincidir com uma abertura de candle do período escolhido, a partir do início do pregão.')
        self.janelas=[tuple(map(minuto,j)) for j in p['janelas']]
        if len(set(self.janelas))!=len(self.janelas) or not self.janelas or any(not self.abertura<=a<=z<self.limite for a,z in self.janelas):
            raise ValueError('Use janelas de entrada distintas entre a abertura e a zeragem')
        self.tick=D(p['tick'])
        self.qtd=inteiro(p['contratos'],'contratos')
        if self.tick<=0 or self.tick.normalize().as_tuple().exponent < -8 or D(p['valor_ponto'])<=0:
            raise ValueError('Tick e valor do ponto devem ser positivos. Máximo de 8 casas para o tick.')
        if p['grade'] not in ('original','ajustada_win') or (p['grade']=='ajustada_win' and (self.ativo!='WIN' or self.tick!=5)):
            raise ValueError('Use grade original para preços negociáveis. ajustada_win é específica do WIN de passo 5.')
        self.cent_tick=inteiro(self.tick*D(p['valor_ponto'])*self.qtd*100,'Valor em centavos do tick do lote')
        self.capital=inteiro(D(p['capital'])*100,'Capital em centavos')
        self.custo=inteiro(D(p['custo'])*self.qtd*100,'Custo do lote em centavos',0)
        self.estresse=inteiro(D(p['estresse'])*self.qtd*100,'Estresse do lote em centavos',self.custo)
        for nome in ('stops','alvos','deslocamentos','periodos_canal'):
            unidade=1 if nome=='periodos_canal' else self.tick
            vals=[inteiro(D(v)/unidade,nome+' em unidades da grade',0 if nome=='deslocamentos' else 1) for v in p[nome]]
            if not vals or vals!=sorted(set(vals)):
                raise ValueError(f'Use uma lista crescente sem repetições em {nome}')
            setattr(self,nome,vals)
        self.corte=p['corte']
        if self.corte!='auto':self.corte=date.fromisoformat(self.corte).isoformat()
        self.dados_hash=fonte_mt5.localizar(self) if self.mensal else sha(self.arq.read_bytes())
        self.motor=['backtest.py','perfil.py']+(['fonte_mt5.py'] if self.mensal else [])
        self.motor_hash=sha(b''.join((BASE/nome).read_bytes() for nome in self.motor))
        self.perfil_hash=sha(json.dumps(p,sort_keys=True).encode())
        self.lote=f'{self.ativo}_{self.periodo}-'+ '-'.join(v[:10] for v in (self.dados_hash,self.motor_hash,self.perfil_hash))
        self.raiz=Path(saida) if saida else BASE/'estudos'
        if self.mensal and not (self.raiz/self.lote).exists():
            self.lote=self.lote_equivalente() or self.lote
        self.pasta=self.raiz/self.lote

    def lote_equivalente(self):
        """Reutiliza o ID publicado quando a localização dos CSVs mensais muda."""
        prefixo=f'{self.ativo}_{self.periodo}-{self.dados_hash[:10]}-'
        for meta in sorted(self.raiz.glob(prefixo+'*/lote.json')):
            pasta=meta.parent
            info=json.loads(meta.read_text(encoding='utf-8-sig'))
            if (info['lote']!=pasta.name or info['sha256_csv']!=self.dados_hash
                    or info['sha256_motor']!=self.motor_hash):
                continue
            salvo=json.loads((pasta/'perfil.json').read_text(encoding='utf-8-sig'))
            if {**salvo,'arquivo':self.p['arquivo']}==self.p:
                return pasta.name
        return None

    def preco(self,ticks):
        return numero(self.tick*ticks)

    def ticks(self,valor):
        return inteiro(D(valor)/self.tick,'preço ou distância em ticks',0)

    def converter(self,x):
        if self.p['grade']=='original':
            return [Bar(r.t,*(self.ticks(v) for v in r[1:])) for r in x],float(self.tick)
        # Calibração histórica exclusiva da série WIN ajustada, antes de reagrupar.
        p=sorted({float(v) for b in x for v in b[1:]})
        dif=[b-a for a,b in zip(p,p[1:])]
        candidatos=[v for v in dif if v<6]
        if not candidatos:raise ValueError('Sem amostra para estimar a grade WIN ajustada')
        passo=median(candidatos)
        idx=[0]
        for v in dif:idx.append(idx[-1]+round(v/passo))
        a,b=linear_regression(idx,p)
        k=[round(b/a)+i for i in idx]
        lo=max((v-.005001)/i for v,i in zip(p,k))
        hi=min((v+.005001)/i for v,i in zip(p,k))
        if lo>hi:raise ValueError('Grade WIN incompatível')
        mapa=dict(zip(p,k))
        return [Bar(r.t,*(mapa[float(v)] for v in r[1:])) for r in x],(lo+hi)/2

    def agrupar(self,barras):
        # A abertura de zeragem é somente um preço de saída. Nenhum OHLC futuro entra no cálculo.
        by_t={r.t:r for r in barras}
        if self.limite not in by_t:return []
        res=[]
        for t in range(self.abertura,self.limite,self.tf):
            grupo=[by_t.get(m) for m in range(t,t+self.tf,self.fonte)]
            if None in grupo:
                res.clear()  # conserva só o trecho contínuo final
                continue
            res.append(Bar(t,grupo[0].o,max(b.h for b in grupo),min(b.l for b in grupo),grupo[-1].c))
        res.append(Bar(self.limite,*([by_t[self.limite].o]*4)))
        return res

    def linhas_csv(self):
        p=self.p
        with self.arq.open(encoding=p['codificacao'],newline='') as f:
            it=csv.reader(f,delimiter=p['delimitador'])
            next(it,None)
            for line,row in enumerate(it,2):
                if not row:continue
                try:dt=datetime.strptime(row[0].strip(),p['formato_data'])
                except ValueError as e:raise ValueError(f'{self.arq.name}, linha {line}: {e}') from e
                yield self.arq.name,line,dt,row[1:5]

    def ler(self):
        bruto=defaultdict(list)
        origem=fonte_mt5.linhas(self) if self.mensal else self.linhas_csv()
        for nome,line,dt,precos in origem:
            try:
                t=dt.hour*60+dt.minute
                if dt.second or dt.microsecond:raise ValueError('Horário com segundos fora da grade')
                if not self.abertura<=t<=self.fim:continue
                if (t-self.abertura)%self.fonte:raise ValueError('Horário incompatível com minutos_fonte')
                vals=[Decimal(x.strip().replace(self.p['decimal'],'.')) for x in precos]
                bar=Bar(t,*vals)
                if any(not v.is_finite() or v<=0 for v in vals) or not bar.l<=min(bar.o,bar.c)<=max(bar.o,bar.c)<=bar.h:
                    raise ValueError('OHLC inconsistente ou preço não positivo')
                bruto[dt.date().isoformat()].append(bar)
            except (InvalidOperation,ValueError,TypeError) as e:
                raise ValueError(f'{nome}, linha {line}: {e}') from e
        sessoes=[];audit=[]
        esperados=set(range(self.abertura,self.fim+1,self.fonte))
        for dia in sorted(bruto):
            x=sorted(bruto[dia])
            if len({r.t for r in x})!=len(x):raise ValueError(f'{dia}: horário duplicado')
            try:barras,passo=self.converter(x)
            except ValueError as e:raise ValueError(f'{dia}: {e}') from e
            y=self.agrupar(barras)
            faltas=sorted(esperados-{r.t for r in x})
            motivo='sem zeragem' if not y else 'trecho insuficiente' if len(y)<3 else ''
            info=dict(data=dia,candles=len(x),inicio=hora(x[0].t),fim=hora(x[-1].t),
                      passo_csv=passo,inicio_usado=hora(y[0].t) if not motivo else '',
                      fim_usado=hora(self.limite) if not motivo else '',candles_completos=max(0,len(y)-1),
                      fora_grade=sum(any(v%self.tick for v in r[1:]) for r in x),
                      sem_amplitude=sum(r.h==r.l for r in x),faltas=' '.join(map(hora,faltas)),exclusao=motivo)
            audit.append(info)
            if not motivo:
                sessoes.append((dia,y))
                if self.mensal:fonte_mt5.agregar(self,dia,y)
        if not sessoes:raise ValueError('Sem sessões utilizáveis. Confira horários, período da fonte e zeragem.')
        if self.corte=='auto':self.corte=sessoes[min(len(sessoes)-1,max(1,len(sessoes)*3//5))][0]
        self.completos={r['data'] for r in audit if not r['faltas']}
        return sessoes,audit
