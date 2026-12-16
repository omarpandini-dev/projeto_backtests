// Extensões do painel para as regras de uma entrada diária.
document.body.classList.add('entradaUnica');
Object.assign(names, B.unica.nomes);
Object.assign(rules, B.unica.regras);
const volumeLabel=r=>r.parametro===80?'< 80%':'≥ '+r.parametro+'%';
const emaColors=['#1679af','#b66b08','#8653bd'];
const inversas={
 Cruzamento:'EMA 5 cruza para baixo da 9, fechamento abaixo da 200 e amplitude ≥ 0,6 ATR.',
 Reteste:'EMA 5 < 9 < 200, máxima toca ou passa a 9, candle de baixa fecha abaixo da 5 e amplitude ≥ 0,6 ATR.',
 Arranque:'EMA 5 < 9 < 200, fechamento abaixo das três mínimas anteriores e corpo de baixa ≥ 0,45 ATR.',
 Impulso:'EMA 5 < 9 < 200, candle de baixa fecha abaixo da 5 e amplitude ≥ 0,9 ATR.',
 Rejeicao:'EMA 5 < 9, máxima toca ou passa a 200, candle de baixa fecha abaixo da 200 e pavio superior ≥ 0,25 ATR.',
 Extensao:'EMA 5 > 9 > 200, fechamento acima da 5 e pelo menos 1,25 ATR acima da 9.',
 Retomada:'EMA 5 < 9 < 200, fechamento anterior na 5 ou acima, fechamento atual abaixo da 5 e amplitude ≥ 0,4 ATR.'
};
function regraUnica(r){
 const compra=r.sentido==='direto'?rules:inversas;
 return '<b>Compra</b> · '+compra[r.padrao]+' Para venda, espelhe as condições. Exija volume real de '+B.unica.volume[r.parametro]+' da média dos 20 candles anteriores do mesmo horário.';
}
function sinalUnico(r,t,x,i,d){
 const [e,m,l,a,v,rel]=B.unica.ind[t.data][i-1];
 const start=i-1-(r.padrao==='Arranque'?3:['Cruzamento','Retomada'].includes(r.padrao)?1:0);
 const text=(d>0?rules:inversas)[r.padrao]+' Fechou em '+fmt(price(x[i-1][4]))+' com EMA 5 em '+fmt(e,2)+', EMA 9 em '+fmt(m,2)+', EMA 200 em '+fmt(l,2)+
  ' e ATR 14 de '+fmt(a,2)+' pts. Volume de '+fmt(v)+' ('+fmt(rel,2)+'% da média do horário, filtro '+volumeLabel(r)+').';
 return {start,text,ref:[],label:''};
}

// Arquivo local da simulação individual. Os horários do CSV já descontam o fuso.
function auditControls(r){
 return '<p class="small">Magic Number <b>'+B.magics[r.id]+'</b> · 1 contrato · uma entrada por pregão</p>'+
  '<details><summary style="cursor:pointer">Comparar com o testador do MT5</summary>'+
  '<p>Selecione o CSV Astra_U_ gerado pelo robô no fim do teste. O Diário do MT5 mostra a pasta. A comparação considera os dias em comum e agrupa a saída no candle do estudo.</p>'+
  '<input aria-label="Arquivo de conferência do MT5" type="file" accept=".csv" style="max-width:100%" onchange="readAudit(this)">'+
  '<p role="status" id="auditStatus"></p><div id="auditResult"></div></details>';
}
function auditTrades(r,raw){
 const [header,...lines]=raw.replace(/^\uFEFF/,'').trim().split(/\r?\n/);
 const [v,lot,id,magic,begin,end,first,last,flat,stop,target,symbol]=header.split(';');
 if(v!=='ASTRA_U1'||lot!==cfg.lote||id!==r.id||magic!==String(B.magics[id])||!symbol?.startsWith(cfg.ativo))
   throw Error('Confira o arquivo, o lote, o cenário e o Magic Number.');
 const toMinute=s=>Number(s.slice(0,2))*60+Number(s.slice(3,5));
 if(+first!==toMinute(r.das)||+last!==toMinute(r.ate)||+flat!==toMinute(r.zeragem)||+stop!==r.stop||+target!==r.alvo)
   throw Error('Os horários, o stop ou o alvo foram alterados no testador. Repita com os parâmetros originais.');
 function stampOf(s){
   if(!/^\d{4}\.\d\d\.\d\d ([01]\d|2[0-3]):[0-5]\d$/.test(s))throw Error('Data ou hora inválida.');
   return s.replaceAll('.','-');
 }
 const start=stampOf(begin).slice(0,10), finish=stampOf(end).slice(0,10);
 const dates=new Set(B.dias.map(([day])=>day).filter(day=>day>=start&&day<=finish));
 if(!dates.size)throw Error('O teste não inclui pregões deste estudo.');
 const deals=new Map(), positions=new Map(), expected=new Map();
 for(const t of simulate(r).operations)if(dates.has(t.data))expected.set(t.data,t);
 let outside=0;
 for(const line of lines){
   const [event,pos,ts,side,p,vol]=line.split(';'),when=stampOf(ts),day=when.slice(0,10);
   if(!/^\d+$/.test(pos)||!['1','-1'].includes(side)||!(+p>0)||!Number.isFinite(+p)||+vol!==1)throw Error('Negócio inválido ou volume diferente de um contrato.');
   const minute=toMinute(when.slice(11)), bar=time(minute-minute%cfg.minutos);
   if(event==='IN'){
     if(positions.has(pos)||deals.has(day))throw Error('Mais de uma entrada na mesma posição ou pregão.');
     const t={data:day,entrada:bar,lado:+side>0?'Compra':'Venda',preco:+p};
     positions.set(pos,t);
     if(dates.has(day))deals.set(day,t);else outside++;
   }else if(event==='OUT'){
     const t=positions.get(pos);
     if(!t||t.saida||(+side===1)===(t.lado==='Compra'))throw Error('Saída sem entrada correspondente.');
     t.saida=day===t.data?bar:day+' '+bar;t.preco_saida=+p;
   }else throw Error('Evento inválido.');
 }
 const diff=[];
 for(const day of dates){
   const a=expected.get(day),b=deals.get(day);
   if(!a&&!b)continue;
   const reason=!a?'Só no MT5':!b?'Só no Astra':['lado','entrada','preco','saida','preco_saida'].filter(k=>a[k]!==b[k]).join(', ');
   const show=t=>t?[t.lado,t.entrada,t.preco,t.saida||'aberta',t.preco_saida||''].join(' '):'—';
   if(reason)diff.push({data:day,diferenca:reason,astra:show(a),mt5:show(b)});
 }
 return {diff,expected:expected.size,actual:deals.size,days:dates.size,outside};
}
async function readAudit(input){
 const status=$('auditStatus'),out=$('auditResult'),r=active;
 out.replaceChildren();status.textContent='';
 if(!input.files.length)return;
 try{
   const result=auditTrades(r,await input.files[0].text()),list=result.diff;
   status.textContent=result.days+' pregões em comum · Astra '+result.expected+' entradas · MT5 '+result.actual+
    ' · '+list.length+' divergências · '+result.outside+' entradas fora da base. Confira se o primeiro e o último pregão foram completos.';
   if(!list.length)return;
   const btn=document.createElement('button');btn.className='btn';btn.textContent='Baixar divergências CSV';
   btn.onclick=()=>saveCSV('diferencas_'+B.magics[r.id]+'.csv','\ufeff'+[Object.keys(list[0]).join(';'),...list.map(o=>Object.values(o).join(';'))].join('\r\n'));
   out.append(btn);
   for(const item of list.slice(0,6)){
     const line=document.createElement('p');line.className='small';
     line.textContent=dt(item.data)+' · '+item.diferenca+' · Astra '+item.astra+' · MT5 '+item.mt5;
     out.append(line);
   }
 }catch(e){status.textContent=e.message}
}

function metodoUnico(){
 $('app').innerHTML=`<div class="doc"><section class="intro"><h1>Uma entrada por dia</h1>
 <p class="sub">${asset} · ${duration} · ${fmt(rows.length)} cenários</p></section>
 ${note('A triagem usa a validação. As combinações que passaram precisam de novos pregões para uma avaliação independente.',true)}
 <section class="panel"><h2>Indicadores e horários</h2>
 <p>EMAs de 5, 9 e 200 fechamentos e ATR de Wilder de 14 candles no período do estudo. A série continua entre pregões e usa os candles completos até a zeragem. A primeira referência da EMA é o primeiro fechamento. O ATR inclui o salto em relação ao fechamento anterior. Esperamos 600 candles antes de aceitar sinais.</p>
 <p>O volume real é a soma dos volumes do candle. A referência é a média dos últimos 20 volumes disponíveis no mesmo horário, excluindo o atual. Testamos abaixo de 80%, pelo menos 100% e pelo menos 130%. Os dois últimos filtros se sobrepõem.</p></section>
 <section class="panel"><h2>Sinais de compra no sentido direto</h2>
 ${Object.keys(B.unica.nomes).map(k=>'<p><b>'+names[k]+'</b> · '+rules[k]+'</p>').join('')}
 <p>Para venda, espelhe a regra. O sentido inverso troca os lados. As comparações com candles anteriores de cada padrão usam o mesmo pregão. A amplitude é a máxima menos a mínima.</p></section>
 <section class="panel"><h2>Execução</h2><p>Conta de ${money(cfg.capital)}, um contrato. Usamos o primeiro sinal fechado cuja próxima abertura cai na janela. A posição começa nessa abertura e termina no stop, no alvo ou às ${cfg.zeragem}. Quando ambos são atingidos, prevalece o stop. O alvo exige ultrapassagem por um tick. Saltos além do stop usam o preço de abertura. O saldo precisa cobrir o próximo stop e o custo. A queda máxima considera operações encerradas.</p>
 <p>O limite de uma entrada vale por estratégia. Ao combinar cenários na carteira, pode haver operações simultâneas. O botão de geração baixa o código individual para o testador do MT5. O gráfico comum funciona em observação.</p></section>
 <section class="panel"><h2>Escolha pelo treino</h2>
 <p>Até a véspera de ${dt(cfg.corte)}, exigimos 100 operações, queda máxima de até R$ 1.000, dois dos três blocos positivos e lucro com custo de ${money(cfg.estresse)}. A nota é a média entre o lucro de treino sob estresse dividido por 200 mais a queda de treino e a mediana dessa razão nos vizinhos. Os vizinhos mudam stop ou alvo em um passo da grade, inclusive nas diagonais.</p>
 <h2>Triagem após a validação</h2><p>${cfg.triagem} passaram. Além dos requisitos de treino, exigimos pelo menos 25 operações na validação, lucro nessa fase com custo de ${money(cfg.estresse)}, contas sem interrupção e maioria dos vizinhos positiva nas duas fases com esse custo. Os destaques mostram a maior nota de treino por padrão entre os aprovados. O maior lucro histórico usa todo o período.</p></section></div>`;
}
