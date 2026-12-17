"""Install the reviewed source changes on a clean copy of v20.2.0."""
import hashlib, json, shutil, sys
from pathlib import Path
root=Path(__file__).resolve().parent
target=Path(sys.argv[1]).resolve()
files=json.loads((root/'manifest.json').read_text())
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None
for name,item in files.items():
    src=root/'overlay'/name
    dst=target/name
    if not dst.resolve().is_relative_to(target) or not src.resolve().is_relative_to(root/'overlay'):
        raise SystemExit('Invalid path')
    if digest(src)!=item['after'] or digest(dst) not in [item['before'],item['after']]:
        raise SystemExit('Unexpected source state for '+name)
for name in files:
    dst=target/name
    dst.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(root/'overlay'/name,dst)
print('Verified and installed',len(files),'files')
