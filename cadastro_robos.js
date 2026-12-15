// Incorporado aos dois HTMLs para que funcionem offline.
const robotStore={
 key:'astra.robos.v1',
 stages:['Candidato','Em teste','Testado no MT5','Arquivado'],
 tested:{lot:'WIN_M5-3e69b36283-ce3ec747f2-a71f79a48e',magic:'818843078356',
  name:'Faixa de abertura · 3 candles',stage:'Testado no MT5',date:'2026-12-14T21:03:38-03:00',
  note:'Clear · WIN$ · Backtest da versão 1.01\nTeste de 01/01 a 13/12/2026 · 69 entradas confirmadas. Saldo inicial de R$ 1.000 e saldo final de R$ 2.611,80. Período diferente do estudo Astra.'},
 read(raw,includeTested){
  if(raw===null)return includeTested?[{...this.tested}]:[];
  const list=JSON.parse(raw);
  if(!Array.isArray(list)||list.some(r=>!r||typeof r.magic!=='string'||!/^\d+$/.test(r.magic)||!this.stages.includes(r.stage)))
   throw Error('Cadastro inválido');
  return list;
 }
};
