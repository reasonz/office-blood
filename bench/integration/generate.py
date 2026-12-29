from pathlib import Path
from docx import Document
from docx.shared import Inches
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE
from pptx.dml.color import RGBColor
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.formatting.rule import CellIsRule
from datetime import datetime
base=Path(__file__).parent
img=str(base/'mark.png')
d=Document()
d.add_heading('季度简报',1)
d.add_paragraph('检查原料','List Number')
d.add_paragraph('复核库存','List Number')
d.add_picture(img,width=Inches(1))
t=d.add_table(rows=3,cols=3)
t.cell(0,0).merge(t.cell(0,2)).text='区域合计'
t.cell(1,0).merge(t.cell(2,0)).text='北区'
t.cell(1,1).text='收入'
t.cell(2,1).text='成本'
d.save(base/'report.docx')
p=Presentation()
s=p.slides.add_slide(p.slide_layouts[6])
for shape,x,y,w,h,color,txt in [(MSO_SHAPE.RECTANGLE,1,1,5,1,'184E77','季度简报'),(MSO_SHAPE.OVAL,7,1,2,2,'007D67','完成')]:
 a=s.shapes.add_shape(shape,*map(Inches,[x,y,w,h]))
 a.fill.solid();a.fill.fore_color.rgb=RGBColor.from_string(color)
 a.text=txt
s.shapes.add_picture(img, Inches(1),Inches(3),Inches(2),Inches(2))
chart=CategoryChartData()
chart.categories=['一月','二月','三月']
chart.add_series('订单',(35,18,49))
s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED,*map(Inches,[4,3,5,4]),chart)
p.save(base/'review.pptx')
w=Workbook()
s=w.active
s.title='总览'
for i,(name,v,fmt) in enumerate([('日期',datetime(2024,2,29),'yyyy-mm-dd'),('占比',.1234,'0.00%'),('金额',12345.6,'"$"#,##0.00'),('数量',1234567,'#,##0'),('时间',datetime(2026,12,31,15,7,8),'hh:mm:ss'),('差异',-42,'0.00')],1):
 s.append([name,v])
 s['B'+str(i)].number_format=fmt
s['A1'].font=Font(b=True,color='FF184E77',italic=True)
s['A1'].fill=PatternFill('solid',fgColor='FFDBEAFE')
s['A1'].alignment=Alignment(horizontal='center')
s.conditional_formatting.add('B2:B6',CellIsRule(operator='lessThan',formula=['0'],fill=PatternFill('solid',fgColor='FFFFCCCC')))
w.save(base/'formats.xlsx')
w=Workbook()
s=w.active
s.append(["='价格 表'!B1*2","=SUM('价格 表'!B1:B3)",'=Data!A1+5','=LEN("中文ABC")','=UPPER("abc")','=LOWER("XYZ")','=LEFT("订单号",2)','=RIGHT("编号009",3)'])
t=w.create_sheet('价格 表')
for v in (12,13,14): t.append(['单价',v])
w.create_sheet('Data').append([45])
w.save(base/'links.xlsx')
from openpyxl.chart import BarChart, Reference
from openpyxl.drawing.image import Image
w=Workbook()
ws=w.active
ws.append(['月份','订单'])
for i,n in enumerate([35,18,49],1):
    ws.append([str(i)+'月',n])
chart=BarChart()
chart.add_data(Reference(ws,min_col=2,min_row=1,max_row=4),titles_from_data=True)
chart.set_categories(Reference(ws,min_col=1,min_row=2,max_row=4))
ws.add_chart(chart,'D2')
ws.add_image(Image(img),'C1')
w.save(base/'dashboard.xlsx')
