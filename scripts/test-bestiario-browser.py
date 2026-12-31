"""Regression through the native HTTP handler in a temporary profile.
No watchdog, no serial connection, no controller POST.
"""
import os
import socket
import sys
import tempfile
import threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix='mesa-bestiario-') as data:
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    os.environ['MESA3D_DATA'] = data
    os.environ['IMP3D_PORTA'] = str(port)
    sys.path.insert(0, str(ROOT / 'PROGRAMA'))
    import servidor
    srv = servidor.ThreadingHTTPServer(('127.0.0.1', port), servidor.H)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    url = f'http://127.0.0.1:{port}'
    try:
        with sync_playwright() as p:
            launch = {'headless': True}
            if os.getenv('CHROMIUM_EXECUTABLE'):
                launch['executable_path'] = os.environ['CHROMIUM_EXECUTABLE']
            browser = p.chromium.launch(**launch)
            page = browser.new_page(viewport={'width': 1024, 'height': 800})
            errors, posts, outbound = [], [], []
            page.on('pageerror', lambda error: errors.append(str(error)))
            def guard(route):
                request = route.request
                if request.method != 'GET':
                    posts.append(request.url)
                    route.abort()
                elif not request.url.startswith(url + '/'):
                    outbound.append(request.url)
                    route.abort()
                else:
                    route.continue_()
            page.route('**/*', guard)
            page.goto(url + '/conhecimento.html')
            page.locator('#bt-send:not([disabled])').wait_for()
            assert '61 cenários' in page.locator('#bt-status').inner_text()
            assert not page.locator('#bt-follow').is_enabled()
            page.locator('#bt-q').fill('sem fumaça no começo, agora fumaça pela placa')
            page.locator('#bt-send').click()
            reply = page.locator('#bt-thread .bt-reply').last
            assert reply.get_attribute('data-tipo') == 'critico'
            assert 'Nesta mensagem' in reply.inner_text()
            assert 'fumaca (literal)' in reply.inner_text()
            page.locator('#bt-follow').check()
            page.locator('#bt-q').fill('PETG')
            page.locator('#bt-send').click()
            reply = page.locator('#bt-thread .bt-reply').last
            assert reply.get_attribute('data-tipo') == 'critico'
            assert 'No caso anterior' in reply.inner_text()
            page.locator('#bt-reset').click()
            assert page.locator('#bt-thread .bt-reply').count() == 0
            assert not page.locator('#bt-follow').is_enabled()
            page.locator('#bt-q').fill('sem fumaça')
            page.locator('#bt-send').click()
            assert page.locator('#bt-thread .bt-reply').last.get_attribute('data-tipo') == 'incerto'
            assert not errors, errors
            assert not posts, posts
            assert not outbound, outbound
            print('PASS Bestiário R10: fluxo nativo HTTP, evidências, continuação, limpeza; 0 POST/erros/rede externa')
            browser.close()
    finally:
        srv.shutdown()
        srv.server_close()
