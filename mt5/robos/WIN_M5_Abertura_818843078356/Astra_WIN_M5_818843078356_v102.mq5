// Astra individual | Abertura-3-840-955-D-700-200
// Lote WIN_M5-4a8227de14-97fbc58716-f169edc4d3 | grafico em observacao, ordens apenas no testador
#property version "1.02"
#property description "Astra WIN M5 | Abertura-3-840-955-D-700-200 | Grafico sem ordens"
#include <Trade/Trade.mqh>

const string Base="WIN", Setup="Abertura";
const ENUM_TIMEFRAMES TF=PERIOD_M5;
const ulong Magic=818843078356;
const double Param=3, TickSize=5, VolumeEA=1;
const double StopDist=700, TargetDist=200;
const int Direction=1, Session=540, First=840, Last=955, End=1050;
input int ServerOffsetMinutes=0; // Hora do servidor menos hora do estudo
CTrade trade;
datetime processed=0, consumed=0;
int interval;

double priceStep;
int checkedBars=0, missingOpen=0, signals=0, filled=0;
long units(double price) { return (long)MathRound(price/priceStep); }
int signOf(long d) { return (d>0 ? 1 : d<0 ? -1 : 0); }

// Barras fechadas em ordem cronologica. Valores convertidos em ticks.
struct Candle { long o,h,l,c; };
bool aligned(double value,double step)
{
   return step>0 && MathAbs(value/step-MathRound(value/step))<1e-7;
}

int Signal(const Candle &x[],int count)
{
   int i=count-1, n=(int)Param;
   Candle b=x[i];
   if(b.h==b.l) return 0;
   if(Setup=="Cor") return signOf(b.c-b.o);
   if(Setup=="Sequencia")
   {
      if(count<n) return 0;
      int d=signOf(b.c-b.o);
      for(int j=count-n;j<i;j++) if(signOf(x[j].c-x[j].o)!=d) return 0;
      return d;
   }
   if(Setup=="Engolfo")
   {
      if(i<1) return 0;
      Candle p=x[i-1];
      if(b.c>p.h && b.o<=p.l) return 1;
      if(b.c<p.l && b.o>=p.h) return -1;
      return 0;
   }
   if(Setup=="Pavio")
   {
      if(100*(b.h-MathMax(b.o,b.c))>=n*(b.h-b.l)) return -1;
      if(100*(MathMin(b.o,b.c)-b.l)>=n*(b.h-b.l)) return 1;
      return 0;
   }
   if(Setup=="Deslocamento")
   {
      long delta=b.c-x[0].o;
      return MathAbs(delta)>units(Param) ? signOf(delta) : 0;
   }
   if(Setup=="Bollinger")
   {
      if(count<n) return 0;
      double sum=0, squares=0;
      for(int j=count-n;j<count;j++)
      {
         double diff=(double)(x[j].c-b.c);
         sum+=diff;
         squares+=diff*diff;
      }
      // |fechamento - media| > 2 desvios populacionais
      if(5*sum*sum>4*n*squares) return sum<0 ? 1 : -1;
      return 0;
   }
   if(i<n) return 0;
   int start=Setup=="Abertura" ? 0 : i-n;
   long hi=x[start].h, lo=x[start].l;
   for(int j=start+1;j<start+n;j++)
   {
      hi=MathMax(hi,x[j].h);
      lo=MathMin(lo,x[j].l);
   }
   if(Setup=="Abertura")
   {
      if(b.c>hi && x[i-1].c<=hi) return 1;
      if(b.c<lo && x[i-1].c>=lo) return -1;
   }
   if(Setup=="Canal") return b.c>hi ? 1 : b.c<lo ? -1 : 0;
   if(Setup=="Falso" && b.c>=lo && b.c<=hi)
   {
      if(b.h>hi && b.l>=lo) return -1;
      if(b.l<lo && b.h<=hi) return 1;
   }
   return 0;
}

int OnInit()
{
   interval=PeriodSeconds(TF);
   double step=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP);
   double minVol=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN);
   double maxVol=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX);
   priceStep=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE);
   Print("Astra 1.02 ",_Symbol," ",EnumToString(_Period)," | tick MT5=",priceStep,
         " estudo=",TickSize," | volume=",VolumeEA," min=",minVol," max=",maxVol,
         " passo=",step," | modo=",EnumToString((ENUM_SYMBOL_TRADE_MODE)SymbolInfoInteger(_Symbol,SYMBOL_TRADE_MODE)));
   if(StringFind(_Symbol,Base)!=0 || _Period!=TF)
   {
      Print("Esperado ",Base," ",EnumToString(TF));
      return INIT_PARAMETERS_INCORRECT;
   }
   if(MathAbs(ServerOffsetMinutes)>1440 || ((Session+ServerOffsetMinutes)*60)%interval!=0)
   {
      Print("Abertura desalinhada. Confira ServerOffsetMinutes=",ServerOffsetMinutes);
      return INIT_PARAMETERS_INCORRECT;
   }
   // O passo do simbolo pode ser mais fino que o passo da estrategia.
   if(!aligned(TickSize,priceStep) || !aligned(StopDist,priceStep) || !aligned(TargetDist,priceStep))
   {
      Print("Grade incompativel com o estudo. Confira o tick do contrato selecionado.");
      return INIT_PARAMETERS_INCORRECT;
   }
   if(!MQLInfoInteger(MQL_TESTER))
   {
      if(!EventSetTimer(5))
      {
         Print("Falha ao iniciar observacao: ",GetLastError());
         return INIT_FAILED;
      }
      Print("Astra em observacao | sem ordens | magic ",Magic);
      OnTimer();
      return INIT_SUCCEEDED;
   }
   if(VolumeEA<minVol || VolumeEA>maxVol || !aligned(VolumeEA,step))
   {
      Print("Volume do estudo incompativel com o simbolo. Confira min, max e passo acima.");
      return INIT_PARAMETERS_INCORRECT;
   }
   if(SymbolInfoInteger(_Symbol,SYMBOL_TRADE_MODE)!=SYMBOL_TRADE_MODE_FULL)
   {
      Print("O simbolo nao permite compra e venda. Selecione um contrato negociavel no testador.");
      return INIT_FAILED;
   }
   trade.SetExpertMagicNumber(Magic);
   if(!trade.SetTypeFillingBySymbol(_Symbol))
   {
      Print("Politica de preenchimento indisponivel para ",_Symbol);
      return INIT_FAILED;
   }
   Print("Astra Abertura-3-840-955-D-700-200 | magic ",Magic);
   return INIT_SUCCEEDED;
}

// Reconstroi o primeiro sinal do dia, inclusive ao anexar o EA apos a janela.
// O candle i fornece apenas o horario. Signal usa os candles anteriores.
string Observe(datetime now)
{
   if(!TerminalInfoInteger(TERMINAL_CONNECTED) || now<=0) return "Aguardando conexao";
   datetime local=now-ServerOffsetMinutes*60;
   datetime midnight=local-local%86400+ServerOffsetMinutes*60;
   if(now<midnight+First*60) return "Antes da janela de entrada";
   datetime open=midnight+Session*60;
   MqlRates rates[];
   int count=CopyRates(_Symbol,TF,open,now,rates);
   if(count<2) return "Aguardando candles do dia";
   bool needsOpen=Setup=="Abertura" || Setup=="Deslocamento";
   if(needsOpen && rates[0].time!=open) return "Sem candle de abertura da sessao";
   Candle x[];
   ArrayResize(x,count);
   int used=0;
   for(int i=0;i<count;i++)
   {
      if(rates[i].time>midnight+Last*60) break;
      if(i>0 && rates[i].time-rates[i-1].time!=interval)
      {
         if(needsOpen) return "Historico incompleto desde a abertura";
         used=0;
      }
      if(used>0 && rates[i].time>=midnight+First*60)
      {
         int side=Direction*Signal(x,used);
         if(side!=0)
            return "Sinal do dia: "+(side>0 ? "COMPRA" : "VENDA")+" | "+
                   TimeToString(rates[i].time,TIME_MINUTES)+" (servidor) | sem ordem";
      }
      x[used].o=units(rates[i].open);
      x[used].h=units(rates[i].high);
      x[used].l=units(rates[i].low);
      x[used].c=units(rates[i].close);
      used++;
   }
   if(rates[count-1].time+interval<=MathMin(now,midnight+Last*60))
      return "Aguardando atualizacao do historico";
   return now>=midnight+(Last+1)*60 ? "Janela encerrada sem sinal" : "Aguardando sinal";
}

void OnTimer()
{
   if(MQLInfoInteger(MQL_TESTER)) return;
   datetime now=TimeTradeServer();
   Comment("ASTRA 1.02 | OBSERVACAO | SEM ORDENS\n",_Symbol," M5 | Magic ",Magic,
           "\nAbertura-3-840-955-D-700-200 | ",StringFormat("%02d:%02d - %02d:%02d",First/60,First%60,Last/60,Last%60),
           " (estudo)\n",Observe(now),
           "\nServidor: ",TimeToString(now,TIME_DATE|TIME_SECONDS));
}

bool Confirm(bool ok,string action)
{
   if(ok && trade.ResultRetcode()==TRADE_RETCODE_DONE) return true;
   Print(action," | ",trade.ResultRetcode()," ",trade.ResultRetcodeDescription());
   return false;
}

void OnTick()
{
   if(!MQLInfoInteger(MQL_TESTER)) return;
   MqlTick q;
   if(!SymbolInfoTick(_Symbol,q)) return;
   datetime local=q.time-ServerOffsetMinutes*60;
   datetime day=local-local%86400;
   int minute=(int)((local-day)/60);
   datetime midnight=day+ServerOffsetMinutes*60;
   if(PositionSelect(_Symbol))
   {
      if(PositionGetInteger(POSITION_MAGIC)!=(long)Magic) return;
      ulong ticket=(ulong)PositionGetInteger(POSITION_TICKET);
      int side=PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY ? 1 : -1;
      double entry=PositionGetDouble(POSITION_PRICE_OPEN);
      double price=SymbolInfoInteger(_Symbol,SYMBOL_CHART_MODE)==SYMBOL_CHART_MODE_LAST ? q.last : q.bid;
      bool reached=price>0 && side*(units(price)-units(entry))>=units(TargetDist+TickSize);
      if(minute>=End || PositionGetInteger(POSITION_TIME)<midnight || reached)
         Confirm(trade.PositionClose(ticket),"Saida");
      else
      {
         // Reconciliar o stop inicial com o preco efetivo de execucao.
         double sl=NormalizeDouble(entry-side*StopDist,_Digits);
         if(units(PositionGetDouble(POSITION_SL))!=units(sl))
            Confirm(trade.PositionModify(ticket,sl,0),"Ajuste de stop");
      }
      return;
   }
   if(consumed==day || minute<First || minute>Last || OrdersTotal()>0) return;
   datetime bar=iTime(_Symbol,TF,0);
   datetime open=midnight+Session*60;
   if(bar<=processed || bar<=open || q.time<bar || q.time>=bar+interval) return;
   int at=(int)((bar-midnight)/60);
   if(at<First || at>Last || (bar-open)%interval!=0) return;
   MqlRates rates[];
   int count=CopyRates(_Symbol,TF,open,bar-1,rates);
   if(count<=0 || rates[count-1].time!=bar-interval) return;
   processed=bar;
   int from=count-1;
   while(from>0 && rates[from].time-rates[from-1].time==interval) from--;
   if((Setup=="Abertura" || Setup=="Deslocamento") && rates[from].time!=open)
   {
      missingOpen++;
      return;
   }
   checkedBars++;
   Candle x[];
   ArrayResize(x,count-from);
   for(int j=from;j<count;j++)
   {
      x[j-from].o=units(rates[j].open);
      x[j-from].h=units(rates[j].high);
      x[j-from].l=units(rates[j].low);
      x[j-from].c=units(rates[j].close);
   }
   int d=Direction*Signal(x,count-from);
   if(!d) return;
   consumed=day;
   signals++;
   Print("Sinal ",TimeToString(bar)," lado ",d);
   double quote=d>0 ? q.ask : q.bid;
   double sl=NormalizeDouble(quote-d*StopDist,_Digits);
   bool ok=d>0 ? trade.Buy(VolumeEA,_Symbol,0,sl,0,"Astra") :
                 trade.Sell(VolumeEA,_Symbol,0,sl,0,"Astra");
   if(Confirm(ok,"Entrada")) filled++;
}

void OnDeinit(const int reason)
{
   if(!MQLInfoInteger(MQL_TESTER) && reason!=REASON_INITFAILED)
   {
      EventKillTimer();
      Comment("");
   }
   if(reason!=REASON_INITFAILED && MQLInfoInteger(MQL_TESTER))
      Print("Astra | barras avaliadas=",checkedBars," sem abertura continua=",missingOpen,
            " sinais=",signals," entradas confirmadas=",filled);
}
