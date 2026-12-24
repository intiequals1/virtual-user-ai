"""Exercise the actual frozen entry point with synthetic local data; no external service."""
from __future__ import annotations
import argparse, ctypes, errno, json, os, platform, queue, re, shutil, socket, subprocess, threading, time, urllib.error, urllib.request
from pathlib import Path


class ArgCompare(ctypes.Structure):
    _fields_=[('arg',ctypes.c_uint),('op',ctypes.c_int),('datum_a',ctypes.c_uint64),('datum_b',ctypes.c_uint64)]


def deny_outbound_linux():
    """Test-only seccomp: block outgoing connect and IPv4/v6 datagram/raw sockets.
    Listen/accept on the app's local HTTP socket remains available to the test client.
    Not an application security claim or production firewall.
    """
    lib=ctypes.CDLL('libseccomp.so.2',use_errno=True)
    lib.seccomp_init.argtypes=[ctypes.c_uint32];lib.seccomp_init.restype=ctypes.c_void_p
    lib.seccomp_syscall_resolve_name.argtypes=[ctypes.c_char_p];lib.seccomp_syscall_resolve_name.restype=ctypes.c_int
    lib.seccomp_rule_add_array.argtypes=[ctypes.c_void_p,ctypes.c_uint32,ctypes.c_int,ctypes.c_uint,ctypes.POINTER(ArgCompare)]
    lib.seccomp_load.argtypes=[ctypes.c_void_p];lib.seccomp_release.argtypes=[ctypes.c_void_p]
    ctx=lib.seccomp_init(0x7fff0000); rule=0x00050000 | errno.ENETUNREACH
    if not ctx: raise RuntimeError('seccomp init failed')
    try:
        if lib.seccomp_rule_add_array(ctx,rule,lib.seccomp_syscall_resolve_name(b'connect'),0,None)!=0: raise RuntimeError('connect rule failed')
        for family in (socket.AF_INET,socket.AF_INET6):
            for kind in (socket.SOCK_DGRAM,socket.SOCK_RAW):
                conditions=(ArgCompare*2)(ArgCompare(0,4,int(family),0),ArgCompare(1,7,0xf,int(kind)))
                if lib.seccomp_rule_add_array(ctx,rule,lib.seccomp_syscall_resolve_name(b'socket'),2,conditions)!=0: raise RuntimeError('socket rule failed')
        if lib.seccomp_load(ctx)!=0: raise RuntimeError('seccomp load failed')
    finally: lib.seccomp_release(ctx)
    # Positive control: an attempted local TCP connect and UDP creation are
    # denied by policy (never contacts an external address).
    for kind in (socket.SOCK_STREAM,socket.SOCK_DGRAM):
        try:
            with socket.socket(socket.AF_INET,kind) as s:
                if kind==socket.SOCK_STREAM: s.connect(('127.0.0.1',9))
        except OSError as e:
            if e.errno!=errno.ENETUNREACH: raise RuntimeError(f'unexpected seccomp probe {e.errno}') from e
        else: raise RuntimeError('network filter positive control failed')


def exe_path(root):
    if platform.system()=='Darwin': return root/'VirtualUserAI.app'/'Contents'/'MacOS'/'VirtualUserAI'
    return root/('VirtualUserAI.exe' if os.name=='nt' else 'VirtualUserAI')


def pdf_fixture(path):
    stream=b'BT /F1 14 Tf 50 700 Td (PDF-Testbeleg 721 Euro) Tj ET'
    objs=[b'<< /Type /Catalog /Pages 2 0 R >>',b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>',b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>',b'<< /Length '+str(len(stream)).encode()+b' >>\nstream\n'+stream+b'\nendstream']
    out=b'%PDF-1.4\n'; offsets=[0]
    for i,o in enumerate(objs,1): offsets.append(len(out));out+=f'{i} 0 obj\n'.encode()+o+b'\nendobj\n'
    xref=len(out);out+=b'xref\n0 6\n0000000000 65535 f \n'+b''.join(f'{v:010d} 00000 n \n'.encode() for v in offsets[1:]);out+=f'trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n'.encode();path.write_bytes(out)


def test(root, blocknet):
    data=root/'offline-data'
    if data.exists(): raise ValueError('Refuse to test a package with existing user data')
    exe=exe_path(root); env=dict(os.environ);env['PATH']=str(root/'no-system-python-path')
    for name in tuple(env):
        if 'PROXY' in name.upper(): env.pop(name,None)
    kwargs={'env':env,'cwd':root.parent}
    if blocknet: kwargs['preexec_fn']=deny_outbound_linux
    process=None
    try:
        subprocess.run([str(exe),'--check'],check=True,capture_output=True,timeout=60,**kwargs)
        status=json.loads((data/'logs'/'check.json').read_text(encoding='utf-8'))
        assert status['frozen'] and status['bundled_pack_verified'] is True and status['pdf_supported'] and status['local_runtime_found'] and not status['missing'],status['missing']
        assert status['settings']['mode']=='local'
        (data/'knowledge'/'Vega.txt').write_text('Testrechnung: Die offene Rechnung beträgt exakt 450 Euro. Projekt Vega hat die Freigabe offen.',encoding='utf-8')
        pdf_fixture(data/'knowledge'/'Beleg.pdf')
        process=subprocess.Popen([str(exe),'--no-browser'],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace',**kwargs)
        lines=queue.Queue()
        def output():
            for line in process.stdout: lines.put(line)
            lines.put(None)
        threading.Thread(target=output,daemon=True).start()
        url=None; deadline=time.monotonic()+60
        while time.monotonic()<deadline:
            line=lines.get(timeout=max(1,deadline-time.monotonic()))
            if line is None: raise RuntimeError('native launcher exited')
            m=re.search(r'http://127\.0\.0\.1:(\d+)/\?session=([0-9a-f]{64})',line)
            if m: url=m.group(0);break
        assert url,'loopback URL not returned'
        base,token=url.split('/?session='); client=urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with client.open(url,timeout=10) as r: assert b'Offline-Wizard' in r.read()
        def post(path,payload):
            req=urllib.request.Request(base+path,json.dumps(payload).encode(),{'Content-Type':'application/json','X-Session-Token':token,'Origin':base})
            with client.open(req,timeout=210) as r: return json.load(r)
        for command in ['/set temperature 0','/set threads 2','/set max_tokens 512','/set context 4096']:
            assert post('/api/chat',{'message':command})['mode']=='system'
        a=post('/api/chat',{'message':'Wie hoch ist der Betrag der offenen Testrechnung?'})
        assert a['mode']=='local' and re.search(r'450\s*(Euro|€)',a['answer'],re.I) and '[Q1]' in a['answer'], a
        assert not any(x in a['answer'] for x in ('Loading model','available commands','[Start thinking]','"references"')), a['answer']
        print('Actual local inference:',a['answer'],flush=True)
        a=post('/api/chat',{'message':'Astronomie?'})
        assert not a['sources'] and a['mode']=='extract',a
        a=post('/api/chat',{'message':'Was ist der Status für Projekt Orion?'})
        assert a['mode']=='insufficient' and 'Projekt Orion' in a['answer'] and 'Freigabe' not in a['answer'],a
        print('Near-match negative case:',a['answer'],flush=True)
        post('/api/chat',{'message':'/set mode extract'})
        a=post('/api/chat',{'message':'PDF-Testbeleg?'})
        assert any('721 Euro' in r['excerpt'] and r['file']=='Beleg.pdf' for r in a['sources']),a
        assert post('/api/stop',{})['stopped']; process.wait(timeout=15);assert process.returncode==0
        process=None
        subprocess.run([str(exe),'--check'],check=True,capture_output=True,timeout=60,**kwargs)
        saved=json.loads((data/'logs'/'check.json').read_text(encoding='utf-8'))
        assert saved['settings']['mode']=='extract' and saved['settings']['temperature']==0 and saved['documents']==2
        assert not list((data/'temporary').glob('*.txt'))
        assert '450 Euro' not in (data/'logs'/'setup.jsonl').read_text(encoding='utf-8')
        print('PASS: native launch, bundle hashes, no PATH Python, loopback HTTP, actual Qwen source answer, negative cases, PDF, persisted settings, stop; Linux test network filter=' + str(blocknet),flush=True)
    finally:
        if process is not None and process.poll() is None: process.terminate();process.wait(timeout=10)
        # Only the test's own data directory, which was absent at entry.
        if data.exists(): shutil.rmtree(data)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('package',type=Path);p.add_argument('--block-network',action='store_true');a=p.parse_args()
    test(a.package.resolve(),a.block_network)
