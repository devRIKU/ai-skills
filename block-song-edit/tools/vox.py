"""python vox.py list                       names of the ready models
python vox.py save OUT_FOLDER [names]     our models as MagicaVoxel .vox files (no names = all), to change them by hand
python vox.py look FILE.vox               a picture of a .vox file next to it, its size and colours: look before you use it in a film
python vox.py test                        writes a model as .vox, reads it back in two ways and compares
The .vox files follow the published format and are checked by two readers of our own. They were not opened in the real MagicaVoxel yet."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _env
if len(sys.argv) < 2 or sys.argv[1] not in ('list', 'save', 'look', 'test'): sys.exit(__doc__)
_env.inside()
import base64, shutil, struct, tempfile
cmd, a = sys.argv[1], sys.argv[2:]
if cmd in ('save', 'look') and not a: sys.exit(__doc__)
def read(d):
    """a reader of its own, straight from the format description, one model only"""
    assert d[:4] == b'VOX ' and d[8:12] == b'MAIN', 'not a .vox file'
    n, c = struct.unpack('<ii', d[12:20]); assert 20 + n + c == len(d), 'the file is cut off'; p = 20 + n; size = cubes = pal = None
    while p < len(d):
        i = d[p:p + 4]; n, c = struct.unpack('<ii', d[p + 4:p + 12]); q = d[p + 12:p + 12 + n]
        if i == b'SIZE': size = struct.unpack('<iii', q)
        if i == b'XYZI': k, = struct.unpack('<i', q[:4]); assert len(q) == 4 + 4 * k; cubes = [tuple(q[4 + 4 * j:8 + 4 * j]) for j in range(k)]
        if i == b'RGBA': assert n == 1024; pal = {j + 1: '#%02x%02x%02x' % tuple(q[j * 4:j * 4 + 3]) for j in range(255)}
        p += 12 + n + c
    return size, {(x, y, z, pal[c]) for x, y, z, c in cubes}
with tempfile.TemporaryDirectory(prefix='block-vox-') as D:
    shutil.copytree(os.path.join(_env.SKILL, 'engine'), os.path.join(D, 'engine'))
    open(os.path.join(D, 'film.js'), 'w', encoding='utf-8').write("export {boot} from './engine/export.js';\n")
    if cmd == 'look':
        src = os.path.abspath(a[0])
        if not os.path.exists(src): sys.exit('No such file: ' + src)
        shutil.copy(src, os.path.join(D, 'look.vox'))
    import _draw
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        W, H = (720, 720) if cmd == 'look' else (64, 64)
        b, g = _draw.page(p, _draw.serve(D), W, H)
        if cmd == 'list': print(' '.join(g.evaluate('window.voxNames')))
        elif cmd == 'save':
            o = os.path.abspath(a[0]); os.makedirs(o, exist_ok=True); all_ = g.evaluate('window.voxNames'); bad = [n for n in a[1:] if n not in all_]
            if bad: sys.exit('No model named ' + ', '.join(bad) + '. There are: ' + ' '.join(all_))
            for n in a[1:] or all_: d = base64.b64decode(g.evaluate('n=>window.voxFile(n)', n)); open(os.path.join(o, n + '.vox'), 'wb').write(d); print(n + '.vox', len(d) // 1024 + 1, 'KB', flush=True)
        elif cmd == 'look':
            i = g.evaluate("()=>window.voxLook('../look.vox')"); f = os.path.splitext(src)[0] + '-look.jpg'; open(f, 'wb').write(_draw.shot(g, 0, None)); print('%d wide, %d high, %d deep, %d cubes, %d colours' % tuple(i)); print('Look at', f)
        else:
            r, d, c = g.evaluate('window.voxTest()'); print(r); size, got = read(base64.b64decode(d)); same = got == {tuple(x) for x in c}; print('second reader:', 'same' if same else 'DIFFERENT')
            if not same or 'WRONG' in r or 'differs' in r or 'other size' in r: sys.exit('FAILED')
            print('OK. Not opened in the real MagicaVoxel yet: if you have it, open a saved file there once.')
        b.close()
