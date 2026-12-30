"""Offline Chrome comparison of every reference page. See bench/field/README.md."""
from pathlib import Path
from io import BytesIO
import base64,json,sys,math,os,subprocess,tempfile
from PIL import Image,ImageDraw
import numpy as np
import fitz
from playwright.sync_api import sync_playwright
from fetch import base,cache
out=Path('dist/visual18')
out.mkdir(exist_ok=True)
names=['form_footnotes.docx','copy-slide-demo.pptx']+[s.split('\t')[1] for s in (base/'manifest.tsv').read_text().splitlines()[72:98]]
labels=['reference','prev17','new18','officecli']
def files(n,k):return sorted(out.glob(n+'.'+k+'.*.png'))
def path(n,k,i):return out/f'{n}.{k}.{i:04d}.png'
def capture(b,n,k):
    for file in files(n,k):file.unlink()
    with fitz.open(out/(Path(n).stem+'.pdf')) as pdf:
        w,h=[math.ceil(d*4/3) for d in (pdf[0].rect.width,pdf[0].rect.height)]
        if k=='reference':
            for i,page in enumerate(pdf):page.get_pixmap(matrix=fitz.Matrix(4/3,4/3)).save(path(n,k,i))
            return
    html=Path('dist',k,n+'.html').read_text()
    if not html.strip():return
    p=b.new_page(viewport=dict(width=max(1280,w+80),height=max(1000,h+100)))
    p.route('**/*',lambda r:r.abort())
    try:
        p.set_content(html,wait_until='load',timeout=30000)
        p.evaluate('document.fonts.ready')
        slide=n.endswith('.pptx')
        book=n.endswith('.xlsx')
        if k=='new18' and n.endswith('.docx'):
            p.wait_for_selector('body[data-pages]',timeout=30000)
        if k=='officecli':p.wait_for_timeout(800)
        if slide:selector='.slide' if k=='officecli' else 'section'
        elif book:
            selector='.sheet-content' if k=='officecli' else '.sheet-page'
            if k=='officecli':
                p.add_style_tag(content='.sheet-content{display:block!important;position:relative!important;visibility:visible!important;opacity:1!important;height:auto!important}.sheet-slider,.table-wrapper{height:auto!important;overflow:visible!important}')
        else:selector={'new18':'.word-page','prev17':'body','officecli':'.page'}[k]
        boxes=p.locator(selector).evaluate_all('els=>els.map(e=>e.getBoundingClientRect().toJSON())')
        cdp=p.context.new_cdp_session(p)
        index=0
        for idx,box in enumerate(boxes):
            if slide and k=='officecli':
                element=p.locator(selector).nth(idx)
                element.evaluate("e=>e.scrollIntoView({behavior:'instant',block:'center'})")
                p.wait_for_timeout(250)
                image=Image.open(BytesIO(element.screenshot(animations='disabled'))).convert('RGB')
                image.resize((w,h)).save(path(n,k,index))
                index+=1
                continue
            if box['width']<1 or box['height']<1:continue
            strips=max(1,math.ceil((box['height']-2)/h)) if book or (not slide and k=='prev17') else 1
            for j in range(strips):
                width=box['width'] if slide else min(w,box['width'])
                height=box['height'] if slide else min(h,box['height']-h*j)
                clip=dict(x=max(box['x'],0),y=max(box['y']+j*h,0),width=width,height=height)
                img=Image.open(BytesIO(base64.b64decode(cdp.send('Page.captureScreenshot',dict(format='png',clip=dict(**clip,scale=1),captureBeyondViewport=True))['data']))).convert('RGB')
                frame=Image.new('RGB',(w,h),'white')
                frame.paste(img.resize((w,h)) if slide else img,(0,0))
                frame.save(path(n,k,index))
                index+=1
        assert index,n
    finally:p.close()
def report():
    scores={}
    for n in names:
        counts={k:len(files(n,k)) for k in labels}
        assert counts['reference']
        rows=[]
        for i in range(max(counts.values())):
            raster={}
            for k in labels:
                f=path(n,k,i)
                if f.exists():
                    with Image.open(f) as im:raster[k]=np.asarray(im.convert('RGB').resize((256,256),Image.Resampling.BOX),dtype=float)
            rows.append({k:round(float(np.abs(raster[k]-raster['reference']).mean()),3) if k in raster and 'reference' in raster else None for k in labels[1:]})
        scores[n]=dict(counts=counts,pages=rows)
    (out/'scores.json').write_text(json.dumps(scores,indent=2)+'\n')
    for ext in ['docx','pptx','xlsx']:
        group=[item for name,item in scores.items() if name.endswith(ext)]
        print(ext, {k:sum(s['counts'][k] for s in group) for k in labels})
        paired=[r for s in group for r in s['pages'] if None not in r.values()]
        print('common',len(paired),np.mean([list(r.values()) for r in paired],axis=0))
        for k in labels[1:]:
            print(k,'missing',sum(max(0,s['counts']['reference']-s['counts'][k]) for s in group),'extra',sum(max(0,s['counts'][k]-s['counts']['reference']) for s in group))
    return scores
if __name__=='__main__':
    k=sys.argv[1]
    if k=='report':report()
    elif k=='export':
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run([os.getenv('SOFFICE','soffice'),'-env:UserInstallation='+Path(tmp).as_uri(),'--headless','--convert-to','pdf','--outdir',out,*[cache/n for n in names]],check=True)
    else:
        assert k in labels
        with sync_playwright() as pw:
            b=pw.chromium.launch(channel='chrome',headless=True)
            print(b.version)
            for n in sys.argv[2:] or names:
                capture(b,n,k)
                print(k,n,len(files(n,k)),flush=True)
            b.close()
