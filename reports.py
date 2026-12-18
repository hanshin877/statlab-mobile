"""Session-local exports, with literal string cells and embedded Korean type."""
from io import BytesIO
from importlib.metadata import distribution
from threading import RLock
from xml.sax.saxutils import escape
import re
import numpy as np
import pandas as pd
import qrcode
from openpyxl import Workbook
from openpyxl.styles import PatternFill, Font, Alignment
from openpyxl.utils import get_column_letter
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, LongTable, TableStyle
from PIL import Image as PILImage

URL = 'https://statlab877.streamlit.app/'
FONT = distribution('koreanize-matplotlib').locate_file('koreanize_matplotlib/fonts')
LOCK = RLock()
pdfmetrics.registerFont(TTFont('Nanum',str(FONT/'NanumGothic.ttf')))
pdfmetrics.registerFont(TTFont('NanumB',str(FONT/'NanumGothicBold.ttf')))


def qr():
    out = BytesIO()
    qrcode.make(URL).save(out,format='PNG')
    return out.getvalue()


def chart_png(chart):
    import vl_convert as vl
    spec = chart.properties(width=630,height=300).to_dict()
    spec['config']['font']='NanumGothic'
    for key in ['axis','legend','header']:
        spec['config'].setdefault(key,{}).update(labelFont='NanumGothic',titleFont='NanumGothic')
    with LOCK:
        vl.register_font_directory(str(FONT))
        return vl.vegalite_to_png(spec,scale=2)


def literal(s):
    return re.sub(r'[\x00-\x08\x0b-\x0c\x0e-\x1f]', '',str(s))


def excel(title,notes,tables):
    book=Workbook()
    book.remove(book.active)
    intro=pd.DataFrame({'순서':range(1,len(notes)+1),'분석 요약':notes})
    for idx,(name,t) in enumerate([('요약',intro)]+tables):
        ws=book.create_sheet(name)
        ws.freeze_panes='B3'
        ws.sheet_view.showGridLines=False
        ws.merge_cells(start_row=1,start_column=1,end_row=1,end_column=max(2,len(t.columns)))
        ws.cell(1,1,'StatLab   /   '+title+'    ·    '+name).font=Font(size=14,bold=True,color='14394E')
        ws.row_dimensions[1].height=32
        for j,h in enumerate(t.columns,1):
            cell=ws.cell(2,j,literal(h))
            cell.data_type='s'
            cell.font=Font(bold=True,color='FFFFFF')
            cell.fill=PatternFill('solid',fgColor='087D70')
            ws.column_dimensions[get_column_letter(j)].width=96 if idx==0 and j==2 else min(48,max(18,len(str(h))*2+5, max((len(str(x))*2+3 for x in t.iloc[:100,j-1] if isinstance(x,str)),default=0)))
        ws.row_dimensions[2].height=23
        for i,row in enumerate(t.itertuples(index=False,name=None),3):
            for j,x in enumerate(row,1):
                if pd.isna(x): continue
                if isinstance(x,np.generic): x=x.item()
                cell=ws.cell(i,j)
                if isinstance(x,str):
                    cell.value=literal(x)
                    cell.data_type='s'
                elif isinstance(x,float) and not np.isfinite(x):
                    cell.value=str(x)
                else:
                    cell.value=x
                    if isinstance(x,float):
                        cell.number_format='0.0000E+00' if 0<abs(x)<.0001 else '0.000000'
                if i%2: cell.fill=PatternFill('solid',fgColor='EAF4F3')
                cell.alignment=Alignment(wrap_text=True,vertical='center')
            if idx==0: ws.row_dimensions[i].height=42
    out=BytesIO()
    book.save(out)
    return out.getvalue()


def fmt(x):
    if pd.isna(x): return '—'
    if isinstance(x,float): return f'{x:.3g}' if 0<abs(x)<1e-4 else f'{x:.6f}'.rstrip('0').rstrip('.')
    return literal(x)


def pdf(title,notes,tables,pictures):
    out=BytesIO()
    doc=SimpleDocTemplate(out,pagesize=A4,leftMargin=38,rightMargin=38,topMargin=66,bottomMargin=52,title='StatLab '+title)
    flow=[]
    def para(s,size=10,bold=False,color='#15344B',pad=6):
        return Paragraph(escape(literal(s)),ParagraphStyle('K',fontName='NanumB' if bold else 'Nanum',fontSize=size,
                    leading=size*1.48,wordWrap='CJK',textColor=colors.HexColor(color),spaceAfter=pad,keepWithNext=bold and size>=12))
    def page(c,d):
        c.setFillColor(colors.HexColor('#007D70'))
        c.setFont('NanumB',12)
        c.drawString(38,800,'STATLAB   /   통계 실습실')
        c.setFont('Nanum',9)
        c.drawRightString(556,800,'분석 결과 보고서     '+str(d.page))
        c.setStrokeColor(colors.HexColor('#AACBC9'))
        c.line(38,788,556,788)
        c.drawString(38,27,URL)
        c.drawRightString(556,27,'교육용  ·  관찰 자료의 관계만으로 인과를 단정할 수 없습니다.')
    flow.append(para(title,21,True))
    for s in notes: flow.append(para(s))
    for label,png in pictures:
        w,h=PILImage.open(BytesIO(png)).size
        scale=min(490/w,195/h)
        flow.extend([para(label,12,True,'#007D70'),Image(BytesIO(png),w*scale,h*scale),Spacer(1,10)])
    for name,t in tables:
        if t.empty: continue
        flow.append(para(name,13,True,'#007D70'))
        if len(t)>80 or len(t.columns)>10:
            flow.append(para('PDF에는 최대 80행과 10열을 표시합니다. 전체 표는 엑셀에서 확인하세요.',9))
        t=t.iloc[:80,:10]
        head=[para(str(x)[:50],8,True,'#FFFFFF',0) for x in t.columns]
        rows=[[para(fmt(x)[:100],8,False,'#12344D',0) for x in row] for row in t.itertuples(index=False,name=None)]
        weights=[1.45 if j==0 or col in ['검정','판정','대상'] else 1 for j,col in enumerate(t.columns)]
        tb=LongTable([head]+rows,colWidths=[505*w/sum(weights) for w in weights],repeatRows=1)
        tb.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#087D70')),
                ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.HexColor('#EDF5F5'),colors.white]),
                ('VALIGN',(0,0),(-1,-1),'MIDDLE'),('LEFTPADDING',(0,0),(-1,-1),3),('RIGHTPADDING',(0,0),(-1,-1),3)]))
        flow.extend([tb,Spacer(1,14)])
    with LOCK:
        doc.build(flow,onFirstPage=page,onLaterPages=page)
    return out.getvalue()
