// Astra Monitor | observação da conta atual, sem funções de negociação
#property version "1.00"
#property description "Astra Monitor | somente leitura | use um gráfico separado"
#include <Generic/HashMap.mqh>

input string Cadastro="AstraMonitor.csv"; // Arquivo em MQL5/Files
input int Intervalo=5;                    // Atualização em segundos (2 a 60)

struct Totals
{
   double day,week,month,all;
};
struct Robot
{
   long magic;
   string title,market;
   int charts,positions;
   double floating;
   Totals pnl;
};
Robot bots[];
CHashMap<long,int> byMagic;
const string prefix="AstraView.";
bool dirty=true,historyOK=false,positionsOK=false;
datetime lastRead=0,lastDay=0;
int page=0,pages=1,lastRows=-1;
string source="";
bool hedging=false;

int FindBot(long magic)
{
   int index;
   if(magic>0 && byMagic.TryGetValue(magic,index)) return index;
   return -1;
}
int Register(long magic,string title,string market)
{
   int i=FindBot(magic);
   if(i>=0) return i;
   i=ArraySize(bots);
   if(ArrayResize(bots,i+1,64)<0) return -1;
   ZeroMemory(bots[i]);
   bots[i].magic=magic;
   bots[i].title=title;
   bots[i].market=market;
   byMagic.Add(magic,i);
   dirty=true;
   return i;
}
bool LoadList()
{
   if(!FileIsExist(Cadastro))
   {
      ArrayFree(bots);
      byMagic.Clear();
      Register(818843078356,"Faixa de abertura","WIN M5");
      source="Cadastro inicial";
      return true;
   }
   int f=FileOpen(Cadastro,FILE_READ|FILE_TXT|FILE_ANSI|FILE_SHARE_READ,';',CP_UTF8);
   if(f==INVALID_HANDLE) return false;
   bool valid=FileReadString(f)=="magic;ativo;periodo;nome";
   Robot temp[];
   CHashMap<long,int> unique;
   while(valid && !FileIsEnding(f))
   {
      string line=FileReadString(f),col[];
      if(line=="") continue;
      if(StringSplit(line,';',col)!=4){valid=false;break;}
      long m=StringToInteger(col[0]);
      int n=ArraySize(temp);
      if(m<=0 || (string)m!=col[0] || col[1]=="" || col[2]=="" || col[3]=="" ||
         !unique.Add(m,n) || ArrayResize(temp,n+1,64)<0){valid=false;break;}
      temp[n].magic=m;
      temp[n].title=col[3];
      temp[n].market=col[1]+" "+col[2];
   }
   FileClose(f);
   if(!valid) return false;
   ArrayFree(bots);
   byMagic.Clear();
   for(int j=0;j<ArraySize(temp);j++) Register(temp[j].magic,temp[j].title,temp[j].market);
   source="Meus robôs";
   return true;
}

// O gerador usa Astra_ATIVO_PERIODO_MAGIC e aceita o sufixo de versão _v101.
void ScanCharts()
{
   for(int j=0;j<ArraySize(bots);j++) bots[j].charts=0;
   for(long chart=ChartFirst();chart>=0;chart=ChartNext(chart))
   {
      if(chart==ChartID()) continue;
      string name=ChartGetString(chart,CHART_EXPERT_NAME);
      StringReplace(name,".ex5","");
      string part[];
      int count=StringSplit(name,'_',part);
      if(count<4 || part[0]!="Astra") continue;
      int end=count-1;
      if(StringFind(part[end],"v")==0) end--;
      if(end<3) continue;
      long magic=StringToInteger(part[end]);
      if(magic<=0 || (string)magic!=part[end]) continue;
      string asset=part[1];
      for(int k=2;k<end-1;k++) asset+="_"+part[k];
      int i=Register(magic,"Astra "+(string)magic,asset+" "+part[end-1]);
      if(i>=0) bots[i].charts++;
   }
}

void AddResult(Totals &v,datetime at,double net,datetime day,datetime week,datetime month)
{
   v.all+=net;
   if(at>=month) v.month+=net;
   if(at>=week) v.week+=net;
   if(at>=day) v.day+=net;
}
bool ReadHistory(datetime now,datetime day)
{
   MqlDateTime t;
   if(!TimeToStruct(day,t)) return false;
   datetime week=day-((t.day_of_week+6)%7)*86400;
   datetime month=day-(t.day-1)*86400;
   if(!HistorySelect(0,now)) return false;
   CHashMap<long,int> owners;
   for(int i=0;i<ArraySize(bots);i++) ZeroMemory(bots[i].pnl);
   int count=HistoryDealsTotal();
   for(int j=0;j<count && !IsStopped();j++)
   {
      ulong ticket=HistoryDealGetTicket(j);
      if(ticket==0) return false;
      long type=HistoryDealGetInteger(ticket,DEAL_TYPE);
      if(type!=DEAL_TYPE_BUY && type!=DEAL_TYPE_SELL) continue;
      int i=FindBot(HistoryDealGetInteger(ticket,DEAL_MAGIC));
      if(hedging)
      {
         long position=HistoryDealGetInteger(ticket,DEAL_POSITION_ID);
         if(position>0)
         {
            int owner;
            if(owners.TryGetValue(position,owner)) i=owner;
            else if(HistoryDealGetInteger(ticket,DEAL_ENTRY)==DEAL_ENTRY_IN)
               owners.Add(position,i);
         }
      }
      if(i<0) continue;
      double net=HistoryDealGetDouble(ticket,DEAL_PROFIT)+HistoryDealGetDouble(ticket,DEAL_COMMISSION)
                +HistoryDealGetDouble(ticket,DEAL_FEE)+HistoryDealGetDouble(ticket,DEAL_SWAP);
      AddResult(bots[i].pnl,(datetime)HistoryDealGetInteger(ticket,DEAL_TIME),net,day,week,month);
   }
   return !IsStopped();
}
bool ReadOpen()
{
   for(int i=0;i<ArraySize(bots);i++)
   {
      bots[i].positions=0;
      bots[i].floating=0;
   }
   if(!hedging) return false;
   for(int j=PositionsTotal()-1;j>=0;j--)
   {
      if(PositionGetTicket(j)==0) return false;
      int i=FindBot(PositionGetInteger(POSITION_MAGIC));
      if(i<0) continue;
      bots[i].positions++;
      bots[i].floating+=PositionGetDouble(POSITION_PROFIT)+PositionGetDouble(POSITION_SWAP);
   }
   return true;
}

const color BG=C'15,23,42',PANEL=C'27,40,64',INK=C'240,245,255',MUTED=C'163,181,208';
const color GREEN=C'71,223,172',RED=C'255,131,144',BLUE=C'112,179,255',GOLD=C'255,202,119';
double scale=1;
int Px(int v){return (int)MathRound(scale*v);}
string Money(double value,bool valid)
{
   if(!valid) return "—";
   if(MathAbs(value)<0.005) return "0.00";
   return (value>0?"+":"")+DoubleToString(value,2);
}
color Tone(double value,bool valid)
{
   if(!valid || MathAbs(value)<0.005) return MUTED;
   return value>0?GREEN:RED;
}
void Element(string id,ENUM_OBJECT type,int x,int y,int w=0,int h=0,color fill=clrNONE)
{
   string name=prefix+id;
   if(ObjectFind(0,name)<0)
   {
      ObjectCreate(0,name,type,0,0,0);
      ObjectSetInteger(0,name,OBJPROP_SELECTABLE,false);
      ObjectSetInteger(0,name,OBJPROP_HIDDEN,true);
      ObjectSetInteger(0,name,OBJPROP_CORNER,CORNER_LEFT_UPPER);
      ObjectSetInteger(0,name,OBJPROP_BACK,false);
   }
   ObjectSetInteger(0,name,OBJPROP_XDISTANCE,Px(x));
   ObjectSetInteger(0,name,OBJPROP_YDISTANCE,Px(y));
   if(type==OBJ_LABEL) return;
   ObjectSetInteger(0,name,OBJPROP_XSIZE,Px(w));
   ObjectSetInteger(0,name,OBJPROP_YSIZE,Px(h));
   ObjectSetInteger(0,name,OBJPROP_BGCOLOR,fill);
   if(type==OBJ_RECTANGLE_LABEL)
   {
      ObjectSetInteger(0,name,OBJPROP_BORDER_TYPE,BORDER_FLAT);
      ObjectSetInteger(0,name,OBJPROP_COLOR,fill);
   }
}
void Text(string id,int x,int y,string s,color c,int size=10,bool right=false,bool bold=false)
{
   Element(id,OBJ_LABEL,x,y);
   string name=prefix+id;
   ObjectSetInteger(0,name,OBJPROP_ANCHOR,right?ANCHOR_RIGHT_UPPER:ANCHOR_LEFT_UPPER);
   ObjectSetString(0,name,OBJPROP_FONT,bold?"Segoe UI Semibold":"Segoe UI");
   ObjectSetInteger(0,name,OBJPROP_FONTSIZE,size);
   ObjectSetInteger(0,name,OBJPROP_COLOR,c);
   ObjectSetString(0,name,OBJPROP_TEXT,s);
}
void Button(string id,int x,int y,int w,string title)
{
   Element(id,OBJ_BUTTON,x,y,w,27,C'42,62,94');
   string name=prefix+id;
   ObjectSetInteger(0,name,OBJPROP_ZORDER,10);
   ObjectSetInteger(0,name,OBJPROP_BORDER_COLOR,C'62,88,125');
   ObjectSetInteger(0,name,OBJPROP_COLOR,INK);
   ObjectSetInteger(0,name,OBJPROP_FONTSIZE,9);
   ObjectSetString(0,name,OBJPROP_TEXT,title);
}
void Draw()
{
   int width=(int)(ChartGetInteger(0,CHART_WIDTH_IN_PIXELS)/scale);
   int height=(int)(ChartGetInteger(0,CHART_HEIGHT_IN_PIXELS)/scale);
   int w=MathMin(1300,MathMax(920,width-20));
   int per=MathMax(1,MathMin(20,(height-244)/52));
   int n=ArraySize(bots),active=0,positions=0;
   double amounts[5]={0,0,0,0,0};
   for(int i=0;i<n;i++)
   {
      if(bots[i].charts>0) active++;
      positions+=bots[i].positions;
      amounts[0]+=bots[i].pnl.day;
      amounts[1]+=bots[i].pnl.week;
      amounts[2]+=bots[i].pnl.month;
      amounts[3]+=bots[i].pnl.all;
      amounts[4]+=bots[i].floating;
   }
   pages=MathMax(1,(n+per-1)/per);
   page=MathMin(page,pages-1);
   int rows=MathMin(n-page*per,per);
   if(rows!=lastRows)
   {
      ObjectsDeleteAll(0,prefix);
      lastRows=rows;
   }
   int bottom=178+rows*52;
   Element("bg",OBJ_RECTANGLE_LABEL,8,8,w,bottom+42,BG);
   Text("title",26,20,"ASTRA   /   Monitor",INK,15,false,true);
   Text("charts",240,25,(string)active+" de "+(string)n+" em gráfico    ·    "+
        (positionsOK?(string)positions:"—")+" posições    ·    "+AccountInfoString(ACCOUNT_CURRENCY),MUTED);
   bool online=TerminalInfoInteger(TERMINAL_CONNECTED);
   Text("clock",w-137,25,online?TimeToString(TimeTradeServer(),TIME_DATE|TIME_SECONDS):"Sem conexão",online?GREEN:RED,10,true);
   Button("refresh",w-118,20,108,"Atualizar");
   string labels[5]={"Hoje","Semana","Mês","Total","Em aberto"};
   int col=(w-30)/5,step=(w-362)/5;
   for(int k=0;k<5;k++)
   {
      string key=(string)k;
      int x=24+k*col;
      bool valid=k==4?positionsOK:historyOK;
      Element("tile"+key,OBJ_RECTANGLE_LABEL,x,62,col-7,66,PANEL);
      Text("metric"+key,x+12,69,labels[k],MUTED,9);
      Text("amount"+key,x+12,89,Money(amounts[k],valid),Tone(amounts[k],valid),14,false,true);
      Text("column"+key,w-18-(4-k)*step,143,labels[k],MUTED,9,true);
   }
   Text("name",27,143,"Robô  /  Magic Number",MUTED,9);
   Text("status",231,143,"No terminal",MUTED,9);
   for(int j=0;j<rows;j++)
   {
      int y=168+52*j;
      string key="r"+(string)j;
      Robot b=bots[page*per+j];
      Element(key,OBJ_RECTANGLE_LABEL,23,y,w-30,50,j%2==0?PANEL:C'20,32,53');
      string title=StringLen(b.title)>21?StringSubstr(b.title,0,20)+"…":b.title;
      Text(key+"n",31,y+5,title,INK,10,false,true);
      ObjectSetString(0,prefix+key+"n",OBJPROP_TOOLTIP,b.title+" | "+b.market);
      Text(key+"m",31,y+26,(string)b.magic+"  ·  "+StringSubstr(b.market,0,11),MUTED,8);
      Text(key+"s",231,y+5,b.charts>1?(string)b.charts+" gráficos":b.charts==1?"Em gráfico":"Sem gráfico",
           b.charts>1?GOLD:b.charts==1?BLUE:MUTED,10);
      Text(key+"p",231,y+26,positionsOK?(string)b.positions+" posições":"—",MUTED,8);
      double values[5]={b.pnl.day,b.pnl.week,b.pnl.month,b.pnl.all,b.floating};
      for(int k=0;k<5;k++)
      {
         bool valid=k==4?positionsOK:historyOK;
         Text(key+"v"+(string)k,w-18-(4-k)*step,y+14,Money(values[k],valid),Tone(values[k],valid),10,true,true);
      }
   }
   string note=source+"   ·   Semana desde segunda   ·   Horário do servidor   ·   Somente leitura";
   if(!hedging) note="Conta sem hedging. Resultado por Magic dos negócios. Posições consolidadas omitidas.";
   if(!historyOK) note="Histórico indisponível. Confira a conexão e o Diário.";
   if(!online) note="Desconectado. Dados indisponíveis até reconectar.";
   if(width<920 || height<bottom+50) note="Amplie o gráfico para visualizar o painel.";
   Text("info",26,bottom+7,note,historyOK?MUTED:GOLD,9);
   Button("prev",w-172,bottom+2,38,"<");
   Text("page",w-121,bottom+6,(string)(page+1)+" / "+(string)pages,INK,9);
   Button("next",w-52,bottom+2,38,">");
   ChartRedraw();
}

void Refresh(bool reload)
{
   if(reload)
   {
      if(!LoadList())
      {
         source="Falha no CSV";
         Print("Cadastro inválido ou indisponível em MQL5/Files/",Cadastro,". Mantida a lista anterior.");
      }
      dirty=true;
   }
   ScanCharts();
   datetime now=TimeTradeServer();
   if(now<TimeCurrent()) now=TimeCurrent();
   datetime day=now-now%86400;
   if(!TerminalInfoInteger(TERMINAL_CONNECTED) || now<=0)
   {
      historyOK=false;
      positionsOK=false;
      dirty=true;
   }
   else
   {
      if(dirty || lastDay!=day || now-lastRead>=60)
      {
         historyOK=ReadHistory(now,day);
         dirty=!historyOK;
         lastRead=now;
         lastDay=day;
      }
      positionsOK=ReadOpen();
   }
   Draw();
}
int OnInit()
{
   if(Intervalo<2 || Intervalo>60) return INIT_PARAMETERS_INCORRECT;
   scale=MathMax(1.0,TerminalInfoInteger(TERMINAL_SCREEN_DPI)/96.0);
   hedging=AccountInfoInteger(ACCOUNT_MARGIN_MODE)==ACCOUNT_MARGIN_MODE_RETAIL_HEDGING;
   if(!EventSetTimer(Intervalo)) return INIT_FAILED;
   Refresh(true);
   return INIT_SUCCEEDED;
}
void OnTrade(){dirty=true;}
void OnTimer(){Refresh(false);}
void OnChartEvent(const int eventId,const long &l,const double &d,const string &name)
{
   if(eventId==CHARTEVENT_CHART_CHANGE){Draw();return;}
   if(eventId!=CHARTEVENT_OBJECT_CLICK || StringFind(name,prefix)!=0) return;
   if(name==prefix+"prev") page=MathMax(0,page-1);
   else if(name==prefix+"next") page=MathMin(pages-1,page+1);
   else if(name!=prefix+"refresh") return;
   ObjectSetInteger(0,name,OBJPROP_STATE,false);
   Refresh(name==prefix+"refresh");
}
void OnDeinit(const int reason)
{
   EventKillTimer();
   ObjectsDeleteAll(0,prefix);
   ChartRedraw();
}
