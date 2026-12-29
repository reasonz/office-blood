"""Run the selected CLI on fresh copies of pinned fixtures, without opening HTML."""
import subprocess,sys,shutil,tempfile
from pathlib import Path
from fetch import cache,base,fetch
binary,label=sys.argv[1:]
output=Path('dist')/label
output.mkdir(exist_ok=True)
for line in (base/'manifest.tsv').read_text().splitlines():
    name=line.split('\t')[1]
    fetch(line)
    with tempfile.TemporaryDirectory() as temp:
        p=Path(shutil.copy(cache/name,temp))
        try:
            for fmt in ('text','html'):
                path=output/(name+'.'+fmt)
                args=['view',p,fmt] if label=='officecli' else ['read',p,'-f',fmt]
                try:
                    result=subprocess.run([binary,*args],capture_output=True,timeout=45)
                    if result.returncode:
                        print('FAIL',name,fmt,result.returncode,flush=True)
                        path.write_bytes(b'')
                    else:
                        if not result.stdout.strip(): print('EMPTY',name,fmt,flush=True)
                        path.write_bytes(result.stdout)
                except subprocess.TimeoutExpired:
                    print('TIMEOUT',name,fmt,flush=True)
                    path.write_bytes(b'')
        finally:
            if label=='officecli':
                subprocess.run([binary,'close',p],capture_output=True,timeout=30)
