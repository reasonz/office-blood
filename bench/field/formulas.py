"""Replay scalar arithmetic cases with numeric arguments and numeric cached results."""
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as ET
import json, math, re, subprocess, sys, tempfile
from fetch import cache

part='xl/worksheets/sheet1.xml'
with ZipFile(cache/'FormulaEvalTestData_Copy.xlsx') as source:
    cells={c.get('r'):c for c in ET.fromstring(source.read(part)).iterfind('.//{*}c')}
def number(c):
    if c is not None and c.get('t','n')=='n':
        return c.findtext('{*}v')
def argument(s):
    if re.fullmatch(r'[A-Z]+[0-9]+',s):
        return number(cells.get(s))
    if re.fullmatch(r'-?[0-9]+(?:\.[0-9]+)?',s):
        return s
cases=[]
for address,cell in cells.items():
    match=re.fullmatch(r'(ROUNDUP|ROUNDDOWN|SIGN|TRUNC|QUOTIENT|ROUND|INT|MOD|ABS|SQRT|LOG10|POWER|SIN|COS|TAN|ATAN|ATAN2|ASIN|ACOS|EXP|LN|LOG|DEGREES|RADIANS|FACT|EVEN|ODD|SINH|COSH|TANH|GEOMEAN|HARMEAN)\(([^()]*)\)',cell.findtext('{*}f') or '')
    if not match or not number(cell): continue
    args=[argument(x.strip()) for x in match[2].split(',')]
    if all(args):
        cases.append((address,match[1],match[1]+'('+','.join(args)+')',float(number(cell))))
assert cases
with tempfile.TemporaryDirectory() as folder:
    book=Path(folder)/'scalar.xlsx'
    with ZipFile('formula.xlsx') as src,ZipFile(book,'w') as dst:
        for key in src.namelist():
            data=src.read(key)
            if key==part:
                rows=''.join(f'<row r="{i}"><c r="A{i}"><f>{expr}</f><v/></c></row>' for i,(_,_,expr,_) in enumerate(cases,1))
                data=re.sub('<sheetData>.*?</sheetData>','<sheetData>'+rows+'</sheetData>',data.decode(),flags=re.S).replace('A1:B2',f'A1:A{len(cases)}').encode()
            dst.writestr(key,data)
    subprocess.run([sys.argv[1],'recalc',book],check=True)
    with ZipFile(book) as z:
        actual=list(ET.fromstring(z.read(part)).iterfind('.//{*}c'))
    assert len(actual)==len(cases)
    results={}
    for (address,fn,expr,expected),cell in zip(cases,actual):
        assert cell.findtext('{*}f')==expr
        ok=math.isclose(float(number(cell)),expected,abs_tol=1e-12,rel_tol=1e-12)
        results[address]=dict(function=fn,match=ok)
        if not ok: print(address,expr,expected,number(cell))
    print(sum(r['match'] for r in results.values()),'/',len(results))
    Path('dist/scalar.json').write_text(json.dumps(results,indent=2)+'\n')
