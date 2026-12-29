from pathlib import Path
import io,zipfile,hashlib,re,struct,json
R=Path(__file__).resolve().parents[1];b=(R/'Mesa3D.exe').read_bytes();assert b== (R/'downloads/Mesa3D-Setup-Windows-x64.exe').read_bytes();assert b[:2]==b'MZ';print('PASS executável raiz é instalador PE')
# Go embed stores the whole ZIP contiguously. Use local header to find candidate start, central directory for end.
found=False
for m in re.finditer(b'PK\x05\x06',b):
 i=m.start()
 if i+22>len(b):continue
 fields=struct.unpack_from('<4s4H2LH',b,i);size,off,comment=fields[-3:];start=i-size-off
 if start<0 or b[start:start+4]!=b'PK\x03\x04':continue
 try:
  with zipfile.ZipFile(io.BytesIO(b[start:i+22+comment])) as z:
   if 'PROGRAMA/web/multiaxis-core.js' not in z.namelist():continue
   assert z.testzip() is None
   exe=z.read('Mesa3D.exe');assert exe[:2]==b'MZ' and exe!=b
   pe=struct.unpack_from('<I',exe,0x3c)[0];assert exe[pe:pe+4]==b'PE\x00\x00'
   assert struct.unpack_from('<H',exe,pe+24+68)[0]==2, 'Launcher deve ser Windows GUI, jamais console'
   assert z.read('docs/DOCUMENTACAO_COMPLETA.md')==(R/'docs/DOCUMENTACAO_COMPLETA.md').read_bytes()
   assert z.read('PROGRAMA/web/manip-core.mjs')==(R/'PROGRAMA/web/manip-core.mjs').read_bytes()
   assert z.read('PROGRAMA/startup.py')==(R/'PROGRAMA/startup.py').read_bytes()
   assert z.read('PROGRAMA/desktop_windows.py')==(R/'PROGRAMA/desktop_windows.py').read_bytes()
   assert z.read('PROGRAMA/native_chrome.py')==(R/'PROGRAMA/native_chrome.py').read_bytes()
   assert z.read('PROGRAMA/sensores.py')==(R/'PROGRAMA/sensores.py').read_bytes()
   assert z.read('PROGRAMA/web/sensores-ui.js')==(R/'PROGRAMA/web/sensores-ui.js').read_bytes()
   assert z.read('PROGRAMA/web/app.js')==(R/'PROGRAMA/web/app.js').read_bytes()
   required_cain=('cain-mesa-assembly.mjs','cain-mesa-neural-runtime.js','cain-mesa-neural.mjs','cain-mesa-planner.js','cain-mesa-ui.mjs','cain-mesa-worker.mjs','cain-mesa.css')
   for name in required_cain:
    path='PROGRAMA/web/'+name
    assert z.read(path)==(R/path).read_bytes(), 'CAIN package asset absent/divergent: '+path
   assert z.read('PROGRAMA/web/index.html')==(R/'PROGRAMA/web/index.html').read_bytes()
   assert b'tools.cainAssembly=abrirCainMontagem;' in z.read('PROGRAMA/web/app.js')
   assert b'data-tool="cainAssembly"' in z.read('PROGRAMA/web/index.html') and b'cain-mesa.css' in z.read('PROGRAMA/web/index.html')
   print('PASS CAIN R24: 7 assets + original app/index integration preserved')
   assert z.read('PROGRAMA/web/preview.js')==(R/'PROGRAMA/web/preview.js').read_bytes()
   manifest=R/'PROGRAMA/web/biblioteca-importada.json'
   if manifest.is_file():
    assert z.read('PROGRAMA/web/biblioteca-importada.json')==manifest.read_bytes()
    catalog=json.loads(manifest.read_text(encoding='utf8'))
    expected={'PARA_IMPRESSORA/'+item['nome'] for item in catalog['itens']}
    assert {n for n in z.namelist() if n.startswith('PARA_IMPRESSORA/') and not n.endswith('/')}==expected
    for item in catalog['itens']:
     data=z.read('PARA_IMPRESSORA/'+item['nome'])
     assert len(data)==item['bytes'] and hashlib.sha1(('blob %d'%len(data)).encode('ascii')+bytes(1)+data).hexdigest()==item['git_blob']
    print('PASS biblioteca incorporada sem duplicatas e com hashes corretos')
   assert not any('/DADOS/' in n or '/SAIDA/' in n for n in z.namelist())
   found=True;break
 except zipfile.BadZipFile:continue
assert found;print('PASS payload incorporado íntegro, atualizado e com inicializador distinto')
for f in ['index.html','README.md','.github/workflows/pages.yml','.nojekyll']:
 assert (R/f).is_file()
print('PASS arquivos GitHub na raiz')
for f in ['ABRIR_IMPRESSORA_3D.bat','INICIAR_IMPRESSORA_3D.bat']:
 assert '"%~dp0Mesa3D.exe"' in (R/f).read_text()
print('PASS executores BAT chamam instalador raiz')
for line in (R/'downloads/SHA256SUMS.txt').read_text().splitlines():
 h,n=line.split();assert hashlib.sha256((R/'downloads'/n).read_bytes()).hexdigest()==h
print('PASS checksums dos downloads')
assert not list(R.glob('LEIA-ME_*.md'));print('PASS histórico consolidado')
