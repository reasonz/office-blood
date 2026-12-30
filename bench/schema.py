"""Cross-check controls and single-fault OOXML fixtures with both CLIs."""
from pathlib import Path
from zipfile import ZipFile
from tempfile import TemporaryDirectory
import json, shutil, subprocess, sys

binary, reference = sys.argv[1:3]
results = {}
with TemporaryDirectory() as tmp:
    base = Path(tmp)
    tsv = base/'input.tsv'
    tsv.write_text('a\tb\n')
    excel = base/'source.xlsx'
    subprocess.run([binary,'create','xlsx',excel,tsv],check=True)
    def check(name, source, part='', old='', new=''):
        target = base/(name+Path(source).suffix)
        if part:
            with ZipFile(source) as original, ZipFile(target,'w') as dest:
                for n in original.namelist():
                    data = original.read(n)
                    if n == part:
                        assert old.encode() in data
                        data = data.replace(old.encode(),new.encode(),1)
                    dest.writestr(n,data)
        else:
            shutil.copy(source,target)
        native = subprocess.run([binary,'validate',target,'--schema'],capture_output=True,text=True,timeout=30)
        assert native.returncode in (0,3), native.stderr
        try:
            other = subprocess.run([reference,'validate',target,'--json'],capture_output=True,text=True,timeout=30)
            report = json.loads(other.stdout)
            verdict = report['success'] if report.get('success') or 'validation error' in other.stdout else None
        finally:
            subprocess.run([reference,'close',target],capture_output=True,timeout=30)
        results[name] = dict(expected_valid=not part,native_valid=native.returncode==0,officecli_valid=verdict)
        print(name,results[name],flush=True)
    d,p='real.docx','real.pptx'
    for f in [d,excel,p]:
        check('control-'+Path(f).suffix[1:],f)
    w='word/document.xml'
    check('short-rsid',d,w,'00FC693F','00FC')
    check('invalid-hex-rsid',d,w,'00FC693F','00FC693G')
    check('unknown-child',d,w,'</w:body>','<w:unknown/></w:body>')
    check('missing-style-value',d,w,'w:val="Heading1"','')
    check('duplicate-body',d,w,'</w:body>','</w:body><w:body/>')
    check('run-under-body',d,w,'<w:body>','<w:body><w:r/>')
    check('invalid-revision-date',d,w,'<w:p>', '<w:p><w:ins w:id="45" w:author="A" w:date="2023-02-29T10:15:00Z"/>')
    sheet='xl/worksheets/sheet1.xml'
    check('duplicate-cell',excel,sheet,'r="B1"','r="A1"')
    check('duplicate-row',excel,sheet,'</sheetData>','<row r="1"/></sheetData>')
    check('reversed-column-span',excel,sheet,'<sheetData>','<cols><col min="4" max="2"/></cols><sheetData>')
    check('invalid-merge',excel,sheet,'</sheetData>','</sheetData><mergeCells><mergeCell ref="C2:A1"/></mergeCells>')
    x='xl/workbook.xml'
    check('forbidden-sheet-character',excel,x,'name="Sheet1"','name="A/B"')
    check('long-sheet-name',excel,x,'name="Sheet1"','name="'+'A'*32+'"')
    check('no-visible-sheet',excel,x,'sheetId="1"','sheetId="1" state="hidden"')
    check('cell-column-limit',excel,'xl/worksheets/sheet1.xml','r="A1"','r="XFE1"')
    check('missing-sheet-name',excel,x,'name="Sheet1"','')
    check('invalid-sheet-id',excel,x,'sheetId="1"','sheetId="bad"')
    check('invalid-state',excel,x,'sheetId="1"','sheetId="1" state="bad"')
    check('unknown-workbook-child',excel,x,'</workbook>','<unknown/></workbook>')
    slide='ppt/slides/slide1.xml'
    check('duplicate-shape-id',p,slide,'id="2"','id="1"')
    check('missing-shape-id',p,slide,'id="1"','')
    check('missing-shape-name',p,slide,'name=""','')
    check('bad-slide-order',p,slide,'<p:cSld>','<p:timing/><p:cSld>')
    check('invalid-boolean',p,'ppt/presentation.xml','saveSubsetFonts="1"','saveSubsetFonts="maybe"')
Path('dist/schema-results.json').write_text(json.dumps(results,indent=2)+'\n')
