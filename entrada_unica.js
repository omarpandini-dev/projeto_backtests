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
 <p>O limite de uma entrada vale por estratégia. Ao combinar cenários na carteira, pode haver operações simultâneas. Esta pesquisa não gera robôs.</p></section>
 <section class="panel"><h2>Escolha pelo treino</h2>
 <p>Até a véspera de ${dt(cfg.corte)}, exigimos 100 operações, queda máxima de até R$ 1.000, dois dos três blocos positivos e lucro com custo de ${money(cfg.estresse)}. A nota é a média entre o lucro de treino sob estresse dividido por 200 mais a queda de treino e a mediana dessa razão nos vizinhos. Os vizinhos mudam stop ou alvo em um passo da grade, inclusive nas diagonais.</p>
 <h2>Triagem após a validação</h2><p>${cfg.triagem} passaram. Além dos requisitos de treino, exigimos pelo menos 25 operações na validação, lucro nessa fase com custo de ${money(cfg.estresse)}, contas sem interrupção e maioria dos vizinhos positiva nas duas fases com esse custo. Os destaques mostram a maior nota de treino por padrão entre os aprovados. O maior lucro histórico usa todo o período.</p></section></div>`;
}
