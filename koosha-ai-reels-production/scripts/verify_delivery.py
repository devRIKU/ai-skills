"""Read-only MP4 delivery QA. No generation, uploads, or config changes."""
import argparse
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import sys


def run(command):
    return subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)


def probe(path, ffprobe):
    return json.loads(run([ffprobe, '-v', 'error', '-protocol_whitelist', 'file,pipe', '-count_frames', '-show_streams', '-show_format', '-of', 'json', str(path)]).stdout)


def moving_video(meta):
    candidates = [s for s in meta.get('streams', []) if s.get('codec_type') == 'video' and not s.get('disposition', {}).get('attached_pic', 0)]
    if not candidates:
        raise ValueError('No moving video stream')
    return candidates[0]


def validate_video(meta, width, height, fps, frames):
    video = moving_video(meta)
    actual = (video.get('width'), video.get('height'))
    if actual != (width, height):
        raise ValueError(f'Resolution mismatch: {actual} != {(width, height)}')
    rate = Fraction(video['r_frame_rate'])
    if rate != fps:
        raise ValueError(f'FPS mismatch: {rate} != {fps}')
    count = video.get('nb_read_frames') or video.get('nb_frames')
    if count in (None, 'N/A') or int(count) != frames:
        raise ValueError(f'Frame count mismatch: {count} != {frames}')
    duration = video.get('duration', meta.get('format', {}).get('duration'))
    if duration is None or not math.isfinite(float(duration)) or abs(float(duration) - float(Fraction(frames, 1) / fps)) > float(Fraction(1, 2) / fps):
        raise ValueError(f'Duration mismatch: {duration}')
    return video


def video_payload(path, video, ffmpeg):
    if video.get('codec_name') != 'h264':
        raise ValueError('--same-video-as currently supports H264 only')
    data = run([ffmpeg, '-v', 'error', '-xerror', '-protocol_whitelist', 'file,pipe', '-i', str(path), '-map', f"0:{video['index']}", '-c:v', 'copy', '-f', 'h264', '-']).stdout
    return hashlib.sha256(data).hexdigest()


def audit(args):
    if not math.isfinite(args.max_true_peak):
        raise ValueError('True-peak ceiling must be finite')
    ffmpeg, ffprobe = shutil.which('ffmpeg'), shutil.which('ffprobe')
    if not ffmpeg or not ffprobe:
        raise ValueError('ffmpeg and ffprobe must be available on PATH')
    path = args.video.resolve()
    if not path.is_file():
        raise ValueError(f'File not found: {path}')
    meta = probe(path, ffprobe)
    video = validate_video(meta, args.width, args.height, Fraction(args.fps), args.frames)
    if not any(s.get('codec_type') == 'audio' for s in meta['streams']):
        raise ValueError('Expected narration/audio stream is missing')
    run([ffmpeg, '-v', 'error', '-xerror', '-protocol_whitelist', 'file,pipe', '-i', str(path), '-map', f"0:{video['index']}", '-map', '0:a:0', '-f', 'null', '-'])
    measured = run([ffmpeg, '-hide_banner', '-xerror', '-protocol_whitelist', 'file,pipe', '-i', str(path), '-map', '0:a:0', '-af', 'loudnorm=I=-16:TP=-1:LRA=11:print_format=json', '-f', 'null', '-'])
    matches = re.findall(r'\{[^{}]+\}', measured.stderr.decode(errors='replace'))
    if not matches:
        raise ValueError('No loudness measurement returned')
    loud = json.loads(matches[-1])
    true_peak = float(loud['input_tp'])
    if not math.isfinite(float(loud['input_i'])) or not math.isfinite(true_peak) or true_peak > args.max_true_peak:
        raise ValueError(f'Audio is silent/non-finite or exceeds true-peak ceiling: {true_peak}')
    result = {'passed': True, 'path': str(path), 'size': [video['width'], video['height']], 'fps': video['r_frame_rate'], 'frames': args.frames, 'seconds': video.get('duration', meta['format'].get('duration')), 'whole_decode': 'PASS', 'input_lufs': float(loud['input_i']), 'input_true_peak_dbtp': true_peak, 'audio_processing_applied': False, 'manual_checks_not_covered': ['copy and disclaimer accuracy', 'moving safezone and occlusion', 'character hands and matte', 'SFX audibility/listening', 'aesthetic owner approval', 'ad claim substantiation and real platform UI']}
    if args.same_video_as:
        reference = args.same_video_as.resolve()
        if not reference.is_file():
            raise ValueError(f'Reference not found: {reference}')
        original = moving_video(probe(reference, ffprobe))
        same = video_payload(path, video, ffmpeg) == video_payload(reference, original, ffmpeg)
        if not same:
            raise ValueError('Video payload changed: not a sound-only revision')
        result['video_payload_identical_to_reference'] = True
        result['reference'] = str(reference)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video', type=Path)
    parser.add_argument('--width', required=True, type=int)
    parser.add_argument('--height', required=True, type=int)
    parser.add_argument('--fps', required=True)
    parser.add_argument('--frames', required=True, type=int)
    parser.add_argument('--max-true-peak', type=float, default=-1.0)
    parser.add_argument('--same-video-as', type=Path)
    args = parser.parse_args()
    try:
        result = audit(args)
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError, ZeroDivisionError) as exc:
        print(json.dumps({'passed': False, 'error': str(exc)}, ensure_ascii=False))
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
