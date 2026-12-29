"""Check direct Word formatting on the fixed fixture, including after edit."""
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import shutil
import subprocess
import sys

blood, office = sys.argv[1:]
with TemporaryDirectory() as tmp:
    src = Path('bench/styles.docx')
    doc = Path(tmp)/src.name
    shutil.copyfile(src, doc)
    try:
        reference = subprocess.check_output([office, 'view', doc, 'html'], text=True)
    finally:
        subprocess.run([office, 'close', doc], check=True)
    shutil.copyfile(src, doc)
    def render():
        return subprocess.check_output([blood, 'read', doc, '-f', 'html'], text=True)

    def check(page, title):
        for part in ('color:#A12456', 'font-size:13.5pt', 'text-decoration:underline line-through'):
            assert page.count(part) >= 2, part
        assert title in page and '表格' in page
        assert 'href="https://example.org/?a=1&amp;b=2"' in page
        assert 'href="javascript:' not in page and '纯文本' in page
        assert ('<b><i>' in page or ('font-weight:bold' in page and 'font-style:italic' in page))

    for page in (reference, render()):
        check(page, '重点 &amp; &lt;示例&gt;')
    subprocess.run([blood, 'edit', doc, 'set', 'p[0]', '修订 & <结果>'], check=True)
    check(render(), '修订 &amp; &lt;结果&gt;')
    with ZipFile(src) as old, ZipFile(doc) as new:
        assert new.testzip() is None
        assert sorted(old.namelist()) == sorted(new.namelist())
        for part in old.namelist():
            expected = old.read(part)
            if part == 'word/document.xml':
                expected = expected.replace('<w:t>重点 &amp; &lt;示例&gt;</w:t>'.encode(),
                    '<w:t xml:space="preserve">修订 &amp; &lt;结果&gt;</w:t>'.encode())
            assert new.read(part) == expected, part
    print('PASS Word HTML and single-node edit')
