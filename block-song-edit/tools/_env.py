"""Every tool imports this first. It moves the run into the skill's own Python folder (made by check.py), so nothing on the computer is changed."""
import os, sys, subprocess, shutil
HOME = os.path.join(os.path.expanduser('~'), '.block-song-edit')
VPY = os.path.join(HOME, 'venv', 'Scripts' if os.name == 'nt' else 'bin', 'python.exe' if os.name == 'nt' else 'python')
SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for s in (sys.stdout, sys.stderr):                       # Hindi words also print on a Windows terminal
    try: s.reconfigure(encoding='utf-8', errors='replace')
    except Exception: pass
def inside():
    """run this same command again with the skill's Python"""
    if os.path.normcase(os.path.realpath(sys.prefix)) == os.path.normcase(os.path.realpath(os.path.join(HOME, 'venv'))): return
    if not os.path.exists(VPY): sys.exit('First run:  python "' + os.path.join(SKILL, 'tools', 'check.py') + '"')
    sys.exit(subprocess.run([VPY, os.path.abspath(sys.argv[0])] + sys.argv[1:]).returncode)
def ffmpeg():
    f = shutil.which('ffmpeg')
    if f: return f
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()
def audio(path, rate=48000, ch=2):
    """any song file -> numpy array (samples, channels), -1 to 1"""
    import numpy as np
    r = subprocess.run([ffmpeg(), '-v', 'error', '-i', path, '-f', 'f32le', '-ac', str(ch), '-ar', str(rate), '-'], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if r.returncode: sys.exit('Cannot read ' + path + '\n' + r.stderr.decode('utf-8', 'replace')[:400])
    return np.frombuffer(r.stdout, dtype='<f4').reshape(-1, ch).copy()
def save_wav(path, y, rate=48000):
    import numpy as np, wave
    with wave.open(path, 'wb') as w:
        w.setnchannels(y.shape[1]); w.setsampwidth(2); w.setframerate(rate); w.writeframes((np.clip(y, -1, 1) * 32767).astype('<i2').tobytes())
