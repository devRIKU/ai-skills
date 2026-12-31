"""python render.py FILM stills 1.2,3.4,5      pictures at these seconds (540 x 960), in FILM/stills
python render.py FILM sheet                 one picture per word and three inside every scene change, on one sheet: look at it first
python render.py FILM size                  how tall every person is in the frame (keep .10 to .35)
python render.py FILM preview               whole film, small and fast (540 x 960, 30 fps) -> FILM/out/preview.mp4
python render.py FILM final [--size 1080|1440] [--fps 60|30] [--parts 4]      full film -> FILM/out/final.mp4. Stopped? Run it again, finished pieces are kept
python render.py FILM cover                 cover picture -> FILM/out/cover.jpg
python render.py FILM cues                  cues.json for mix.py
With FILM/out/mix.wav there, preview and final get the sound."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _env; _env.inside()
import hashlib, json, subprocess, time
from _draw import serve, page, shot
from playwright.sync_api import sync_playwright
A = [x for x in sys.argv[1:] if not x.startswith('--')]; O = {}
for i, x in enumerate(sys.argv):
    if x.startswith('--') and i + 1 < len(sys.argv): O[x[2:]] = sys.argv[i + 1]
A = [x for x in A if x not in O.values() or x in A[:2]]
if len(A) < 2: sys.exit(__doc__)
D, cmd = os.path.abspath(A[0]), A[1]; OUT = os.path.join(D, 'out')
if not os.path.exists(os.path.join(D, 'film.js')): sys.exit('No film.js in ' + D)
PORT = serve(D)
FF = _env.ffmpeg()
def ff(*a):
    r = subprocess.run([FF, '-v', 'error', '-y', *a], stderr=subprocess.PIPE)
    if r.returncode: sys.exit('ffmpeg: ' + r.stderr.decode('utf-8', 'replace')[-600:])
def sheet(files, out, cols, w=270):
    L = os.path.join(os.path.dirname(out), 'list.txt'); open(L, 'w', encoding='utf-8').write(''.join("file '%s'\n" % f.replace('\\', '/').replace("'", "'\\''") for f in files))
    ff('-f', 'concat', '-safe', '0', '-i', L, '-vf', f'scale={w}:-1,tile={cols}x{-(-len(files) // cols)}:padding=6:color=white', '-frames:v', '1', '-q:v', '3', out); os.remove(L)
def piece(p, W, H, fps, a, b, f, note):
    """frames a..b-1 -> one mp4 piece"""
    if os.path.exists(f): return
    br, g = page(p, PORT, W, H); q = subprocess.Popen([FF, '-v', 'error', '-y', '-f', 'image2pipe', '-c:v', 'mjpeg', '-r', str(fps), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '13', '-pix_fmt', 'yuv420p', f + '.part.mp4'], stdin=subprocess.PIPE); t0 = time.time()
    for i in range(a, b):
        q.stdin.write(shot(g, i / fps, None, .96))
        if note and (i - a) % 30 == 29: s = (time.time() - t0) / (i - a + 1); print(f'{i - a + 1} of {b - a} pictures, {s:.2f} s each, about {s * (b - i) / 60:.0f} min left', flush=True)
    q.stdin.close(); q.wait(); br.close(); os.replace(f + '.part.mp4', f)
def video(name, W, H, fps, parts):
    os.makedirs(OUT, exist_ok=True)
    with sync_playwright() as p: b, g = page(p, PORT, 64, 114); dur = g.evaluate('window.dur'); gpu = g.evaluate('window.gpu'); b.close()
    code = b''.join(open(os.path.join(r, x), 'rb').read() for r, _, fs in sorted(os.walk(D)) for x in sorted(fs) if x.endswith('.js') and os.sep + 'out' not in r); n = round(dur * fps); step = max(30, -(-n // (parts * 3)))       # small pieces: a stop loses little
    W_ = os.path.join(OUT, 'pieces-' + hashlib.md5(code + f'{W}{fps}{step}'.encode()).hexdigest()[:8]); os.makedirs(W_, exist_ok=True); todo = [(a, min(n, a + step)) for a in range(0, n, step)]
    fs = [os.path.join(W_, '%05d.mp4' % a) for a, _ in todo]; print(f'{n} pictures of {W} x {H}, {parts} at a time. Drawing with: {gpu}', flush=True)
    job = [subprocess.Popen([sys.executable, os.path.abspath(__file__), D, '_part', '--size', str(W), '--high', str(H), '--fps', str(fps), '--step', str(step), '--total', str(n), '--k', str(k), '--parts', str(parts), '--dir', W_] + (['--soft'] if '--soft' in sys.argv else [])) for k in range(parts)]
    if any([j.wait() for j in job]) or not all(map(os.path.exists, fs)): sys.exit('Not finished. Run the same command again, it goes on where it stopped.')
    L = os.path.join(W_, 'list.txt'); open(L, 'w', encoding='utf-8').write(''.join("file '%s'\n" % os.path.basename(f) for f in fs)); o = os.path.join(OUT, name + '.mp4'); mix = os.path.join(OUT, 'mix.wav')
    snd = ['-i', mix, '-map', '0:v', '-map', '1:a', '-c:a', 'aac', '-b:a', '256k', '-shortest'] if os.path.exists(mix) else []
    ff('-f', 'concat', '-safe', '0', '-i', L, *snd, '-c:v', 'copy', '-movflags', '+faststart', o); print('Done:', o, '' if snd else '(no sound yet: make it with mix.py)')
if cmd == '_part':
    k, parts, step, n, fps = [int(O[x]) for x in ('k', 'parts', 'step', 'total', 'fps')]
    with sync_playwright() as p:
        for j, a in enumerate(range(0, n, step)):
            if j % parts == k: piece(p, int(O['size']), int(O['high']), fps, a, min(n, a + step), os.path.join(O['dir'], '%05d.mp4' % a), k == 0)
elif cmd in ('preview', 'final'):
    W = 540 if cmd == 'preview' else int(O.get('size', 1440)); fps = int(O.get('fps', 30 if cmd == 'preview' else 60)); video(cmd, W, W * 16 // 9, fps, int(O.get('parts', max(1, min(4, (os.cpu_count() or 4) // 2 + 1)))))
else:
    with sync_playwright() as p:
        b, g = page(p, PORT, *((1440, 2560) if cmd == 'cover' else (540, 960))); C = g.evaluate('window.cues'); dur = g.evaluate('window.dur')
        if cmd == 'cues': json.dump(C, open(os.path.join(D, 'cues.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print('Made', os.path.join(D, 'cues.json'))
        elif cmd == 'size':
            for w in C.get('words', []): print('%.2f s' % w['t'], w['s'], g.evaluate('t=>window.size(t)', w['t'] + .45))
        elif cmd == 'cover':
            os.makedirs(OUT, exist_ok=True); t = g.evaluate('window.cover'); f = os.path.join(OUT, 'cover.jpg'); shot(g, dur * .85 if t is None else t, f, .97); print('Made', f)
        else:
            S = os.path.join(D, 'stills'); os.makedirs(S, exist_ok=True)
            T = [float(x) for x in A[2].split(',')] if cmd == 'stills' and len(A) > 2 else sorted({round(min(dur - .02, w['t'] + .45), 2) for w in C.get('words', [])} | {round(c['t'] + d, 2) for c in C.get('changes', []) for d in (-.12, 0, .12)})
            F = []
            for t in T: F.append(os.path.join(S, '%06.2f.jpg' % t)); shot(g, t, F[-1]); print('%.2f s' % t, flush=True)
            if cmd == 'sheet' or len(F) > 1: f = os.path.join(S, 'sheet.jpg'); sheet(F, f, 6); print('Look at', f)
        b.close()
