"""Download pinned Apache POI test documents. Keep external files outside Git."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import subprocess,hashlib
base=Path(__file__).parent
rev='03550aa15dccae910fde11a45585cf3112892c58'
cache=Path('dist/field')
def fetch(row):
    group,name,size,oid=row.split('\t')
    path=cache/name
    def valid():
        return path.exists() and path.stat().st_size==int(size) and hashlib.sha1(b'blob '+size.encode()+b'\0'+path.read_bytes()).hexdigest()==oid
    if not valid():
        url=f'https://raw.githubusercontent.com/apache/poi/{rev}/test-data/{group}/{name}'
        subprocess.run(['curl','-fsSL','--retry','2','--max-time','75','--output',path,url],check=True)
        if not valid(): raise ValueError(name)
    print('verified',name,flush=True)
if __name__=='__main__':
    cache.mkdir(parents=True,exist_ok=True)
    with ThreadPoolExecutor(5) as pool:
        list(pool.map(fetch,(base/'manifest.tsv').read_text().splitlines()))
