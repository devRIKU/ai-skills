"""
Final audio: music + voiceover lines at their start times, music ducked under the voice
(sidechain), light voice compression, loudness-normalized to -14 LUFS (YouTube/Telegram).

  python3 mix.py [--music music.wav] [--subs vo/subs.json] [--duration 120] [--out mix.wav]
"""
import argparse
import json
import subprocess


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--music', default='music.wav')
    ap.add_argument('--subs', default='vo/subs.json')
    ap.add_argument('--duration', type=float, default=120)
    ap.add_argument('--out', default='mix.wav')
    ap.add_argument('--duck', type=float, default=7, help='sidechain ratio: higher = music dips more under voice')
    a = ap.parse_args()
    subs = json.load(open(a.subs))
    D = a.duration
    inputs, f = ['-i', a.music], []
    for k, s in enumerate(subs):
        inputs += ['-i', s['file']]
        ms = int(round(s['start'] * 1000))
        f.append(f'[{k + 1}:a]aresample=44100,aformat=channel_layouts=stereo,adelay={ms}|{ms},apad=whole_dur={D}[v{k}]')
    n = len(subs)
    f.append(''.join(f'[v{k}]' for k in range(n)) + f'amix=inputs={n}:normalize=0:duration=longest,atrim=0:{D},'
             'highpass=f=80,acompressor=threshold=0.12:ratio=3:attack=5:release=120:makeup=1.6,volume=1.35[vo]')
    f.append('[vo]asplit=2[vo1][key]')
    f.append(f'[0:a]atrim=0:{D},volume=0.92[mus]')
    f.append(f'[mus][key]sidechaincompress=threshold=0.025:ratio={a.duck}:attack=25:release=450[duck]')
    f.append('[duck][vo1]amix=inputs=2:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5:LRA=11[out]')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *inputs, '-filter_complex', ';'.join(f), '-map', '[out]',
                    '-ar', '48000', '-c:a', 'pcm_s16le', a.out], check=True)
    print(f'✓ {a.out}')


if __name__ == '__main__':
    main()
