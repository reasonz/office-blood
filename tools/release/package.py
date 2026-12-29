"""Package the executable built by the current native runner and verify its contents."""
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import zipfile

platform, binary, destination = sys.argv[1:]
assert platform in ('macos-arm64','linux-x64','windows-x64')
version = re.search(r'version: "([^"]+)"', Path('package.blood').read_text())[1]
if os.getenv('GITHUB_REF_TYPE') == 'tag':
    assert os.environ['GITHUB_REF_NAME'] == 'v' + version
name = 'office-blood-' + version + '-' + platform
out = Path(destination)
folder = out / name
folder.mkdir(exist_ok=True, parents=True)
windows = platform.startswith('windows')
exe = folder / ('office-blood.exe' if windows else 'office-blood')
shutil.copy2(binary, exe)
exe.chmod(0o755)
for path in ['LICENSE','README.md','README.zh-CN.md','tools/openxml/LICENSE',
             'vendor/pdfblood/LICENSE','vendor/pdfblood/THIRD_PARTY.md','skills/office-blood/SKILL.md']:
    target = folder / path
    target.parent.mkdir(exist_ok=True, parents=True)
    shutil.copy2(path,target)

assert subprocess.check_output([str(exe.resolve()),'--version'], text=True).strip() == 'office-blood ' + version
subprocess.run([str(exe.resolve()),'validate','real.docx','--schema'],check=True)
assert b'Quarterly report' in subprocess.check_output([str(exe.resolve()),'read','bench/pdf/example.pdf'])
assert subprocess.check_output([str(exe.resolve()),'comments','real.docx']).strip() == b'[]'
archive = out / (name + ('.zip' if windows else '.tar.gz'))
if windows:
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(folder.rglob('*')):
            if f.is_file(): z.write(f,f.relative_to(out).as_posix())
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        assert z.read(name+'/'+exe.name) == exe.read_bytes()
else:
    with tarfile.open(archive,'w:gz',format=tarfile.PAX_FORMAT) as z:
        z.add(folder,arcname=name)
    with tarfile.open(archive) as z:
        assert z.extractfile(name+'/'+exe.name).read() == exe.read_bytes()
print(hashlib.sha256(archive.read_bytes()).hexdigest(), archive.name)
