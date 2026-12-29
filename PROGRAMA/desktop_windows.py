"""Host desktop Windows (WebView2), sem API Python exposta ao JavaScript."""
import ctypes
import os
from pathlib import Path
import sys
import urllib.request
import json

URL = 'http://127.0.0.1:8862/'
VERSION = '3.3B'
APP_ID = 'Douglas.Mesa3D.Desktop'

def valid_state(state):
    return isinstance(state, dict) and state.get('versao') == VERSION and 'scan3d' in state

def profile_path(data):
    return Path(data) / 'webview2-profile'

def runtime_available():
    if sys.platform != 'win32':
        return False
    import winreg
    key = r'SOFTWARE\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}'
    for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        for flag in (0, winreg.KEY_WOW64_32KEY, winreg.KEY_WOW64_64KEY):
            try:
                with winreg.OpenKey(hive, key, 0, winreg.KEY_READ | flag) as k:
                    pv = winreg.QueryValueEx(k, 'pv')[0]
                    if pv and pv != '0.0.0.0':
                        return True
            except OSError:
                pass
    return False

def main(smoke=False):
    if sys.platform != 'win32' or not runtime_available():
        raise RuntimeError('WebView2 Runtime indisponível')
    if not smoke:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(URL+'api/estado', timeout=3) as r:
            if not valid_state(json.load(r)):
                raise RuntimeError('Servidor Mesa 3D incompatível')
    elif ctypes.windll.kernel32.GetConsoleWindow():
        raise RuntimeError('Teste isolado: o processo desktop ainda possui console')
    os.environ['WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS'] = '--disable-extensions --disable-sync --no-first-run'
    import webview
    import tempfile
    import threading
    import traceback
    from native_chrome import install_chrome, smoke_geometry, MIN_WINDOW, DEFAULT_WINDOW
    webview.settings['OPEN_EXTERNAL_LINKS_IN_BROWSER'] = False
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(ctypes.c_wchar_p(APP_ID))
    # The smoke fixture is deliberately separate from real project/profile/printer data.
    temp = tempfile.TemporaryDirectory(prefix='Mesa3D-native-smoke-') if smoke else None
    data = Path(temp.name) if temp else Path(os.environ['MESA3D_DATA'])
    profile = profile_path(data)
    profile.mkdir(parents=True, exist_ok=True)
    icon = Path(__file__).resolve().parent.parent / 'Mesa3D.ico'
    args = dict(width=DEFAULT_WINDOW[0], height=DEFAULT_WINDOW[1], min_size=MIN_WINDOW,
                frameless=True, easy_drag=False, resizable=True, shadow=False,
                background_color='#081525', text_select=True)
    if smoke:
        window = webview.create_window('Mesa 3D - teste isolado',
            html='<html><body style="background:#081525;color:#e0f5ff"><p id="mesa-smoke">Mesa3D native smoke</p></body></html>', **args)
    else:
        window = webview.create_window('Mesa 3D', URL, **args)
    evidence = {}
    done = threading.Event()
    testing = threading.Event()

    def prepare():
        # before_show executes on the native WinForms STA, before the window appears.
        try:
            if getattr(window.gui, 'renderer', None) != 'edgechromium':
                raise RuntimeError('Motor WebView2 não iniciado')
            evidence['controls'] = install_chrome(window.native, icon)
        except Exception:
            evidence['error'] = traceback.format_exc()

    def on_shown():
        if 'error' in evidence:
            window.destroy()

    def on_loaded():
        if not smoke or testing.is_set() or 'error' in evidence:
            return
        testing.set()
        try:
            from System import Action
            form = window.native
            def check():
                evidence['geometry'] = smoke_geometry(form, evidence['controls'])
            form.Invoke(Action(check))
            assert 'geometry' in evidence, 'Teste da geometria nativa não retornou'
            assert window.evaluate_js("document.getElementById('mesa-smoke').textContent") == 'Mesa3D native smoke'
            evidence['loaded'] = True
        except Exception:
            evidence['error'] = traceback.format_exc()
        finally:
            done.set()
            window.destroy()

    def watchdog():
        if not done.wait(35):
            evidence['error'] = evidence.get('error', 'Timeout na janela WebView2 isolada')
            if window.events.shown.is_set():
                window.destroy()

    window.events.before_show += prepare
    window.events.shown += on_shown
    window.events.loaded += on_loaded
    if smoke:
        threading.Thread(target=watchdog, daemon=True).start()
    try:
        webview.start(gui='edgechromium', private_mode=False, storage_path=str(profile), debug=False)
        if 'error' in evidence:
            raise RuntimeError(evidence['error'])
        if 'controls' not in evidence:
            raise RuntimeError('Interface nativa não configurada')
        if smoke:
            if not evidence.get('loaded'):
                raise RuntimeError('Conteúdo de teste WebView2 não carregou')
            report = json.dumps({'native_smoke': 'PASS', 'console': False, **evidence['geometry']}, ensure_ascii=False)
            receipt = os.environ.get('MESA3D_NATIVE_SMOKE_RECEIPT')
            if receipt:
                Path(receipt).write_text(report, encoding='utf8')
            print(report, flush=True)
    finally:
        done.set()
        if temp:
            try:
                temp.cleanup()
            except OSError:
                pass
    # Closing UI deliberately does not terminate a potentially active print server.


if __name__ == '__main__':
    if '--check' in sys.argv:
        if not runtime_available(): sys.exit(1)
        import webview, clr, native_chrome
        sys.exit(0)
    main(smoke='--smoke-native' in sys.argv)
