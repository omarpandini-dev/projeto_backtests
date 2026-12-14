"""Gera um painel Excel a partir dos arquivos produzidos pelo backtest."""
from datetime import datetime
import csv, json
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill
from openpyxl.chart import LineChart, Reference
from openpyxl.utils import get_column_letter as letra
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.formatting.rule import CellIsRule
import re

def carregar(PASTA,nome):
    def valor(x):
        if re.fullmatch('-?[0-9]+',x):return int(x)
        if re.fullmatch('-?[0-9]+,[0-9]+',x):return float(x.replace(',','.'))
        if re.fullmatch('[0-9]{4}-[0-9]{2}-[0-9]{2}',x):return datetime.fromisoformat(x)
        return x
    with (PASTA/(nome+'.csv')).open(encoding='utf-8-sig') as f:
        return [{k:valor(v) for k,v in row.items()} for row in csv.DictReader(f,delimiter=';')]
def gerar(PASTA):
    wb=Workbook()
    s=wb.active
    s.title='Painel'
    navy='122A46'; teal='006E6B'; grey='455C73'; light='E8F3F3'; white='FFFFFF'
    real='"R$" #,##0.00;[Red]("R$" #,##0.00);"-"'
    pct='0.0"%"'
    def fundo(c):return PatternFill('solid',fgColor=c)
    def faixa(ws,i,j,txt,cor=navy,tam=12,altura=26,fg=white):
        ws.merge_cells(start_row=i,end_row=i,start_column=1,end_column=j)
        c=ws.cell(i,1,txt)
        c.font=Font(name='Calibri',size=tam,bold=True,color=fg)
        c.fill=fundo(cor)
        c.alignment=Alignment(vertical='center',indent=1,wrap_text=True)
        ws.row_dimensions[i].height=altura
    def titulo(ws,i,labels):
        for j,v in enumerate(labels,1):
            c=ws.cell(i,j,v);c.fill=fundo(teal);c.font=Font(color=white,bold=True,size=10)
            c.alignment=Alignment(horizontal='center',vertical='center',wrap_text=True)
        ws.row_dimensions[i].height=32
    def bloco(i,labels,dados,formatos):
        titulo(s,i,labels)
        for a,row in enumerate(dados,i+1):
            for col,x in enumerate(row,1):
                c=s.cell(a,col,x)
                c.font=Font(color=navy,bold=(col==1),size=11)
                c.fill=fundo(light if (a-i)%2 else 'F3F7FB')
                c.alignment=Alignment(horizontal='left' if col==1 else 'right',vertical='center',indent=1)
                if col in formatos:c.number_format=formatos[col]
            s.row_dimensions[a].height=23
    info=json.loads((PASTA/'lote.json').read_text())
    res=carregar(PASTA,'resumo')
    s.sheet_view.showGridLines=False
    s.sheet_view.zoomScale=85
    s.sheet_properties.pageSetUpPr.fitToPage=True
    s.page_setup.orientation='landscape'
    s.page_setup.paperSize=s.PAPERSIZE_A3
    s.page_setup.fitToWidth=1
    s.page_setup.fitToHeight=1
    for j,w in enumerate([21,15,15,15,16,16,16,16,16],1):s.column_dimensions[letra(j)].width=w
    faixa(s,1,9,f"{info['ativo']}  {info['periodo']}    /    Estratégias intradiárias • {info['nome']}",navy,18,40)
    r=res[0]
    faixa(s,2,9,f"{r['inicio']:%d/%m/%Y} a {r['fim']:%d/%m/%Y}    •    R$ {r['inicial_R']} iniciais    •    {info['contratos']} unidade(s)    •    Custo total de R$ {info['custo']}    •    {info['cenarios']} cenários",light,11,28,teal)
    faixa(s,3,9,'Somente a escolha pelo treino, quando disponível, antecede a validação. Os demais destaques usam todo o período.', 'FFF1D9',11,36,'804216')
    bloco(5,['Seleção','Stop (pts)','Alvo (pts)','Operações','Acerto','Treino','Validação','Lucro total','Saldo final'],
          [[x[k] for k in ['caso','stop','alvo','operacoes','acerto_pct','treino_R','validacao_R','lucro_R','saldo_R']] for x in res],{5:pct,6:real,7:real,8:real,9:real})
    bloco(10,['Seleção','Queda máx.','Queda máx. %','Menor saldo','Perdas seguidas','Fator de lucro','Média por operação','Meses positivos','Estresse (R$)'],
          [[x[k] for k in ['caso','dd_R','dd_pct','min_saldo_R','perdas_seguidas','fator_lucro','media_R','meses_positivos','estresse_R']] for x in res],
          {2:real,3:pct,4:real,6:'0.00',7:'"R$" 0.00',9:real})
    faixa(s,15,9,'Saldo após cada pregão    /    R$ por data do arquivo',navy,12,24)
    s.freeze_panes='B6'
    faixa(s,34,9,'Critérios de leitura',navy)
    for i,t in enumerate([
        f"Histórico  |  Maior lucro acumulado entre as contas ativas, se houver. Validação desde {info['corte']}.",
        "Treino  |  Melhor nota antes do corte, quando há estratégias elegíveis. Queda menor indica uma seleção retrospectiva com limite de R$ 500.",
        f"Fonte de {info['fonte']} min. Sinais em {info['minutos']} min. Passo de preço {info['tick']}. Encerramento às {info['zeragem']}.",
        'Valores após custos estimados, antes de IR. Consulte as abas de sensibilidade e de auditoria dos pregões.'
    ],35):faixa(s,i,9,t,light if i%2 else 'F3F7FB',11,34,navy)
    s.print_area='A1:I38'
    def aba(nome,arq,sub,campos=None):
        ws=wb.create_sheet(nome)
        rows=carregar(PASTA,arq)
        if not rows:
            faixa(ws,1,6,nome+'    /    Sem registros neste lote')
            return
        if arq=='cenarios':rows.sort(key=lambda x:-x['lucro_R'])
        chaves=list(rows[0])
        if campos:chaves=campos+[k for k in chaves if k not in campos]
        ws.sheet_view.showGridLines=False
        ws.sheet_view.zoomScale=85
        ws.sheet_properties.tabColor=teal
        faixa(ws,1,min(len(chaves),9),nome+'    /    '+sub,navy,12,36)
        titulo(ws,2,chaves)
        for j,k in enumerate(chaves,1):
            w=max(14,len(k)+5)
            if k in ['id','lote','caso','teste','escolha','motivo','padrao','fase','sentido']:w=max(w,max(len(str(x[k])) for x in rows)+4)
            if k=='faltas':w=55
            ws.column_dimensions[letra(j)].width=w
        for i,row in enumerate(rows,3):
            for j,k in enumerate(chaves,1):
                v=row[k]
                c=ws.cell(i,j,v)
                if isinstance(v,datetime):c.number_format='dd/mm/yyyy'
                elif k.endswith('_pct'):c.number_format=pct
                elif k=='media_R':c.number_format='"R$" 0.00;[Red]("R$" 0.00)'
                elif k.endswith('_R') or arq=='saldos':c.number_format=real
                elif isinstance(v,float):c.number_format='0.000000' if k=='passo_csv' else '0.000'
        tb=Table(displayName='Dados'+arq,ref=f'A2:{letra(len(chaves))}{len(rows)+2}')
        tb.tableStyleInfo=TableStyleInfo(name='TableStyleMedium2',showRowStripes=True)
        ws.add_table(tb)
        ws.freeze_panes='B3'
        return ws
    curva=aba('Saldos','saldos','Capital por pregão em R$')
    chart=LineChart()
    chart.add_data(Reference(curva,min_col=2,max_col=curva.max_column,min_row=2,max_row=curva.max_row),titles_from_data=True)
    chart.set_categories(Reference(curva,min_col=1,min_row=3,max_row=curva.max_row))
    chart.height=9.2;chart.width=25.5
    chart.legend.position='b'
    chart.x_axis.tickLblPos='low'
    chart.x_axis.numFmt='dd/mm'
    chart.x_axis.tickLblSkip=15
    chart.y_axis.numFmt='#,##0'
    for serie,color in zip(chart.series,['00867C','D3831F','3857A1']):
        serie.graphicalProperties.line.solidFill=color
        serie.graphicalProperties.line.width=24000
        serie.smooth=False
    s.add_chart(chart,'A16')
    aba('Mensal','mensal','Valores após custos, antes de impostos.')
    aba('Sensibilidade','sensibilidade',f"Estresse usa custo total de R$ {info['estresse']}. Atraso de um candle.",['caso','teste','operacoes','lucro_R','validacao_R','dd_R','estresse_R'])
    aba('Operações','operacoes','Horário inicial de cada candle. Preços nas unidades do ativo.',['caso','data','entrada','lado','preco','saida','preco_saida','motivo','resultado_R','saldo_R'])
    cols=['id','padrao','stop','alvo','operacoes','lucro_R','dd_R','treino_R','validacao_R','estresse_R','acerto_pct','interrompido','escolha']
    aba('Famílias','familias','Melhor nota de treino entre os elegíveis de cada família.',cols)
    aba('Cenários','cenarios','Todas as combinações do lote, ordenadas por lucro histórico. Filtre por padrão, horários ou risco.',cols)
    aba('Pregões','pregoes','Auditoria da grade de preços e das lacunas do CSV.')
    wb.save(PASTA/'analise.xlsx')

if __name__=='__main__':
    from perfil import Perfil
    gerar(Perfil().pasta)
