"""python new.py my-film              a new film folder: film.js to edit + engine + song/
python new.py my-film --example    the same with the finished 23 s example film in it (bridge between two islands)"""
import os, sys, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _env
a = [x for x in sys.argv[1:] if not x.startswith('--')]
if not a: sys.exit(__doc__)
d = os.path.abspath(a[0])
if os.path.exists(os.path.join(d, 'film.js')): sys.exit('There is a film in ' + d + ' already. Pick another name.')
os.makedirs(os.path.join(d, 'song'), exist_ok=True); shutil.copytree(os.path.join(_env.SKILL, 'engine'), os.path.join(d, 'engine'), dirs_exist_ok=True)
src = os.path.join(_env.SKILL, 'example' if '--example' in sys.argv else 'starter')
for f in os.listdir(src):
    p = os.path.join(src, f)
    if f.endswith('.js') or f.endswith('.json'): shutil.copy(p, d)
    elif f.endswith('.mp3'): shutil.copy(p, os.path.join(d, 'song'))
print('Made', d)
