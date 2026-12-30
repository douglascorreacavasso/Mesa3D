"""Rebuild distribution payload; excludes historical data and outgoing files."""
from pathlib import Path
import zipfile,shutil,subprocess,os,sys,tempfile,json,hashlib
from prepare_prusa import prepare, PREFIX
R=Path(__file__).resolve().parents[1]; D=R/'DISTRIBUICAO'; S=D/'setup'; P=R/'PROGRAMA'; O=R/'downloads';O.mkdir(exist_ok=True)
def files():
 for path in P.rglob('*'):
  if not path.is_file():continue
  rel=path.relative_to(P)
  if any(x in ('SAIDA','DADOS','__pycache__','web_mesa3d_02dez','experimental-orca-win64','experimental-cura-win64') or x.startswith('.candidate-slicer-tx-') for x in rel.parts) or '.antes_' in path.name or path.name in ('SLICER-COMPONENTS.json','.mesa3d-candidate-setup-stage'):continue
  yield path,Path('PROGRAMA')/rel
 # Catalogued originals are included once per Git blob, without duplicating source paths.
 manifest=P/'web'/'biblioteca-importada.json'
 if manifest.is_file():
  with manifest.open(encoding='utf-8') as f:catalog=json.load(f)
  for item in catalog['itens']:
   name=item['nome']
   if Path(name).name!=name or '/' in name or chr(92) in name:raise ValueError('Nome inválido na biblioteca')
   source=R/'PARA_IMPRESSORA'/name
   if not source.is_file() or source.is_symlink() or not 0<item['bytes']<=20_000_000 or source.stat().st_size!=item['bytes']:raise ValueError('Original ausente ou divergente: '+name)
   digest=hashlib.sha1(('blob %d'%item['bytes']).encode('ascii')+bytes(1))
   with source.open('rb') as stream:
    for block in iter(lambda:stream.read(1048576),b''):digest.update(block)
   if digest.hexdigest()!=item['git_blob']:raise ValueError('Hash do original divergente: '+name)
   yield source,Path('PARA_IMPRESSORA')/name

def powershell_bytes(raw):
 # Windows PowerShell 5.1 expects a single UTF-8 BOM for non-ASCII text.
 # Strip repeated leading marks; reject invalid encodings rather than silently replacing bytes.
 text=raw.decode('utf-8').lstrip('\ufeff')
 if not text.strip() or '\x00' in text:raise ValueError('Script PowerShell vazio ou inválido.')
 return b'\xef\xbb\xbf'+text.encode('utf-8')

def install_script_bytes(raw, candidate=False):
 # Candidate artifact cannot depend on a separate environment variable when user launches ordinary setup.
 # Stable/default builds retain original script byte-for-byte.
 script=powershell_bytes(raw)
 if not candidate:return script
 marker=b"$ErrorActionPreference='Stop'"
 if script.count(marker)!=1:raise ValueError('Âncora de setup candidata não única.')
 return script.replace(marker,marker+b"\r\n$env:MESA3D_ENABLE_CANDIDATE_SLICERS='1' # pacote experimental interno verificado",1)

def pack(z, prusa_dir):
 for p,n in files():z.write(p,n.as_posix())
 for name in ['Mesa3D.ico','docs/DOCUMENTACAO_COMPLETA.md']:
  z.write(R/name,name)
 for p in sorted(prusa_dir.rglob('*')):
  if p.is_file():z.write(p,PREFIX+p.relative_to(prusa_dir).as_posix())

def run(args,**kw):subprocess.run(args,check=True,**kw)
if __name__=='__main__':
 with tempfile.TemporaryDirectory() as temp:
  prusa_dir=prepare(temp,O)
  launcher=Path(temp)/'Mesa3D.exe'
  env={**os.environ,'GO111MODULE':'off','GOOS':'windows','GOARCH':'amd64','CGO_ENABLED':'0'}
  run(['go','build','-ldflags=-H windowsgui -s -w','-o',str(launcher),'.'],cwd=R/'WINDOWS',env=env)
  run([sys.executable,str(R/'WINDOWS/fix_resources.py'),str(launcher)])
  with zipfile.ZipFile(S/'payload.zip','w',zipfile.ZIP_DEFLATED) as z:
   pack(z,prusa_dir);z.write(launcher,'Mesa3D.exe');z.writestr('uninstall.ps1',powershell_bytes((D/'uninstall.ps1').read_bytes()))
 (S/'install.ps1').write_bytes(install_script_bytes((D/'install.ps1').read_bytes(),os.environ.get('MESA3D_BUNDLE_CANDIDATE_SLICERS')=='1'));shutil.copy(R/'WINDOWS/resource.syso',S/'resource.syso')
 env={**os.environ,'GO111MODULE':'off','GOOS':'windows','GOARCH':'amd64','CGO_ENABLED':'0'}
 run(['go','build','-ldflags=-H windowsgui -s -w','-o',str(O/'Mesa3D-Setup-Windows-x64.exe'),'.'],cwd=S,env=env)
 run([sys.executable,str(R/'WINDOWS/fix_resources.py'),str(O/'Mesa3D-Setup-Windows-x64.exe')]);(S/'payload.zip').unlink();(S/'install.ps1').unlink();(S/'resource.syso').unlink()

 shutil.copy2(O/'Mesa3D-Setup-Windows-x64.exe',R/'Mesa3D.exe')
