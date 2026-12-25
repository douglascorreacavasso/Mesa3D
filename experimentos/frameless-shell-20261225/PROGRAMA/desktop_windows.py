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

def main():
    if sys.platform != 'win32' or not runtime_available():
        raise RuntimeError('WebView2 Runtime indisponível')
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(URL+'api/estado', timeout=3) as r:
        if not valid_state(json.load(r)):
            raise RuntimeError('Servidor Mesa 3D incompatível')
    # Only this child process is affected; do not change the personal Edge profile.
    os.environ['WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS'] = '--disable-extensions --disable-sync --no-first-run'
    import webview
    webview.settings['OPEN_EXTERNAL_LINKS_IN_BROWSER'] = False
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(ctypes.c_wchar_p(APP_ID))
    data = Path(os.environ['MESA3D_DATA'])
    profile = profile_path(data)
    profile.mkdir(parents=True, exist_ok=True)
    icon = Path(__file__).resolve().parent.parent / 'Mesa3D.ico'
    from janela_integrada import ControlesJanela
    controls = ControlesJanela()
    window = webview.create_window('Mesa 3D', URL, width=1400, height=900, min_size=(900, 600), background_color='#081525', text_select=True, frameless=True, easy_drag=False, js_api=controls)
    controls._bind(window)
    def on_shown():
        # WinForms owns the native HWND; set its window/taskbar icon on its UI thread.
        try:
            from System import Action
            from System.Drawing import Icon
            form = window.native
            def apply_icon():
                form.Icon = Icon(str(icon))
                form.ShowIcon = True
            form.Invoke(Action(apply_icon)) if form.InvokeRequired else apply_icon()
        except Exception as e:
            print('Icone nativo:', e, file=sys.stderr)
    window.events.shown += on_shown
    webview.start(gui='edgechromium', private_mode=False, storage_path=str(profile), debug=False)
    # Closing UI deliberately does not terminate a potentially active print server.

if __name__ == '__main__':
    if '--check' in sys.argv:
        if not runtime_available(): sys.exit(1)
        import webview
        sys.exit(0)
    main()
