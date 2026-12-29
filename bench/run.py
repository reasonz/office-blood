"""From project root run python3 bench/run.py BLOOD_BINARY OFFICECLI [rounds]."""
import hashlib, json, os, platform, shutil, subprocess, sys, tempfile, time
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as ET

bins = list(map(os.path.abspath, sys.argv[1:3]))
n = int(sys.argv[3]) if len(sys.argv)>3 else 20
env = dict(os.environ, OFFICECLI_RESIDENT_FLUSH='each')
def digest(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

print(json.dumps(dict(platform=platform.platform(), version=subprocess.check_output(
    [bins[1],'--version'],text=True).strip(), binaries=[(os.stat(b).st_size,digest(b)) for b in bins])))
with tempfile.TemporaryDirectory() as tmp:
    for case in ['real.docx','bench/big.docx','bench/big.xlsx','bench/big.pptx','html','edit']:
        src = Path('real.docx' if case in ['html','edit'] else case)
        for i in range(n+1):
            for j in [i%2,1-i%2]:
                p = str(Path(tmp)/f'{src.stem}-{j}{src.suffix}')
                if i==0: shutil.copyfile(src,p)
                value = f"BASELINE{i:03}"
                if case=='edit':
                    args = [['edit',p,'set','p[0]',value],['set',p,'/body/p[1]','--prop','text='+value]]
                else:
                    fmt = 'html' if case=='html' else 'text'
                    args = [['read',p,'-f','tsv' if src.suffix=='.xlsx' else fmt],['view',p,fmt]]
                with tempfile.TemporaryFile() as out:
                    start = time.perf_counter_ns()
                    subprocess.run([bins[j],*args[j]],stdout=out,check=True,env=env)
                    ms = (time.perf_counter_ns()-start)/1e6
                    out.seek(0)
                    data = out.read()
                if case=='edit':
                    with ZipFile(p) as z:
                        assert z.testzip() is None
                        root = ET.fromstring(z.read('word/document.xml'))
                        data = '\n'.join(''.join(t.text or '' for t in para.iterfind('.//{*}t')) for para in root.findall('.//{*}p')).encode()
                        assert data.startswith(value.encode()+b'\n'),data
                assert data.strip()
                print(json.dumps([case,i,j,ms,len(data),hashlib.sha256(data).hexdigest(),digest(src)]),flush=True)
                if i==0:
                    Path(f'bench/{Path(case).name}-{j}.out').write_bytes(data)
        subprocess.run([bins[1],'close',str(Path(tmp)/f'{src.stem}-1{src.suffix}')],check=True,stdout=subprocess.DEVNULL)
