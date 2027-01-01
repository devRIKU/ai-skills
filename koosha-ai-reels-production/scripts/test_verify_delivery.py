"""Offline metadata fixtures, command checks, and real synthetic-media tests.

Fixtures are test data, not measured client media. Integration tests generate
local signals in a temporary directory and remove them after the suite.
"""
import argparse
from copy import deepcopy
from fractions import Fraction
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from verify_delivery import audit, moving_video, validate_video

FIXTURE = {'streams': [{'index': 0, 'codec_type': 'video', 'codec_name': 'h264', 'width': 1080, 'height': 1920, 'r_frame_rate': '30/1', 'nb_read_frames': '600', 'duration': '20.000000', 'disposition': {'attached_pic': 0}}], 'format': {'duration': '20.000000'}}

class MetadataTests(unittest.TestCase):
    def test_valid_contract(self):
        self.assertEqual(validate_video(FIXTURE, 1080, 1920, Fraction(30), 600)['index'], 0)

    def test_wrong_size_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Resolution mismatch'):
            validate_video(FIXTURE, 720, 1280, Fraction(30), 600)

    def test_wrong_frame_count_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Frame count mismatch'):
            validate_video(FIXTURE, 1080, 1920, Fraction(30), 599)

    def test_cover_is_not_moving_video(self):
        meta = deepcopy(FIXTURE)
        cover = deepcopy(meta['streams'][0])
        cover['index'] = 1
        cover['disposition']['attached_pic'] = 1
        meta['streams'].insert(0, cover)
        self.assertEqual(moving_video(meta)['index'], 0)

    def test_nonfinite_duration_rejected(self):
        meta = deepcopy(FIXTURE)
        meta['streams'][0]['duration'] = 'nan'
        with self.assertRaisesRegex(ValueError, 'Duration mismatch'):
            validate_video(meta, 1080, 1920, Fraction(30), 600)

    def test_wrong_duration_rejected(self):
        meta = deepcopy(FIXTURE)
        meta['streams'][0]['duration'] = '19.0'
        with self.assertRaisesRegex(ValueError, 'Duration mismatch'):
            validate_video(meta, 1080, 1920, Fraction(30), 600)

class CommandSafetyTests(unittest.TestCase):
    def test_audit_blocks_network_and_decode_errors(self):
        meta = deepcopy(FIXTURE)
        meta['streams'].append({'index': 1, 'codec_type': 'audio'})
        commands = []
        def fake_run(command):
            commands.append(command)
            return subprocess.CompletedProcess(command, 0, b'', b'{"input_i":"-20", "input_tp":"-3"}\nprogress')
        args = argparse.Namespace(video=Path(__file__), width=1080, height=1920,
                                  fps='30', frames=600, max_true_peak=-1.0, same_video_as=None)
        with patch('verify_delivery.shutil.which', side_effect=lambda name: name), \
             patch('verify_delivery.probe', return_value=meta), \
             patch('verify_delivery.run', side_effect=fake_run):
            audit(args)
        for command in commands:
            self.assertIn('-protocol_whitelist', command)
            self.assertEqual(command[command.index('-protocol_whitelist') + 1], 'file,pipe')
        self.assertIn('-xerror', commands[0])


@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),
                     'FFmpeg and ffprobe are required for integration tests')
class MediaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='delivery-qa-')
        cls.addClassCleanup(cls.temp.cleanup)
        cls.root = Path(cls.temp.name)
        cls.script = Path(__file__).with_name('verify_delivery.py')
        cls.good = cls.root / 'good.mp4'
        cls.silent = cls.root / 'silent.mp4'
        cls.changed = cls.root / 'changed.mp4'
        for path, color, audio in [(cls.good, 'blue', 'sine=frequency=440:sample_rate=48000'),
                                   (cls.silent, 'blue', 'anullsrc=r=48000:cl=mono'),
                                   (cls.changed, 'red', 'sine=frequency=440:sample_rate=48000')]:
            subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-nostdin',
                            '-f', 'lavfi', '-i', f'color=c={color}:s=64x96:r=10:d=1',
                            '-f', 'lavfi', '-i', audio, '-t', '1', '-c:v', 'libx264',
                            '-threads', '1', '-pix_fmt', 'yuv420p', '-c:a', 'aac', str(path)],
                           check=True, capture_output=True)
        cls.no_audio = cls.root / 'no-audio.mp4'
        subprocess.run(['ffmpeg', '-v', 'error', '-i', str(cls.good), '-an', '-c:v', 'copy',
                        str(cls.no_audio)], check=True, capture_output=True)

    def cli(self, path, *extra):
        result = subprocess.run([sys.executable, '-B', str(self.script), str(path),
                                 '--width', '64', '--height', '96', '--fps', '10',
                                 '--frames', '10', *extra], capture_output=True, text=True)
        return result.returncode, json.loads(result.stdout)

    def test_real_decode_and_true_peak(self):
        code, data = self.cli(self.good)
        self.assertEqual(code, 0, data)
        self.assertEqual(data['whole_decode'], 'PASS')
        self.assertLessEqual(data['input_true_peak_dbtp'], -1)
        self.assertFalse(data['audio_processing_applied'])
        self.assertTrue(data['manual_checks_not_covered'])

    def test_real_wrong_size(self):
        code, data = self.cli(self.good, '--width', '128')
        self.assertEqual(code, 1)
        self.assertIn('Resolution mismatch', data['error'])

    def test_real_silence_rejected(self):
        code, data = self.cli(self.silent)
        self.assertEqual(code, 1)
        self.assertIn('silent/non-finite', data['error'])

    def test_real_missing_audio_rejected(self):
        code, data = self.cli(self.no_audio)
        self.assertEqual(code, 1)
        self.assertIn('audio stream is missing', data['error'])

    def test_real_true_peak_ceiling(self):
        code, data = self.cli(self.good, '--max-true-peak', '-60')
        self.assertEqual(code, 1)
        self.assertIn('true-peak ceiling', data['error'])

    def test_real_same_video(self):
        code, data = self.cli(self.good, '--same-video-as', str(self.good))
        self.assertEqual(code, 0, data)
        self.assertTrue(data['video_payload_identical_to_reference'])

    def test_real_changed_video_rejected(self):
        code, data = self.cli(self.good, '--same-video-as', str(self.changed))
        self.assertEqual(code, 1)
        self.assertIn('Video payload changed', data['error'])

    def test_nonfinite_ceiling_rejected(self):
        code, data = self.cli(self.good, '--max-true-peak', 'nan')
        self.assertEqual(code, 1)
        self.assertIn('finite', data['error'])


if __name__ == '__main__':
    unittest.main()
