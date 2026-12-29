"""Feature probes for pinned documents. Never publish the rendered documents."""
from pathlib import Path
from html.parser import HTMLParser
from zipfile import ZipFile
from xml.etree import ElementTree as ET
import json, re, sys
from fetch import base, cache

class Body(HTMLParser):
    def __init__(self,raw):
        super().__init__()
        self.content=[]
        self.skip=0
        self.pictures=[]
        self.feed(raw)
        self.text=' '.join(''.join(self.content).split())
    def handle_starttag(self,tag,attrs):
        if tag in ('style','head','script','template'): self.skip+=1
        if tag=='img':
            url=dict(attrs).get('src','') or ''
            if url.startswith('data:image/'): self.pictures.append(url)
    def handle_endtag(self,tag):
        if tag in ('style','head','script','template'): self.skip=max(0,self.skip-1)
        if tag in ('p','td','tr','div','li','h1','h2','br'): self.content.append(' ')
    def handle_data(self,text):
        if not self.skip: self.content.append(text)

def source_literals(p):
    # Fixed source units: distinct literal text runs of >= 4 non-space
    # characters. Numeric cells and unreferenced shared strings are excluded.
    units=set()
    with ZipFile(p) as z:
        def xml(name):
            return ET.fromstring(z.read(name))
        def add(text):
            value=''.join((text or '').split())
            if len(value)>=4: units.add(value)
        if p.suffix=='.xlsx':
            sheets=xml('xl/workbook.xml').findall('.//{*}sheet')
            rels={e.get('Id'):e.get('Target') for e in xml('xl/_rels/workbook.xml.rels')}
            ss=xml('xl/sharedStrings.xml').findall('{*}si') if 'xl/sharedStrings.xml' in z.namelist() else []
            for sheet in sheets:
                if sheet.get('state','visible')!='visible':continue
                key=next(v for k,v in sheet.attrib.items() if k.endswith('}id'))
                target=rels[key]
                name=target.lstrip('/') if target.startswith('/') else 'xl/'+target
                for cell in xml(name).findall('.//{*}c'):
                    if cell.get('t')=='s':
                        v=cell.findtext('{*}v')
                        if v is not None: add(''.join(n.text or '' for n in ss[int(v)].iterfind('.//{*}t')))
                    elif cell.get('t')=='inlineStr': add(''.join(n.text or '' for n in cell.iterfind('.//{*}t')))
        else:
            for name in z.namelist():
                if not re.fullmatch(r'word/(document|header\d+|footer\d+|footnotes|endnotes)\.xml|ppt/slides/slide\d+\.xml',name):continue
                for t in xml(name).iterfind('.//{*}t'):add(t.text)
    return units

def probes(p,raw,body):
    t=body.text
    def has(*items):return all(v in t for v in items)
    name=p.stem
    if name=='57893-many-merges':
        return {'50000 two-column spans':raw.count('colspan="2"')+raw.count("colspan='2'")==50000}
    if name=='bug65649':
        return {'uppercase runs':bool(re.search(r'text-transform: *uppercase',raw))}
    if name=='AverageTaxRates':
        return {'bold style':bool(re.search(r'font-weight: *bold',raw)),
                'middle alignment':bool(re.search(r'vertical-align: *middle',raw))}
    if name=='WithMaster':
        return {'30 percent baseline':'vertical-align:30%' in raw or 'vertical-align: 30%' in raw}
    if name=='alterman_security':
        return {'underlined runs':bool(re.search(r'text-decoration: *underline',raw))}
    if name=='HeaderFooterUnicode':return {'unicode header and footer':has('€ euro symbol','Molière')}
    if name=='PageSpecificHeadFoot':return {'odd and even headers':has('Even Page','ODD Page Header')}
    if name in ('footnotes','table_footnotes'):return {'footnote text':has('snoska')}
    if name=='endnotes':return {'endnote text':has('XXX')}
    if name=='headerPic':return {'header image':bool(body.pictures)}
    if name=='shapes-with-text':return {'text box once':t.count('Floating text box')==1}
    if name=='deep-table-cell':return {'deep text':has('Nested level 1','Nested level 4999')}
    if name=='VariousPictures':
        return {'five inline images':len(body.pictures)==5}
    if name=='Formatting':return {'six dates':has('11/24/06','2006/11/24','2006-11-24','06/11/24','24/11/06','24-11-06'),'pounds':has('£10.52')}
    if name=='TwoSheetsOneHidden':return {'hidden tab omitted':has('Sheet2A1') and 'Sheet1A1' not in t}
    if name=='SimpleWithComments':return {'comment text':'first cell' in raw}
    if name=='50846-border_colours':return {'red border':bool(re.search('border-bottom:[^;<>]*#ff0000',raw,re.I))}
    if name=='123233_charts':return {'worksheet chart SVG':'<svg' in raw}
    if name in ('bar-chart','line-chart','pie-chart'):return {'chart SVG and categories':'<svg' in raw and has('1st Qtr','4th Qtr')}
    if name=='54542_cropped_bitmap':return {'six embedded images':raw.count('data:image/')>=6,'rotation':'rotate(' in raw}
    if name.startswith('aascu.'):return {'at least 15 embedded images':raw.count('data:image/')>=15}
    return {}

def audit(label):
    result={}
    for row in (base/'manifest.tsv').read_text().splitlines():
        name=row.split('\t')[1]
        path=cache/name
        raw=Path('dist',label,name+'.html').read_text()
        body=Body(raw)
        compact=''.join(body.text.split())
        source=source_literals(path)
        result[name]=dict(html=bool(raw.strip()),found=sum(v in compact for v in source),total=len(source),probes=probes(path,raw,body))
    return result

if __name__=='__main__':
    reports={label:audit(label) for label in sys.argv[1:]}
    for label,result in reports.items():
        print(label,'HTML',sum(v['html'] for v in result.values()))
        for suffix in ['docx','xlsx','pptx']:
            files=[v for n,v in result.items() if n.endswith(suffix)]
            print(suffix,sum(v['found'] for v in files),sum(v['total'] for v in files))
        checks=[(n,k,ok) for n,v in result.items() for k,ok in v['probes'].items()]
        print('probes',sum(ok for n,k,ok in checks),'/',len(checks),[k for n,k,ok in checks if not ok])
    Path('dist/field-audit.json').write_text(json.dumps(reports,indent=2)+'\n')
