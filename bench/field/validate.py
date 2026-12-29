"""Compare schema verdicts. Agreement is not a correctness oracle."""
import json, shutil, subprocess, sys, tempfile
from pathlib import Path
from fetch import base, cache, fetch

binary, ref = sys.argv[1:]
results = {}
for entry in (base/'manifest.tsv').read_text().splitlines():
    fetch(entry)
    name = entry.split('\t')[1]
    with tempfile.TemporaryDirectory() as folder:
        path = Path(shutil.copy(cache/name,folder))
        verdict = {'native':None,'officecli':None}
        try:
            a = subprocess.run([binary,'validate',path,'--schema'],capture_output=True,timeout=45)
            if a.returncode==0: verdict['native']=True
            elif a.returncode==3 and a.stdout.startswith(b'ERROR'): verdict['native']=False
            b = subprocess.run([ref,'validate',path,'--json'],capture_output=True,timeout=45)
            result = json.loads(b.stdout)
            if result.get('success'): verdict['officecli']=True
            elif b'validation error' in b.stdout: verdict['officecli']=False
        except (subprocess.TimeoutExpired,ValueError):
            pass
        finally:
            subprocess.run([ref,'close',path],capture_output=True,timeout=30)
        results[name]=verdict
        print(name,verdict,flush=True)
Path('dist/schema-field.json').write_text(json.dumps(results,indent=2)+'\n')
