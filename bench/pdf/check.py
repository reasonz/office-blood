"""Run against a built executable. Exercise both public interfaces."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

binary = str(Path(sys.argv[1]).resolve())
source = Path(__file__).with_name('example.pdf').resolve()

def cli(*args):
    return subprocess.check_output([binary, *args], text=True)

md = cli('read', source)
assert '# Quarterly report' in md and '| London | 125 |' in md
assert 'Appendix on the second page.' in md
with tempfile.TemporaryDirectory() as d:
    pdf = Path(d, 'file with spaces.PDF')
    out = Path(d, 'example.md')
    pdf.write_bytes(source.read_bytes())
    cli('read', pdf, '-f', 'markdown', '-o', out)
    assert out.read_text() == md
    assert subprocess.run([binary,'read',pdf,'-f','html'],capture_output=True).returncode
    pdf.write_bytes(b'%PDF-1.7\ntruncated')
    r = subprocess.run([binary,'read',pdf,'-o',out],capture_output=True)
    assert r.returncode and not r.stdout and out.read_text() == md

requests = [
    ('initialize', dict(protocolVersion='2025-06-18', capabilities={}, clientInfo=dict(name='check',version='1'))),
    ('notifications/initialized', {}),
    ('tools/list', {}),
]
for tool, fmt in [('read_document',None), ('read_document','text'), ('document_info',None), ('read_document','html')]:
    args = dict(file=str(source))
    if fmt:
        args['format'] = fmt
    requests.append(('tools/call', dict(name=tool, arguments=args)))
lines = [json.dumps(dict(jsonrpc='2.0', method=m, params=p, **({} if i==1 else dict(id=i)))) for i,(m,p) in enumerate(requests)]
data = subprocess.check_output([binary,'mcp'],input='\n'.join(lines)+'\n',text=True,timeout=20)
results = {x['id']:x['result'] for x in map(json.loads,data.splitlines())}
tools = {t['name']:t for t in results[2]['tools']}
assert 'PDF' in tools['read_document']['description']
def content(i):
    return results[i]['content'][0]['text']
assert content(3).strip() == md.strip()
assert content(4).strip() == cli('read',source,'-f','text').strip()
assert json.loads(content(5)) == json.loads(cli('info',source))
assert results[6]['isError']
print('PDF CLI and MCP passed')
