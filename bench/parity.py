"""Compare text outputs for these specific fixture layouts, without timing."""
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

blood, office = sys.argv[1:]
fixtures = {
    'real.docx': ['真实文档测试', '这是正文,包含加粗、斜体和普通文本 & 实体。', '第二节', '列表项一', '列表项二'],
    'real.xlsx': ['名称\t数量\t单价', '苹果\t10\t3.5', '香蕉\t20\t2.25', '', '说明\t第二个工作表 & 实体'],
    'real.pptx': ['', '演示文稿标题', '副标题行', '', '第二页', '要点一', '要点二'],
    'notes.pptx': ['', '备注测试', '正文要点', '', '无备注页'],
    'bold.xlsx': ['粗体', '普通'],
    'formula.xlsx': ['10\t20', '32\t42'],
    'bench/deps.xlsx': ['21\t20\t10\t25\t42\t#DIV/0!\t#DIV/0!', '13\t12'],
    'bench/big.xlsx': None, 'bench/big.docx': None, 'bench/big.pptx': None,
}

def normalize(text, suffix, reference):
    lines = []
    for line in text.splitlines():
        if not line:
            continue
        if suffix == '.pptx' and re.fullmatch(r'=== /slide\[\d+\] ===|--- Slide \d+ ---', line):
            lines.append('')
            continue
        if suffix == '.xlsx' and reference and line.startswith('=== Sheet:'):
            if lines:
                lines.append('')
            continue
        if reference:
            line = re.sub(r'^\[/.+?\[\d+\]\] ', '', line)
            if suffix == '.xlsx':
                line = '\t'.join(re.sub(r'^[A-Z]+\d+=', '', v) for v in line.split('\t'))
        lines.append(line)
    return lines

failed = []
with tempfile.TemporaryDirectory() as tmp:
    for name, expected in fixtures.items():
        path = Path(tmp)/Path(name).name
        shutil.copyfile(name, path)
        data = subprocess.check_output([blood, 'read', path], text=True)
        try:
            oracle = subprocess.check_output([office, 'view', path, 'text'], text=True)
        finally:
            subprocess.run([office,'close',path], stdout=subprocess.DEVNULL, check=True)
        actual = normalize(data, path.suffix, False)
        if path.suffix == '.xlsx':
            actual = data.rstrip('\n').splitlines()
        other = normalize(oracle, path.suffix, True)
        if actual != other or (expected is not None and actual != expected):
            failed.append(name)
            print('FAIL', name, str(actual)[:180], str(other)[:180])
        else:
            print('PASS', name)
if failed:
    sys.exit(f'Mismatches: {failed}')
