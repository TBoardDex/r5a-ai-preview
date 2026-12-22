"""Package the checked-out tracked sources, verified assets and ARM64 libraries."""
from pathlib import Path
import hashlib,tarfile,io,subprocess,sys,gzip
root=Path(__file__).resolve().parent
out=root.parent/'r5a-releases'
out.mkdir(exist_ok=True)
version=(root/'VERSION').read_text().strip()
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def named(f):return {k:root/k for k in f}
tracked=subprocess.check_output(['git','-C',str(root),'ls-files','-z']).decode().strip('\0').split('\0')
assert not any(k.endswith(('.pem','.so','.rknn','.part')) or k.split('/')[-1] in ('access','tokenizer.json','rknn_api.h') for k in tracked)
sources=named(tracked)
models={}
for row in (root/'models.sha256').read_text().splitlines():
    h,k=row.split()
    if digest(root/k)!=h:raise ValueError(k)
    models[k]=root/k
native=named(['bridge.so','live/detect0.so','live/attr.so','live/attr1.so'])
for p in native.values():
    data=p.read_bytes()[:20]
    if data[:4]!=b'\x7fELF' or data[18:20]!=bytes([183,0]):raise ValueError(p)
notices={k:v for k,v in sources.items() if k.startswith('licenses/') or k in ['models.sha256','THIRD_PARTY_NOTICES.md']}
files=[]
for what,contents in [('source',sources),('models',models|notices),('offline-arm64',sources|models|native)]:
    path=out/f'r5a-ai-preview-{what}-v{version}.tar.gz'
    with path.open('wb') as dest,gzip.GzipFile(filename='',fileobj=dest,mode='wb',mtime=0,compresslevel=1) as gz,tarfile.open(fileobj=gz,mode='w|') as t:
        def add(k,stream,n):
            info=tarfile.TarInfo('r5a-ai-preview/'+k)
            info.size=n
            info.mode=0o755 if k.endswith('.sh') else 0o644
            t.addfile(info,stream)
        manifest=''
        for k,p in sorted(contents.items()):
            with p.open('rb') as f:add(k,f,p.stat().st_size)
            manifest+=digest(p)+'  '+k+'\n'
        if what=='offline-arm64':
            m=manifest.encode()
            add('MANIFEST.sha256',io.BytesIO(m),len(m))
    files.append(digest(path)+'  '+path.name)
    print(path.name,path.stat().st_size,flush=True)
(out/'SHA256SUMS').write_text('\n'.join(files)+'\n',newline='\n')
