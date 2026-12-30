"""Compare first-page renders. Run from repository root after field/render.py.
Requires Pillow, NumPy, PyMuPDF, Playwright, Chrome and LibreOffice.
"""
import os,sys,subprocess,json,tempfile,shutil
from pathlib import Path
from io import BytesIO
from PIL import Image,ImageDraw
import numpy as np
import fitz
from playwright.sync_api import sync_playwright
from fetch import cache,base
out=Path('dist/visual17')
out.mkdir(exist_ok=True)
names=[l.split('\t')[1] for l in (base/'manifest.tsv').read_text().splitlines()[54:72]]
public=['report.docx','dashboard.xlsx','review.pptx']
sources=[cache/n for n in names]+[Path('bench/integration')/n for n in public]
if sys.argv[1]=='reference':
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([os.getenv('SOFFICE','soffice'),'-env:UserInstallation='+Path(tmp).as_uri(),'--headless','--convert-to','pdf','--outdir',out,*sources],check=True)
    sys.exit()
def measure(a,b):
    def raster(im):
        return np.asarray(im.resize((256,256),Image.Resampling.BOX),dtype=float)
    x,y=raster(a),raster(b)
    return round(float(np.abs(x-y).mean()),3)
def frame(im,size):
    canvas=Image.new('RGB',size,'white')
    canvas.paste(im,(0,0))
    return canvas
def capture(browser,label,src,binary):
    name=src.name
    html=Path('dist',label,name+'.html')
    if name in public:
        with tempfile.TemporaryDirectory() as temp:
            f=shutil.copy(src,temp)
            args=['view',f,'html'] if label=='officecli' else ['read',f,'-f','html']
            html.write_bytes(subprocess.check_output([binary,*args],timeout=45))
            if label=='officecli':subprocess.run([binary,'close',f],capture_output=True,timeout=30)
    if not html.stat().st_size:
        (out/(name+'.'+label+'.png')).unlink(missing_ok=True)
        print(label,name,'no HTML')
        return
    with fitz.open(out/(src.stem+'.pdf')) as doc:
        page=doc[0].get_pixmap(matrix=fitz.Matrix(4/3,4/3),alpha=False)
        ref=Image.frombytes('RGB',(page.width,page.height),page.samples)
        ref.save(out/(name+'.reference.png'))
    w,h=ref.size
    tab=browser.new_page(viewport={'width':max(1280,w+80),'height':max(h+100,1000)},java_script_enabled=False)
    tab.route('**/*',lambda r:r.abort())
    try:
        tab.set_content(html.read_text(),wait_until='load',timeout=30000)
        selector={'.docx':'.page' if label=='officecli' else 'body','.pptx':'.slide' if label=='officecli' else 'section','.xlsx':'.sheet-page' if label=='new17' else 'table'}[src.suffix]
        el=tab.locator(selector).first
        box=el.bounding_box(timeout=5000)
        assert box and box['width'] and box['height'],name
        # Slide canvases scale to the physical page. Other content retains CSS pixels.
        slide=src.suffix=='.pptx'
        clip=dict(x=max(0,box['x']),y=max(0,box['y']),width=box['width'] if slide else w,height=box['height'] if slide else h)
        image=Image.open(BytesIO(tab.screenshot(clip=clip))).convert('RGB')
        image=image.resize((w,h)) if slide else frame(image,(w,h))
        image.save(out/(name+'.'+label+'.png'))
        print(label,name,measure(ref,image),flush=True)
    finally:tab.close()
if sys.argv[1]=='report':
    labels=['reference','old16','new17','officecli']
    results={}
    for src in sources:
        if not all((out/(src.name+'.'+k+'.png')).exists() for k in labels):
            results[src.name]=None
            continue
        images=[Image.open(out/(src.name+'.'+label+'.png')).convert('RGB') for label in labels]
        results[src.name]={k:measure(images[0],im) for k,im in zip(labels[1:],images[1:])}
        board=Image.new('RGB',(1600,345),'#e6e9ee')
        for i,im in enumerate(images):
            im.thumbnail((392,310))
            board.paste(im,(400*i+(400-im.width)//2,28))
            ImageDraw.Draw(board).text((400*i+10,6),['LibreOffice','office-blood 0.1.6','office-blood 0.1.7','OfficeCLI'][i],fill='black')
        board.save(out/(src.name+'.png'))
    (out/'scores.json').write_text(json.dumps(results,indent=2)+'\n')
    for ext in ['docx','xlsx','pptx']:
        print(ext,np.mean([list(r.values()) for n,r in results.items() if r and n in names and n.endswith(ext)],axis=0))
else:
    with sync_playwright() as pw:
        b=pw.chromium.launch(channel='chrome',headless=True)
        print(b.version,flush=True)
        for src in sources:
            if len(sys.argv)>3 and src.name not in sys.argv[3:]:continue
            capture(b,sys.argv[1],src,sys.argv[2])
        b.close()
