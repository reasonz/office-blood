"""Compare independently verified values, media and archive contents."""
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from xml.etree import ElementTree as ET
import base64, json, re, shutil, subprocess, sys

base=Path(__file__).parent
blood, office=sys.argv[1:3]

def run(*args):
    return subprocess.check_output(args,text=True)

def contents(p):
    with ZipFile(p) as z:
        assert z.testzip() is None
        data={n:z.read(n) for n in z.namelist()}
        for n,b in data.items():
            if n.endswith(('.xml','.rels')):
                ET.fromstring(b)
        return data

def verify(name,html,text,ours):
    if name in ('review','report','dashboard'):
        imgs=re.findall(r'data:image/png;base64,([A-Za-z0-9+/=]+)',html)
        assert any(base64.b64decode(i)==(base/'mark.png').read_bytes() for i in imgs),name
    if name=='dashboard':
        graphic=html.split('<svg',1)[1].split('</svg>',1)[0]
        assert all(m in graphic for m in ('1月','2月','3月'))
        if ours:
            assert all(v in graphic for v in ('>35<','>18<','>49<'))
    if name=='review':
        for v in ['季度简报','完成','184E77','007D67','一月','二月','三月','<svg']:
            assert v in html,v
        if ours:
            for v in ['left:10.0%','width:50.0%','border-radius:50%','>35<','>18<','>49<']:
                assert v in html,v
    if name=='report':
        for v in ['1. 检查原料','2. 复核库存']:
            assert v in text,v
        assert re.search("colspan=['\"]3",html) and re.search("rowspan=['\"]2",html)
    if name=='formats':
        for v in ['2024-02-29','12.34%','$12,345.60','1,234,567','15:07:08','-42.00',
                  '#184E77','#DBEAFE','text-align:center','font-style:italic','#FFCCCC']:
            assert v in html,v
        assert '45351' in text and '0.1234' in text
    if name=='links':
        expected=['24','39','50','5','ABC','xyz','订单','009']
        row=text.splitlines()[0 if ours else 1]
        values=row.split('\t') if ours else re.findall(r'[A-H]1=([^\t]+)',row)
        assert values==expected, values

def edit_check(src,p):
    part,key,val={
        'report':('word/document.xml','p[0]','新报告'),
        'review':('ppt/slides/slide1.xml','slide[0].body[0]','新标题'),
        'formats':('xl/worksheets/sheet1.xml','B2','0.25'),
        'dashboard':('xl/worksheets/sheet1.xml','B2','77'),
        'links':('xl/worksheets/sheet1.xml','A1','88')
    }[src.stem]
    shutil.copyfile(src,p)
    run(blood,'edit',p,'set',key,val)
    before,after=contents(src),contents(p)
    assert set(before)==set(after)
    assert [k for k in before if before[k]!=after[k]]==[part]
    assert val in run(blood,'read',p)
    if src.stem=='dashboard':
        assert '>77</text>' in run(blood,'read',p,'-f','html')
    if src.stem=='formats':
        assert '25.00%' in run(blood,'read',p,'-f','html')
    if src.stem=='review':
        assert before[part].replace('季度简报'.encode(),val.encode())==after[part]

with TemporaryDirectory() as folder:
    tmp=Path(folder)
    for src in sorted(base.glob('*.*x')):
        p=tmp/src.name
        shutil.copyfile(src,p)
        try:
            verify(src.stem,run(office,'view',p,'html'),run(office,'view',p,'text'),False)
        finally:
            run(office,'close',p)
        verify(src.stem,run(blood,'read',src,'-f','html'),run(blood,'read',src),True)
        edit_check(src,p)
        print('PASS comparison and edit',src.name,flush=True)
    files=[*base.glob('*.*x'),*base.parent.glob('*.docx'),*base.parent.glob('*.xlsx'),
           *base.parent.glob('*.pptx'),*base.parent.joinpath('corpus').glob('*.*x'),
           *Path('.').glob('*.docx'),*Path('.').glob('*.xlsx'),*Path('.').glob('*.pptx')]
    total=0
    for src in sorted(files):
        script=tmp/'dump.jsonl'
        out=tmp/('copy'+src.suffix)
        run(blood,'dump',src,'--parts','-o',script)
        for line in script.read_text().splitlines():
            json.loads(line)
        run(blood,'replay',script,out)
        original=contents(src)
        assert original==contents(out),src
        assert run(blood,'validate',out).startswith('ok')
        total+=len(original)
    print('PASS package round trips',len(files),'documents',total,'parts')

    deck=tmp/'reordered.pptx'
    shutil.copyfile('real.pptx',deck)
    run(blood,'edit',deck,'swap-slide','0','1')
    assert run(blood,'read',deck).splitlines()[1]=='第二页'
    before=contents(deck)
    run(blood,'edit',deck,'set','slide[0].title','按顺序编辑')
    after=contents(deck)
    assert run(blood,'read',deck).splitlines()[1]=='按顺序编辑'
    assert [n for n in before if before[n]!=after[n]]==['ppt/slides/slide2.xml']
    print('PASS edit after slide reorder')
