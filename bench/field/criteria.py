"""Exercise conditional aggregation through the packaged CLI, including saved caches."""
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape
from zipfile import ZipFile
import re
import subprocess
import sys

cases = [
    ('COUNTIFS(A1:A4,"华?",B1:B4,"<8")', 2),
    ('SUMIFS(B1:B4,A1:A4,"华*",B1:B4,">3")', 16),
    ('AVERAGEIFS(B1:B4,A1:A4,"华?",B1:B4,"<8")', 5),
    ('MINIFS(B1:B4,A1:A4,"华*")', 3),
    ('MAXIFS(B1:B4,A1:A4,"华*")', 9),
    ('COUNTIF(A1:A4,"~*")', 1),
]
part = 'xl/worksheets/sheet1.xml'
rows = []
for i, (expr, _) in enumerate(cases, 1):
    row = f'<row r="{i}">'
    if i <= 4:
        label, value = [('华北', 3), ('华南', 7), ('华东', 9), ('*', 20)][i-1]
        row += f'<c r="A{i}" t="inlineStr"><is><t>{label}</t></is></c><c r="B{i}"><v>{value}</v></c>'
    rows.append(row + f'<c r="C{i}"><f>{escape(expr)}</f><v>-1</v></c></row>')
with TemporaryDirectory() as tmp:
    book = Path(tmp) / 'criteria.xlsx'
    with ZipFile('formula.xlsx') as src, ZipFile(book, 'w') as dst:
        for name in src.namelist():
            data = src.read(name)
            if name == part:
                data = re.sub('<sheetData>.*?</sheetData>', '<sheetData>'+''.join(rows)+'</sheetData>',
                              data.decode(), flags=re.S).replace('A1:B2','A1:C6').encode()
            dst.writestr(name, data)
    subprocess.run([sys.argv[1], 'recalc', book], check=True)
    with ZipFile(book) as z:
        sheet = ET.fromstring(z.read(part))
    for i, (expr, expected) in enumerate(cases, 1):
        cell = sheet.find(f'.//{{*}}c[@r="C{i}"]')
        assert cell.findtext('{*}f') == expr
        assert float(cell.findtext('{*}v')) == expected, (expr, cell.findtext('{*}v'))
    print('PASS', len(cases), 'conditional formulas')
