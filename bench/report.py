import hashlib, html, json, math, re, statistics
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

base = Path('bench')
meta,*rows = map(json.loads,(base/'samples.jsonl').read_text().splitlines())
print(meta)
def source(path):
    with ZipFile(path) as z:
        def xml(part):
            return ET.fromstring(z.read(part))
        def texts(root):
            return [''.join(t.text or '' for t in p.findall('.//{*}t')) for p in root.findall('.//{*}p')]
        if path.endswith('xlsx'):
            return [''.join(c.itertext()) for c in xml('xl/worksheets/sheet1.xml').findall('.//{*}c')]
        if path.endswith('pptx'):
            return [t for i in range(1,101) for t in texts(xml(f'ppt/slides/slide{i}.xml')) if t]
        return texts(xml('word/document.xml'))

for case in ['real.docx','bench/big.docx','bench/big.xlsx','bench/big.pptx','html','edit']:
    path = 'real.docx' if case in ('html','edit') else case
    expected = source(path)
    stats = []
    for j in (0,1):
        group = sorted(r for r in rows if r[0]==case and r[2]==j)
        assert [r[1] for r in group]==list(range(len(group))) and len(group)>1
        assert all(r[6]==hashlib.sha256(Path(path).read_bytes()).hexdigest() for r in group)
        times = sorted(r[3] for r in group[1:])
        stats.append([group[0][3],statistics.median(times),times[math.ceil(.95*len(times))-1]])
        raw = (base/f'{Path(case).name}-{j}.out').read_bytes()
        assert hashlib.sha256(raw).hexdigest()==group[0][5]
        s = raw.decode()
        if case=='html':
            body = s.split('<body',1)[1].split('</body>')[0]
            actual = html.unescape(re.sub('<[^>]+>','',body))
            assert all(t in actual for t in expected)
        elif case=='edit':
            for r in group:
                content = '\n'.join([f'BASELINE{r[1]:03}',*expected[1:]])
                assert hashlib.sha256(content.encode()).hexdigest()==r[5]
        else:
            assert len(set(r[5] for r in group))==1
            lines = [l for l in s.splitlines() if l and not l.startswith(('===','--- Slide'))]
            if j: lines = [re.sub(r'^\[.*?\]\] ', '',l) for l in lines]
            if case.endswith('xlsx'):
                lines = [v.split('=',1)[-1] for l in lines for v in l.split('\t')]
            assert lines==expected,(case,j,len(lines),len(expected),next(((a,b) for a,b in zip(lines,expected) if a!=b),None))
    print(case,len(expected),len(times),*[tuple(round(v,2) for v in a) for a in stats],round(stats[1][1]/stats[0][1],2))
