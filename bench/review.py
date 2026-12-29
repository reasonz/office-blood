"""Run from the repository root. Add --schema to require the SDK companion."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET
from zipfile import ZipFile

exe = str(Path(sys.argv[1]).resolve())
schema = '--schema' in sys.argv

def run(*args, data=None, success=True):
    r = subprocess.run([exe, *args], input=data, capture_output=True, text=True, timeout=30)
    assert (r.returncode == 0) == success, (args, r.returncode, r.stdout, r.stderr)
    return r.stdout

def xml(path, member):
    with ZipFile(path) as z:
        return ET.fromstring(z.read(member))

def mutate(path, member, old, new):
    with ZipFile(path) as z:
        parts = [(n, z.read(n)) for n in z.namelist()]
    with ZipFile(path, 'w') as z:
        for n, b in parts:
            if n == member:
                assert old in b
                b = b.replace(old, new)
            z.writestr(n, b)

with tempfile.TemporaryDirectory() as tmp:
    base = Path(tmp)
    doc = base / 'review.docx'
    shutil.copyfile('real.docx', doc)
    run('edit', doc, 'track', 'on')
    assert xml(doc,'word/settings.xml').find('{*}trackRevisions') is not None
    if schema:
        run('validate',doc,'--schema')
    commands = [
        dict(command='revise', path='/p[2]', props=dict(author='A & B', text='新版 <test>')),
        dict(command='comment', path='/p[2]', props=dict(author='李', text='请复核')),
        dict(command='comment', path='p[0]', props=dict(author='Tom', text='another')),
    ]
    run('batch',doc,data=json.dumps(commands))
    root = xml(doc,'word/document.xml')
    assert root.find('.//{*}delText') is not None
    assert root.find('.//{*}ins//{*}t').text == '新版 <test>'
    ns = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
    comments = xml(doc,'word/comments.xml')
    ids = {c.get(ns+'id') for c in comments}
    assert len(ids) == 2 and '请复核' in ''.join(comments.itertext())
    for tag in ['commentRangeStart','commentRangeEnd','commentReference']:
        assert {x.get(ns+'id') for x in root.iter(ns+tag)} == ids
    run('edit',doc,'track','off')
    assert xml(doc,'word/settings.xml').find('{*}trackRevisions') is None
    if schema:
        run('validate',doc,'--schema')
        run('validate','real.pptx','--schema')
        bad = base/'invalid.docx'
        shutil.copyfile(doc,bad)
        mutate(bad,'word/document.xml',b'</w:body>',b'<w:unknown/></w:body>')
        assert 'ERROR' in run('validate',bad,'--schema',success=False)
    original = doc.read_bytes()
    bad_ops = [dict(command='set',path='/p[1]',props=dict(text='oops')),
               dict(command='remove',path='/p[900]')]
    run('batch',doc,'--commands',json.dumps(bad_ops),success=False)
    run('batch',doc,'--commands','[{"command":"set","path":"p[0]","props":{"text":"x","bold":true}}]',success=False)
    assert doc.read_bytes() == original

    book = base/'cache.xlsx'
    shutil.copyfile('formula.xlsx',book)
    sheet = 'xl/worksheets/sheet1.xml'
    mutate(book,sheet,b'<v></v>',b'<v>999</v>')
    script = base/'change.json'
    script.write_text('[{"command":"set","path":"/公式/A1","props":{"value":"8"}}]')
    run('batch',book,'--input',script)
    run('recalc',book)
    values = [v.text for v in xml(book,sheet).iterfind('.//{*}v')]
    assert values == ['8','16','32','40'], values
    assert xml(book,sheet).find('.//{*}f').text == 'A1*2'
    mutate(book,sheet,b'A1*2',b'B1*2')
    original = book.read_bytes()
    run('recalc',book,success=False)
    assert book.read_bytes() == original
    print('PASS Word review, JSON batch rollback, formula cache refresh and cycles, SDK checks:',schema)

    shutil.copyfile('real.docx',doc)
    shutil.copyfile('formula.xlsx',book)
    calls = [
        ('revise_paragraph', dict(file=str(doc),target='p[1]',author='Alice',text='New')),
        ('comment_paragraph', dict(file=str(doc),target='p[1]',author='Bob',text='Check')),
        ('batch_edit', dict(file=str(book),commands=json.dumps([
            dict(command='set',path='/公式/A1',props=dict(value=12))]))),
        ('recalculate_workbook', dict(file=str(book))),
    ]
    if schema:
        calls.append(('validate_schema',dict(file=str(doc))))
    requests = [
        ('initialize',dict(protocolVersion='2025-06-18',capabilities={},clientInfo=dict(name='review',version='1'))),
        ('notifications/initialized',{}),
        ('tools/list',{}),
    ]
    requests.extend(('tools/call',dict(name=name,arguments=args)) for name,args in calls)
    lines = [json.dumps(dict(jsonrpc='2.0', method=m, params=p, **({} if i==1 else dict(id=i))))
             for i,(m,p) in enumerate(requests)]
    raw = run('mcp',data='\n'.join(lines)+'\n')
    results = {x['id']:x['result'] for x in map(json.loads,raw.splitlines())}
    tools = {t['name'] for t in results[2]['tools']}
    for index,(name,_) in enumerate(calls,3):
        assert name in tools and not results[index].get('isError'), (name,results[index])
    assert xml(doc,'word/document.xml').find('.//{*}ins//{*}t').text == 'New'
    assert [v.text for v in xml(book,sheet).iterfind('.//{*}v')] == ['12','24','32','44']
    print('PASS live MCP review and calculation tools')
