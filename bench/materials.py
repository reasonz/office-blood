"""Generate small native OOXML cases with python-docx, python-pptx and openpyxl."""
from pathlib import Path
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX
from pptx import Presentation
from pptx.util import Inches
from openpyxl import Workbook

base = Path(__file__).parent/'corpus'
base.mkdir(exist_ok=True)
for name, alignment in [('center', WD_ALIGN_PARAGRAPH.CENTER), ('right', WD_ALIGN_PARAGRAPH.RIGHT), ('justify', WD_ALIGN_PARAGRAPH.JUSTIFY)]:
    d = Document()
    p = d.add_paragraph('项目报告 '+name)
    p.alignment = alignment
    d.add_paragraph('普通段落')
    d.save(base/(name+'.docx'))
d = Document()
p = d.add_paragraph('H')
p.add_run('2').font.subscript = True
p.add_run('O + x')
p.add_run('3').font.superscript = True
d.save(base/'science.docx')
d = Document()
p = d.add_paragraph()
p.add_run('需复核').font.highlight_color = WD_COLOR_INDEX.YELLOW
p.add_run(' 已确认')
d.save(base/'highlight.docx')
for name, rows in {
    'budget':[['季度','销售额'],['一季度','1280'],['二季度','2350']],
    'mixed':[['A & B','<目标>','Δ'],['東京','研发','🙂']],
    'sparse':[['区域','','备注'],['','100','完成']],
    'breaks':None,
}.items():
    deck = Presentation()
    slide = deck.slides.add_slide(deck.slide_layouts[5])
    slide.shapes.title.text = '复盘'
    if rows:
        t = slide.shapes.add_table(len(rows),len(rows[0]), *map(Inches,[1,2,7,3])).table
        for i,row in enumerate(rows):
            for j,v in enumerate(row):
                t.cell(i,j).text = v
    else:
        slide.shapes.add_textbox(*map(Inches,[1,2,7,3])).text_frame.text = '第一行\v第二行'
    slide.shapes.add_textbox(*map(Inches,[1,6,7,1])).text = '结束'
    deck.save(base/(name+'.pptx'))
for name, row in {
    'rounding':[12.375,'=ROUND(A1,2)','=ROUND(-2.5,0)','=ROUND(125,-1)'],
    'math':[7,'=POWER(A1,2)','=MOD(-7,3)','=INT(-2.3)'],
    'averages':[3,7,'=SUM(A1:B1)','=AVERAGE(A1:B1)','=MAX(A1:B1)'],
    'logical':[5,'=IF(A1>=5,1,0)','=IF(A1<0,0,A1*3)'],
    'roots':[81,'=SQRT(A1)','=ABS(-42)','=SQRT(-1)'],
}.items():
    book = Workbook()
    book.active.append(row)
    book.save(base/(name+'.xlsx'))
