"""python check.py          installs what is needed into ~/.block-song-edit (own folder, nothing else is touched) and tests one picture
python check.py --words    also installs the speech model tool that finds the second of every sung word (about 400 MB, the model itself comes on first use)"""
import os, sys, subprocess, venv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _env
if sys.version_info < (3, 9): sys.exit('Python 3.9 or newer is needed, this is ' + sys.version.split()[0])
def run(*a): print('>', ' '.join(a)[:140], flush=True); return subprocess.run(a).returncode
if not os.path.exists(_env.VPY):
    print('Making', os.path.join(_env.HOME, 'venv')); os.makedirs(_env.HOME, exist_ok=True)
    try: venv.create(os.path.join(_env.HOME, 'venv'), with_pip=True)
    except Exception as e: sys.exit('Could not make the Python folder: %s\nOn Ubuntu/Debian: sudo apt install python3-venv' % e)
P = _env.VPY; pk = ['numpy', 'playwright', 'imageio-ffmpeg'] + (['faster-whisper'] if '--words' in sys.argv else [])
if run(P, '-m', 'pip', 'install', '-q', '--disable-pip-version-check', *pk): sys.exit('pip could not install: ' + ' '.join(pk))
if run(P, '-m', 'playwright', 'install', 'chromium'):
    print('The browser could not be downloaded. An installed Google Chrome or Edge is used instead, if there is one.')
print('Testing one picture ...', flush=True)
import tempfile
d = tempfile.mkdtemp(prefix='block-song-'); r = subprocess.run([P, os.path.join(_env.SKILL, 'tools', 'new.py'), os.path.join(d, 'test')]).returncode or subprocess.run([P, os.path.join(_env.SKILL, 'tools', 'render.py'), os.path.join(d, 'test'), 'stills', '1.8']).returncode
print('\nREADY. Look at the test picture: ' + os.path.join(d, 'test', 'stills') if not r else '\nNOT READY: see the message above.'); sys.exit(r)
