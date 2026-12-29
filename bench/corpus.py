"""Run from the package root with paths to both executables."""
from html.parser import HTMLParser
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

blood, office = sys.argv[1:]
values = dict(averages='3 7 10 5 7', logical='5 1 15', math='7 49 2 -3',
              roots='81 9 42 #NUM!', rounding='12.375 12.38 -3 130')
tables = dict(budget=[['季度','销售额'],['一季度','1280'],['二季度','2350']],
              mixed=[['A & B','<目标>','Δ'],['東京','研发','🙂']],
              sparse=[['区域','','备注'],['','100','完成']])

class Paragraphs(HTMLParser):
    def __init__(self):
        super().__init__()
        self.p = None
        self.span = ''
        self.seen = {}
    def handle_starttag(self, tag, attrs):
        style = dict(attrs).get('style','').replace(' ','').lower()
        if tag == 'p':
            self.p = style
        if tag == 'span':
            self.span = style
    def handle_endtag(self, tag):
        if tag == 'p':
            self.p = None
        if tag == 'span':
            self.span = ''
    def handle_data(self, text):
        if self.p is not None:
            self.seen[text] = self.p+';'+self.span

def verify(name, suffix, text):
    if suffix == '.xlsx':
        row = text.strip().splitlines()[-1]
        cells = re.sub(r'^\[/.+?\]\] ', '', row).split('\t')
        assert [re.sub(r'^[A-Z]+1=', '', c) for c in cells] == values[name].split(), row
    elif suffix == '.pptx':
        expected = ['复盘','第一行','第二行','结束'] if name=='breaks' else [
            '复盘','结束',*[v for row in tables[name] for v in row if v]]
        assert text.strip().splitlines()[1:] == expected, text
    else:
        parser = Paragraphs()
        parser.feed(text)
        styles = parser.seen
        if name == 'science':
            assert re.search('vertical-align:sub|top:0.15em',styles['2'])
            assert re.search('vertical-align:super|top:-0.35em',styles['3'])
        elif name == 'highlight':
            assert 'background-color:#ffff00' in styles['需复核']
            assert 'background-color:#ffff00' not in styles[' 已确认']
        else:
            assert 'text-align:'+name in styles['项目报告 '+name]
            assert 'text-align:'+name not in styles['普通段落']

with tempfile.TemporaryDirectory() as tmp:
    files = sorted(Path('bench/corpus').glob('*.*'))
    assert len(files) == 14
    for src in files:
        path = shutil.copy(src, tmp)
        fmt = 'html' if src.suffix == '.docx' else 'text'
        def read(fmt):
            return subprocess.check_output([blood,'read',src,'-f',fmt], text=True)
        try:
            ref = subprocess.check_output([office,'view',path,fmt], text=True)
        finally:
            subprocess.run([office,'close',path],check=True,stdout=subprocess.DEVNULL)
        for data in (ref, read(fmt)):
            verify(src.stem,src.suffix,data)
        if src.stem in tables:
            from html import escape
            page, md = read('html'), read('markdown')
            for row in tables[src.stem]:
                assert '<tr>'+''.join('<td>'+escape(v,quote=False)+'</td>' for v in row)+'</tr>' in page
                assert '|'+ '|'.join(row)+'|' in md
        print('PASS',src.name,flush=True)
