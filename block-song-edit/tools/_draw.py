"""The hidden browser that draws. Used by render.py and vox.py."""
import base64, functools, http.server, os, sys, threading
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
Q.extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, '.js': 'text/javascript', '.mjs': 'text/javascript'}   # Windows sometimes calls .js plain text
def serve(folder):
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Q, directory=folder)); threading.Thread(target=srv.serve_forever, daemon=True).start(); return srv.server_port
SOFT = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--disable-gpu-watchdog']
CARD = ['--enable-gpu', '--ignore-gpu-blocklist', '--disable-gpu-watchdog', '--use-gl=angle', '--use-angle=' + {'darwin': 'metal', 'win32': 'd3d11'}.get(sys.platform, 'vulkan')]
def ways():
    if os.environ.get('BLOCK_CHROME'): return [(CARD if '--card' in sys.argv else SOFT, {'executable_path': os.environ['BLOCK_CHROME']})]          # full path of any Chrome, Edge or Brave on this computer
    soft = [(SOFT, {}), (SOFT, {'channel': 'chrome'}), (SOFT, {'channel': 'msedge'})]
    if os.environ.get('BLOCK_SOFT') or 'soft' in sys.argv or '--soft' in sys.argv or sys.platform.startswith('linux'): return soft
    return [(CARD, {'channel': 'chromium'}), (CARD, {'channel': 'chrome'}), (CARD, {'channel': 'msedge'})] + soft          # graphics card first, then the processor alone
def page(p, port, W, H):
    why = []
    for args, kw in ways():
        try:
            b = p.chromium.launch(args=args, **kw); g = b.new_page(viewport={'width': 400, 'height': 400}); g.set_default_timeout(600000)
            g.on('console', lambda m: print('JS', m.text[:300], flush=True) if m.type == 'error' else None)
            g.goto(f'http://127.0.0.1:{port}/engine/index.html?w={W}&h={H}'); g.wait_for_function('window.ready'); e = g.evaluate('window.err')
            if not e:
                g.evaluate('window.frame(0.5)'); e = g.evaluate('window.err')
            if not e: return b, g
            why.append(e); b.close()
            if 'film.js' in e or 'stage.js' in e or 'models.js' in e or 'people.js' in e or 'voxel.js' in e: break                    # a mistake in the film, not in the browser
        except Exception as x:
            m = str(x); why.append('\n'.join(l for i, l in enumerate(m.split('\n')) if i == 0 or 'film.js' in l)[:600])
            if 'film.js' in m: break
    sys.exit('The film does not start:\n' + '\n'.join(why)[:3000])
def shot(g, t, f, k=.95):
    d = g.evaluate('([t,k])=>window.frame(t,k)', [t, k])[23:]; e = g.evaluate('window.err')
    if e: sys.exit(f'Mistake in the film at {t} s:\n{e}')
    if f: open(f, 'wb').write(base64.b64decode(d))
    return base64.b64decode(d)
