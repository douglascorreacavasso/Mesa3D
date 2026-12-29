"""Shared local startup for Windows, Linux and macOS; no physical commands."""
import argparse, json, os, socket, subprocess, sys, time, urllib.request, webbrowser
from pathlib import Path
VERSION = '3.3B'
URL = 'http://127.0.0.1:8862/'
BASE = Path(__file__).resolve().parent

def unattended(args):
    return any(flag in args for flag in ('--check', '--no-ui', '--smoke-native'))

def windows_gui_python(executable, exists=lambda p:p.is_file()):
    # Prefer the GUI-subsystem venv redirector, not a console python.exe with hidden flags.
    path = Path(executable).with_name('pythonw.exe')
    if not exists(path):
        raise RuntimeError('pythonw.exe ausente; repare a instalação do Mesa 3D')
    return str(path)

def ensure_windowless_streams(data):
    if sys.stdout is None or sys.stderr is None:
        log = (data/'mesa3d-launcher.log').open('a', encoding='utf-8', buffering=1)
        if sys.stdout is None: sys.stdout = log
        if sys.stderr is None: sys.stderr = log

def smoke_native(data):
    import ctypes
    if ctypes.windll.kernel32.GetConsoleWindow():
        raise RuntimeError('O lançador Mesa 3D ainda abriu um console')
    receipt = data/'mesa3d-native-smoke.json'
    receipt.unlink(missing_ok=True)
    os.environ['MESA3D_NATIVE_SMOKE_RECEIPT'] = str(receipt)
    with (data/'mesa3d-native-smoke.log').open('w', encoding='utf8') as log:
        result = subprocess.run([windows_gui_python(sys.executable), '-X', 'utf8', str(BASE/'desktop_windows.py'), '--smoke-native'],
                                stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                                creationflags=subprocess.CREATE_NO_WINDOW, timeout=70)
    if result.returncode != 0:
        raise RuntimeError('Teste nativo isolado falhou. Consulte mesa3d-native-smoke.log.')
    if not receipt.is_file() or json.loads(receipt.read_text(encoding='utf8')).get('native_smoke') != 'PASS':
        raise RuntimeError('Recibo do teste nativo ausente ou inválido.')
    return result.returncode

def classify(state, occupied):
    if isinstance(state, dict) and 'scan3d' in state and isinstance(state.get('versao'), str):
        return 'ready' if state['versao'] == VERSION else 'old'
    return 'foreign' if occupied else 'free'

def probe():
    state = None
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(URL+'api/estado', timeout=.5) as response:
            state = json.loads(response.read(65536))
    except (OSError, ValueError): pass
    try:
        with socket.create_connection(('127.0.0.1',8862), timeout=.3): occupied = True
    except OSError: occupied = False
    return classify(state, occupied)

def ensure_server(probe, spawn, pause, attempts=60):
    status = probe()
    if status == 'ready': return 'reused'
    if status != 'free': raise RuntimeError('Porta 8862 ocupada por outra versao ou servico; feche-o manualmente.')
    child = spawn()
    for _ in range(attempts):
        status = probe()
        if status == 'ready': return 'started'
        if child.poll() is not None: raise RuntimeError('Servidor encerrou durante a inicializacao: '+str(child.returncode))
        if status == 'old': raise RuntimeError('Outra versao iniciou durante a espera.')
        pause(.25)
    # Do not stop any process here: a server may be printing. Report instead.
    raise RuntimeError('Servidor nao respondeu no prazo; consulte mesa3d-servidor.log.')

def data_dir():
    if os.environ.get('MESA3D_DATA'): return Path(os.environ['MESA3D_DATA'])
    if sys.platform == 'win32': return Path(os.environ['LOCALAPPDATA'])/'Mesa3D'
    if sys.platform == 'darwin': return Path.home()/'Library/Application Support/Mesa3D'
    return Path(os.environ.get('XDG_DATA_HOME', Path.home()/'.local/share'))/'Mesa3D'

REQUIRED=('servidor.py','web/index.html','web/app.js','web/estilo.css','perfis.py','desktop_windows.py','native_chrome.py')
def validate_install(version, exists, import_core, profiles):
    if version < (3,10): raise RuntimeError('Python 3.10 ou superior necessario')
    missing=[name for name in REQUIRED if not exists(name)]
    if missing: raise RuntimeError('Arquivos ausentes: '+', '.join(missing))
    import_core()
    if not profiles(): raise RuntimeError('Perfis ausentes')

def preflight():
    def core():
        import ssl, sqlite3, ctypes
    def profiles():
        import servidor
        return servidor.perfis()['impressoras']
    validate_install(sys.version_info, lambda name:(BASE/name).is_file(),core,profiles)

def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--check',action='store_true');parser.add_argument('--browser',action='store_true');parser.add_argument('--no-ui',action='store_true');parser.add_argument('--smoke-native',action='store_true');args=parser.parse_args()
    data=data_dir();data.mkdir(parents=True,exist_ok=True);os.environ['MESA3D_DATA']=str(data);os.environ['IMP3D_PORTA']='8862'
    if sys.platform=='win32': ensure_windowless_streams(data)
    if args.smoke_native:
        if sys.platform!='win32': raise RuntimeError('Teste nativo disponível somente no Windows')
        return smoke_native(data)
    preflight()
    if args.check: print('Preflight OK');return
    def spawn():
        with (data/'mesa3d-servidor.log').open('ab') as log:
            kwargs={'creationflags':subprocess.DETACHED_PROCESS|subprocess.CREATE_NEW_PROCESS_GROUP} if sys.platform=='win32' else {'start_new_session':True}
            interpreter=windows_gui_python(sys.executable) if sys.platform=='win32' else sys.executable
            return subprocess.Popen([interpreter,'-X','utf8',str(BASE/'servidor.py')],cwd=BASE,stdout=log,stderr=log,stdin=subprocess.DEVNULL,**kwargs)
    print(ensure_server(probe,spawn,time.sleep),flush=True)
    if args.no_ui:return
    if sys.platform=='win32':
        open_windows_ui(args.browser, data)
        return
    if not webbrowser.open(URL):
        raise RuntimeError('Servidor ativo. Abra manualmente '+URL)

# The default Windows path never launches a regular browser without approval.
def edge_args(edge, data):
    return [str(edge),'--app='+URL,'--user-data-dir='+str(data/'desktop-profile'),
            '--disable-extensions','--no-first-run','--no-default-browser-check',
            '--disable-sync']

def decide_ui(explicit, native, consent, fallback):
    if explicit: return fallback()
    if native(): return 'native'
    if consent(): return fallback()
    return 'server-only'

def open_windows_ui(explicit, data):
    import ctypes
    k=ctypes.windll.kernel32; k.CreateMutexW.restype=ctypes.c_void_p
    k.CreateMutexW.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_wchar_p]
    k.CloseHandle.argtypes=[ctypes.c_void_p]
    handle=k.CreateMutexW(None, False, 'Local\\Mesa3DDesktopUI')
    if not handle: raise OSError('Nao foi possivel criar trava da janela')
    already=k.GetLastError()==183
    if already:
        k.CloseHandle(handle)
        ctypes.windll.user32.MessageBoxW(0,'Uma janela Mesa 3D ja esta em execucao.','Mesa 3D',64)
        return
    try:
        def native():
            with (data/'mesa3d-desktop.log').open('ab') as log:
                try:
                    return subprocess.run([windows_gui_python(sys.executable),'-X','utf8',str(BASE/'desktop_windows.py')],stdin=subprocess.DEVNULL,stdout=log,stderr=log,creationflags=subprocess.CREATE_NO_WINDOW).returncode==0
                except OSError as e:
                    print('Falha na janela nativa:',e,file=sys.stderr);return False
        def consent():
            return ctypes.windll.user32.MessageBoxW(0,'A janela nativa nao iniciou. Deseja abrir a alternativa Edge isolada, sem extensoes?\nSe escolher Nao, nenhum navegador sera aberto.\nLog: '+str(data/'mesa3d-desktop.log'),'Mesa 3D',0x124)==6
        def fallback():
            for var in ('ProgramFiles(x86)','ProgramFiles','LOCALAPPDATA'):
                root=os.environ.get(var)
                if not root:continue
                edge=Path(root)/'Microsoft/Edge/Application/msedge.exe'
                if edge.is_file():
                    try:subprocess.Popen(edge_args(edge,data));return 'edge-explicit'
                    except OSError:pass
            raise RuntimeError('Edge indisponivel. Servidor ativo; abra manualmente '+URL)
        print('UI:',decide_ui(explicit,native,consent,fallback),flush=True)
    finally:
        k.CloseHandle(handle)

if __name__=='__main__':
    try:main()
    except Exception as e:
        import traceback
        traceback.print_exc()
        try:
            d=data_dir();d.mkdir(parents=True,exist_ok=True)
            with (d/'mesa3d-inicializacao.log').open('a',encoding='utf8') as f: traceback.print_exc(file=f)
        except OSError:pass
        if sys.platform=='win32' and not unattended(sys.argv[1:]):
            import ctypes
            ctypes.windll.user32.MessageBoxW(0,str(e)+'\nLog: '+str(data_dir()/'mesa3d-inicializacao.log'),'Mesa 3D',16)
        sys.exit(1)
