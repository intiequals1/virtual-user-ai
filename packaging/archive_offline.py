"""Archive only a clean, tested distribution. Preserve macOS/Linux executable bits."""
import argparse,hashlib,tarfile,zipfile,os
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('package',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
root=a.package.resolve();out=a.output.resolve()
if (root/'offline-data').exists(): raise ValueError('Refuse to distribute local user/test data')
if not (root/'offline-pack'/'bundle-manifest.json').is_file(): raise ValueError('Resource manifest missing')
out.parent.mkdir(parents=True,exist_ok=True)
if out.suffix=='.zip':
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        for f in sorted(root.rglob('*')):
            if f.is_file(): z.write(f,f.relative_to(root.parent))
else:
    with tarfile.open(out,'w:gz',compresslevel=3) as t: t.add(root,arcname=root.name)
h=hashlib.sha256()
with out.open('rb') as f:
    for block in iter(lambda:f.read(1024*1024),b''): h.update(block)
out.with_name(out.name+'.sha256').write_text(h.hexdigest()+'  '+out.name+'\n',encoding='utf-8')
print(f'{out.name} {out.stat().st_size} bytes SHA256 {h.hexdigest()}')
