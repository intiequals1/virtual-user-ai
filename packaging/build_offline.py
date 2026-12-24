"""Build-machine-only downloader and native package builder; target never downloads."""
from __future__ import annotations
import argparse, hashlib, importlib.metadata, json, os, platform, shutil, subprocess, sys, tarfile, urllib.request, zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
TAG = 'b9717'
MODEL = 'Qwen3-0.6B-Q4_K_M.gguf'
REV = '8e42d41f70cb6c571f58c3f31bd9287b372d97cc'
HF = f'https://huggingface.co/Qwen/Qwen3-0.6B-GGUF/resolve/{REV}'
MODEL_DIGEST = 'b0638f08417a2d3c8652760462eb5407c6e30173cf9608ad0820757a281eea0e'
RUNTIMES = {
 'windows-x86_64': ('win-cpu-x64.zip', '03c93e6a2df6f2345c94ef503d83dc5a5384b05c11d0a0364a8c88fdc19a7d15'),
 'windows-arm64': ('win-cpu-arm64.zip', 'fedc420a5f6eae8335df9890b55bbcc6be44a76366afd3fbd9165169062f2414'),
 'darwin-arm64': ('macos-arm64.tar.gz', '69da43b3221ffc06050a6a260b13ff345dafc53cc68ce1b59188cf5bfbf770b5'),
 'darwin-x86_64': ('macos-x64.tar.gz', 'e94f4d8f7868e9ff0ad33cbc8356ff7e823a427dd1cf0c70284720b59267f0c5'),
 'linux-x86_64': ('ubuntu-x64.tar.gz', 'b9fe11241810009d0345cbe77efab17a87c46f7efd2fd9f25c56c678bb31bd47'),
 'linux-arm64': ('ubuntu-arm64.tar.gz', '2954b367d62c106282be637750c9658f65fe578a8c6e4b3d40813041c55699b0'),
}


def key():
    m = platform.machine().lower()
    return platform.system().lower() + '-' + {'amd64':'x86_64','x64':'x86_64','aarch64':'arm64'}.get(m,m)


def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''): h.update(block)
    return h.hexdigest()


def download(url, dest, expected=None):
    if dest.exists() and expected and digest(dest)==expected:
        return
    temp=dest.with_suffix(dest.suffix+'.part')
    try:
        with urllib.request.urlopen(url,timeout=120) as source, temp.open('wb') as out:
            shutil.copyfileobj(source,out,1024*1024)
        if expected and digest(temp)!=expected: raise ValueError(f'SHA256 mismatch: {dest.name}')
        temp.replace(dest)
    finally: temp.unlink(missing_ok=True)


def copy_runtime(archive, target, cli_name):
    # Flatten only files required by the local CLI. Handle pinned tar library
    # aliases by reading their targets, not by installing filesystem symlinks.
    def wanted(name):
        s=name.lower()
        return name==cli_name or s.endswith(('.dll','.dylib','.so')) or '.so.' in s or s.startswith(('license','notice'))
    copied=set()
    def put(name, stream):
        path=PurePosixPath(name)
        if path.is_absolute() or '..' in path.parts or '\\' in name: raise ValueError('Unsafe archive path')
        base=path.name
        if not wanted(base): return
        if base in copied: raise ValueError(f'Duplicate runtime path: {base}')
        with stream as src, (target/base).open('wb') as dst: shutil.copyfileobj(src,dst)
        (target/base).chmod(0o755 if base==cli_name else 0o644)
        copied.add(base)
    if archive.suffix=='.zip':
        with zipfile.ZipFile(archive) as z:
            for m in z.infolist():
                if not m.is_dir() and wanted(PurePosixPath(m.filename).name): put(m.filename,z.open(m))
    else:
        with tarfile.open(archive) as t:
            for m in t.getmembers():
                if (m.isfile() or m.issym() or m.islnk()) and wanted(PurePosixPath(m.name).name):
                    put(m.name,t.extractfile(m))
    if cli_name not in copied:
        raise ValueError('Runtime executable missing')
    if not any(n.lower().startswith('license') for n in copied):
        # The official b9717 Windows ZIP has no LICENSE entry. Include the
        # exact upstream release MIT text, verified against the Linux archive.
        license_file = ROOT / 'packaging' / 'licenses' / 'llama.cpp-b9717-MIT.txt'
        # Windows checkouts may use CRLF. Normalize only line endings, then
        # verify exact canonical upstream bytes and write those bytes.
        license_bytes = license_file.read_bytes().replace(b'\r\n', b'\n')
        if hashlib.sha256(license_bytes).hexdigest() != '94f29bbed6a22c35b992c5c6ebf0e7c92f13b836b90f36f461c9cf2f0f1d010d':
            raise ValueError('Pinned upstream runtime licence mismatch')
        (target / 'LICENSE').write_bytes(license_bytes)


def licence_copies(target):
    target.mkdir()
    for name in ('pyinstaller','pypdf','altgraph','packaging','pyinstaller-hooks-contrib','setuptools','pefile','pywin32-ctypes'):
        try: d=importlib.metadata.distribution(name)
        except importlib.metadata.PackageNotFoundError: continue
        for f in d.files or []:
            if 'license' in f.name.lower() or 'copying' in f.name.lower() or 'notice' in f.name.lower():
                p=Path(d.locate_file(f))
                if p.is_file():
                    dest=target/name/str(f).replace('/','_').replace('\\','_')
                    dest.parent.mkdir(exist_ok=True,parents=True); shutil.copyfile(p,dest)
    for candidate in (Path(sys.base_prefix)/'LICENSE.txt',Path(sys.base_prefix)/'LICENSE',Path(sys.base_prefix)/'lib'/f'python{sys.version_info.major}.{sys.version_info.minor}'/'LICENSE.txt'):
        if candidate.is_file(): shutil.copyfile(candidate,target/'Python-LICENSE.txt');break


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--cache',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True)
    args=ap.parse_args(); cache=args.cache.resolve(); out=args.out.resolve(); cache.mkdir(parents=True,exist_ok=True)
    if out.exists(): raise ValueError('Output directory must not already exist')
    out.mkdir(parents=True)
    k=key(); asset, sha=RUNTIMES[k]; filename=f'llama-{TAG}-bin-{asset}'
    archive=cache/filename; model=cache/MODEL
    download(f'https://github.com/ggml-org/llama.cpp/releases/download/{TAG}/{filename}',archive,sha)
    download(f'{HF}/{MODEL}',model,MODEL_DIGEST)
    cmd=[sys.executable,'-m','PyInstaller','--noconfirm','--clean','--onedir','--name','VirtualUserAI',
         '--distpath',str(out/'dist'),'--workpath',str(out/'work'),'--specpath',str(out/'work'),
         '--add-data',f'{ROOT / "offline/chat.html"}:.', '--collect-data','pypdf']
    if k.startswith('darwin-'): cmd+=['--windowed','--osx-bundle-identifier','at.dangulea.virtualuserai']
    cmd += [str(ROOT/'offline/install.py')]
    subprocess.run(cmd,check=True)
    release=out/'VirtualUserAI'; dist=out/'dist'
    if k.startswith('darwin-'):
        release.mkdir(); shutil.move(str(dist/'VirtualUserAI.app'),release/'VirtualUserAI.app')
    else:
        shutil.move(str(dist/'VirtualUserAI'),release)
    pack=release/'offline-pack'; runtime=pack/k/'llama'; runtime.mkdir(parents=True)
    models=pack/'models'; models.mkdir(); shutil.copyfile(model,models/MODEL)
    cli_name='llama-cli.exe' if k.startswith('windows-') else 'llama-cli'
    copy_runtime(archive,runtime,cli_name)
    records=[]
    for p in sorted([*(runtime.iterdir()),models/MODEL]):
        records.append({'path':p.relative_to(pack).as_posix(),'size':p.stat().st_size,'sha256':digest(p)})
    manifest={'platform':k,'model':MODEL,'model_revision':REV,'model_sha256':MODEL_DIGEST,'llama_version':TAG,'runtime_archive_sha256':sha,'files':records}
    (pack/'bundle-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
    licence_copies(release/'licenses')
    shutil.copyfile(ROOT/'LICENSE',release/'licenses'/'VirtualUserAI-MIT.txt')
    (release/'licenses'/'build-dependencies.txt').write_text(subprocess.check_output([sys.executable,'-m','pip','freeze'],text=True),encoding='utf-8')
    for name in ('Qwen3-model-card.md','Qwen3-Apache-2.0.txt'):
        shutil.copyfile(ROOT/'packaging'/'licenses'/name,release/'licenses'/name)
    shutil.copyfile(ROOT/'docs'/'offline-wizard.md',release/'OFFLINE-WIZARD.md')
    (release/'START-HIER.txt').write_text('Virtual User AI – Offline-Testpaket\n\nOrdner vollständig entpacken und schreibbar halten.\nWindows: VirtualUserAI.exe doppelklicken. macOS: VirtualUserAI.app öffnen. Linux: VirtualUserAI ausführen.\nKeine Installation, keine Ziel-PC-Downloads; vor dem Offline-Test Netzwerk deaktivieren. Systembrowser zeigt den lokalen Chat (127.0.0.1).\nDie Wissensbasis entsteht unter offline-data/knowledge, Konfiguration und Prüfprotokolle unter offline-data.\nMitgeliefertes Qwen3-0.6B-Testmodell ist klein und keine Garantie korrekter Antworten. Andere geprüfte GGUF-Dateien können ergänzt werden.\nProjektcode, Modell, Laufzeit und Abhängigkeiten siehe OFFLINE-WIZARD.md und licenses. Plattform-/CPU-Kompatibilität und gegebenenfalls Gatekeeper/SmartScreen beachten; kein Signatur-/Notarisierungsversprechen.\n',encoding='utf-8')
    print(release,flush=True)

if __name__=='__main__': main()
