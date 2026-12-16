"""Simulação intradiária por cenário. Preços em ticks, dinheiro em centavos."""
from collections import defaultdict, deque
from dataclasses import dataclass, asdict
from statistics import fmean
from decimal import Decimal
from perfil import minuto
from backtest import sinal

BASES = ('Cor','Sequencia','Engolfo','Canal','Falso','Abertura','Pavio','Bollinger','Deslocamento')
NOVOS = ('PullbackEMA','CanalVolume','CruzamentoVWAP')
FILTROS = ('medias','vwap','volume','atr')


@dataclass(frozen=True)
class Regra:
    inicio: str = '09:05'
    fim: str = '17:00'
    sentido: str = 'direto'
    stop: float = 350
    alvo: float = 500
    contratos: int = 1
    max_contratos: int = 2
    max_operacoes: int = 3
    max_entradas: int = 0
    max_perdas: int = 0
    espera_min: int = 0
    perda_dia: float = 0
    meta_dia: float = 0
    filtros: tuple = ()
    volume_periodos: int = 10
    volume_min: float = 1.2
    atr_min: float = 0
    atr_max: float = 0
    breakeven: float = 0
    trailing_inicio: float = 0
    trailing_distancia: float = 0
    parcial: float = 0
    qtd_parcial: int = 0
    reforco: str = 'nenhum'
    passo: float = 0
    max_reforcos: int = 0

    def validar(self,c):
        if not c.abertura<=minuto(self.inicio)<=minuto(self.fim)<c.limite:
            raise ValueError('Janela de entrada fora da sessão')
        if self.sentido not in ('direto','inverso') or self.reforco not in ('nenhum','contra','favor'):
            raise ValueError('Sentido ou reforço inválido')
        for k,v in asdict(self).items():
            if k in ('inicio','fim','sentido','reforco','filtros'):continue
            if type(v) not in (int,float) or not 0<=v<float('inf'):
                raise ValueError(f'{k} deve ser numérico e não negativo')
            if Regra.__annotations__[k] is int and type(v)!=int:raise ValueError(k+' deve ser inteiro')
        for k in ('stop','alvo','breakeven','trailing_inicio','trailing_distancia','parcial','passo'):
            c.ticks(getattr(self,k))
        if not 1<=self.contratos<=self.max_contratos or not self.stop or not self.alvo:
            raise ValueError('Confira os lotes, stop e alvo')
        if self.contratos+self.max_reforcos>self.max_contratos:
            raise ValueError('Reforços excedem o limite de contratos')
        if (self.reforco=='nenhum' and (self.passo or self.max_reforcos)) or (
                self.reforco!='nenhum' and not (self.passo and self.max_reforcos)):
            raise ValueError('Defina direção, passo e quantidade de reforços juntos')
        if self.qtd_parcial>=self.contratos or bool(self.parcial)!=bool(self.qtd_parcial) or self.parcial>=self.alvo:
            raise ValueError('A parcial exige contratos inteiros e precisa deixar saldo até o alvo')
        if bool(self.trailing_inicio)!=bool(self.trailing_distancia):
            raise ValueError('Informe início e distância do trailing')
        if not isinstance(self.filtros,(list,tuple)) or set(self.filtros)-set(FILTROS):
            raise ValueError('Filtro desconhecido')
        if not self.volume_periodos or not self.volume_min or self.atr_max and self.atr_min>self.atr_max:
            raise ValueError('Verifique os limites de volume e ATR')
        if 'atr' in self.filtros and not (self.atr_min or self.atr_max):
            raise ValueError('Defina o intervalo do ATR')
        for v in (self.perda_dia,self.meta_dia):centavos(v)


def centavos(v):
    n=Decimal(str(v))*100
    if int(n)!=n:raise ValueError('Valor em reais com fração de centavo')
    return int(n)


def preparar(c,dias,periodos,canais):
    """Volumes históricos excluem o candle de sinal. Indicadores da fonte já fechados."""
    for dia,x in dias:
        hist={n:deque(maxlen=n) for n in periodos}
        eventos=defaultdict(list)
        for i in range(1,len(x)-1):
            b=x[i-1]
            ind=c.indicadores[dia,b.t]
            e9,e50,e200,vwap,atr,vol=(ind[k] for k in (
                'ema9','ema50','ema200','vwap_hlc3_real_volume_daily','atr14_wilder','real_volume'))
            rel={}
            for n,janela in hist.items():
                if len(janela)==n and None not in janela and vol is not None and sum(janela)>0:
                    rel[n]=vol/fmean(janela)
                janela.append(vol)
            p=c.preco(b.c)
            media=0
            if None not in (e9,e50,e200):
                media=1 if e9>e50>e200 else -1 if e9<e50<e200 else 0
            lado=0 if vwap is None else (p>vwap)-(p<vwap)
            def incluir(f,n,d):
                if d:eventos[f,n].append((i,d,media,lado,rel,atr))
            for f,n,d in sinal(c,x,i):incluir(f,n,d)
            if b.h==b.l:continue
            if media and media==lado and media*(b.c-b.o)>0 and media*(p-e9)>0 and c.preco(b.l)<=e9<=c.preco(b.h):
                incluir('PullbackEMA',9,media)
            if i>=2 and lado and None not in (e9,e50) and lado*(e9-e50)>0:
                ant=x[i-2]
                vw=c.indicadores[dia,ant.t]['vwap_hlc3_real_volume_daily']
                if vw is not None and lado*(c.preco(ant.c)-vw)<=0:
                    incluir('CruzamentoVWAP',1,lado)
            if atr is not None and atr>0 and c.preco(b.h-b.l)>=atr:
                for n in canais:
                    if i<=n:continue
                    grupo=x[i-1-n:i-1]
                    if b.c>max(z.h for z in grupo):incluir('CanalVolume',n,1)
                    if b.c<min(z.l for z in grupo):incluir('CanalVolume',n,-1)
        yield dia,x,eventos


def selecionados(x,eventos,setup,n,r):
    ini,fim=minuto(r.inicio),minuto(r.fim)
    for i,sign,media,vw,rel,atr in eventos.get((setup,n),()):
        if not ini<=x[i].t<=fim:continue
        d=sign if r.sentido=='direto' else -sign
        if 'medias' in r.filtros and media!=d:continue
        if 'vwap' in r.filtros and vw!=d:continue
        if ('volume' in r.filtros or setup=='CanalVolume') and rel.get(r.volume_periodos,0)<r.volume_min:continue
        if 'atr' in r.filtros and (atr is None or atr<=0 or atr<r.atr_min or r.atr_max and atr>r.atr_max):continue
        yield i,d


def teto(a,b):
    return -(-a//b)


def ciclo(c,x,i,d,r,saldo,dia_liq,entradas,valor,custo):
    """Preços orientados pelo lado. caixa + qtd * preço é o resultado bruto em ticks."""
    inicio=x[i].o*d
    stop=inicio-c.ticks(r.stop)
    alvo=c.ticks(r.alvo)
    be,trail,dist,parcial,passo=map(c.ticks,(r.breakeven,r.trailing_inicio,r.trailing_distancia,r.parcial,r.passo))
    perda,meta=centavos(r.perda_dia),centavos(r.meta_dia)
    qtd=total=r.contratos
    base=inicio*qtd
    caixa=-base
    motivo_stop='Stop'
    fez_parcial=False
    pico=qtd
    ordens=[[x[i].t,'Entrada',inicio*d,qtd,qtd,inicio*d]]
    ajustes=[]
    recusas=0
    ultimo=inicio

    def limite():
        if not perda:return stop
        return max(stop,teto(total*custo-dia_liq-perda-caixa*valor,qtd*valor))

    def sair(preco,motivo):
        bruto=(caixa+qtd*preco)*valor
        ordens.append([b.t,motivo,preco*d,-qtd,0,None])
        return dict(i=i,k=k,lado=d,entrada=x[i].o,saida=preco*d,motivo=motivo,
                    bruto=bruto,custo=total*custo,liq=bruto-total*custo,pico=pico,
                    ordens=ordens,ajustes=ajustes,recusas=recusas)

    for k in range(i,len(x)):
        b=x[k]
        op=b.o*d
        ruim,bom=(b.l,b.h) if d>0 else (-b.h,-b.l)
        # Os níveis que já estavam ativos têm precedência sobre qualquer reforço.
        def favoravel(preco):
            nonlocal fez_parcial,caixa,qtd
            while True:
                target=teto(base,total)+alvo
                nivel=target
                motivo='Alvo'
                disparo=target+1
                if parcial and not fez_parcial:
                    nivel=teto(base,total)+parcial
                    motivo='Parcial'
                    disparo=nivel+1
                if meta:
                    goal=teto(meta-dia_liq+total*custo-caixa*valor,qtd*valor)
                    if goal<disparo:nivel=disparo=goal;motivo='Meta diária'
                if preco<disparo:return None
                if motivo!='Parcial':return sair(nivel,motivo)
                qtd-=r.qtd_parcial
                caixa+=r.qtd_parcial*nivel
                fez_parcial=True
                ordens.append([b.t,'Parcial',d*nivel,-r.qtd_parcial,qtd,d*base/total])

        piso=limite()
        if op<=piso:return sair(op,'Perda diária' if piso>stop else motivo_stop)
        saida=favoravel(op)
        if saida:return saida
        if k==len(x)-1:return sair(op,'Zeragem')
        if k>i and not fez_parcial and total-r.contratos<r.max_reforcos:
            sentido=1 if r.reforco=='favor' else -1
            if min(sentido*(d*x[k-1].c-ultimo),sentido*(op-ultimo))>=passo:
                risco=(caixa-op+(qtd+1)*stop)*valor-(total+1)*custo
                if (qtd<r.max_contratos and saldo+risco>=0 and (not perda or dia_liq+risco>=-perda)
                    and (not r.max_entradas or entradas+len(ordens)<r.max_entradas)
                    and minuto(r.inicio)<=b.t<=minuto(r.fim)):
                    total+=1
                    qtd+=1
                    pico=max(pico,qtd)
                    caixa-=op
                    base+=op
                    ultimo=op
                    ordens.append([b.t,'Reforço '+r.reforco,op*d,1,qtd,d*base/total])
                else:recusas+=1
        piso=limite()
        if ruim<=piso:
            motivo='Perda diária' if piso>stop else motivo_stop
            if motivo=='Stop' and bom>=teto(base,total)+alvo+1:motivo='Stop duplo'
            return sair(piso,motivo)
        saida=favoravel(bom)
        if saida:return saida
        # O máximo favorável do candle só muda a proteção a partir da próxima abertura.
        anterior=stop
        if be and bom>=teto(base,total)+be:
            neutro=teto(total*custo-caixa*valor,qtd*valor)
            if neutro>stop:stop=neutro;motivo_stop='Breakeven'
        if trail and bom>=teto(base,total)+trail and bom-dist>stop:
            stop=bom-dist
            motivo_stop='Trailing'
        if stop!=anterior:ajustes.append([x[k+1].t,motivo_stop,d*stop])
    raise ValueError('Sessão sem zeragem')


def simular(c,preparo,setup,n,r,estresse=False):
    r.validar(c)
    valor=centavos(c.tick*Decimal(str(c.p['valor_ponto'])))
    custo=centavos(c.p['estresse' if estresse else 'custo'])
    perda,meta=centavos(r.perda_dia),centavos(r.meta_dia)
    saldo=c.capital
    pausa=False
    ciclos=[]
    diario=[]
    for j,(dia,x,eventos) in enumerate(preparo):
        liquido=feitas=entradas=serie=bloqueadas=0
        proximo=0
        bloqueio='Saldo insuficiente' if pausa else ''
        for i,d in selecionados(x,eventos,setup,n,r):
            if bloqueio or x[i].t<proximo:
                bloqueadas+=1
                continue
            if saldo<r.contratos*(c.ticks(r.stop)*valor+custo):
                pausa=True;bloqueio='Saldo insuficiente';bloqueadas+=1
                continue
            if perda and liquido-r.contratos*custo<=-perda:
                bloqueio='Orçamento diário';bloqueadas+=1
                continue
            a=ciclo(c,x,i,d,r,saldo,liquido,entradas,valor,custo)
            saldo+=a['liq']
            liquido+=a['liq']
            entradas+=sum(o[3]>0 for o in a['ordens'])
            feitas+=1
            serie=serie+1 if a['liq']<0 else 0
            a.update(dia=j,ordem=feitas,sinal=x[i-1].t,ini=x[i].t,fim=x[a['k']].t,saldo=saldo)
            ciclos.append(a)
            proximo=x[a['k']].t+c.tf+max(c.tf,r.espera_min)
            if perda and (liquido<=-perda or a['motivo']=='Perda diária'):bloqueio='Perda diária'
            elif meta and liquido>=meta:bloqueio='Meta diária'
            elif r.max_perdas and serie>=r.max_perdas:bloqueio='Perdas consecutivas'
            elif r.max_operacoes and feitas>=r.max_operacoes:bloqueio='Máximo de operações'
            elif r.max_entradas and entradas>=r.max_entradas:bloqueio='Máximo de entradas'
        diario.append([feitas,entradas,liquido,saldo,bloqueio,bloqueadas])
    return ciclos,diario,pausa
