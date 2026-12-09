import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import Mock
from voice_agent import FRAME, Segmenter, Speaker, VoiceAgent, response, rms

LOUD = struct.pack('<320h', *([1800]*FRAME))
QUIET = bytes(FRAME*2)


class Tests(unittest.TestCase):
    def test_rms(self):
        self.assertEqual(rms(LOUD), 1800)
        self.assertEqual(rms(QUIET), 0)

    def test_invalid_frame(self):
        with self.assertRaises(ValueError): rms(b'x')

    def test_config(self):
        with self.assertRaises(ValueError): Segmenter(onset=0)

    def test_short_noise(self):
        s = Segmenter()
        self.assertEqual(s.feed(LOUD), (None,None))
        self.assertEqual(s.feed(QUIET), (None,None))
        self.assertFalse(s.active)

    def test_onset_and_endpoint(self):
        s = Segmenter()
        for _ in range(2): self.assertEqual(s.feed(LOUD), (None,None))
        self.assertEqual(s.feed(LOUD), ('onset',None))
        for _ in range(11): self.assertEqual(s.feed(QUIET), (None,None))
        event, pcm = s.feed(QUIET)
        self.assertEqual(event,'segment'); self.assertEqual(pcm,LOUD*3+QUIET*12)
        self.assertFalse(s.active)

    def test_maximum(self):
        s = Segmenter(maximum=5, silence=2)
        for _ in range(4): s.feed(LOUD)
        self.assertEqual(s.feed(LOUD), ('segment', LOUD*5))

    def test_reset(self):
        s = Segmenter()
        for _ in range(3): s.feed(LOUD)
        s.reset(); self.assertFalse(s.active); self.assertEqual(s.pending,[])

    def test_interruption_and_reply(self):
        speaker = Mock(); speaker.interrupt.return_value = True
        transcribe = Mock(return_value='hello')
        a = VoiceAgent(speaker, transcribe)
        for _ in range(2): self.assertIsNone(a.feed(LOUD))
        self.assertEqual(a.feed(LOUD), {'event':'onset','interrupted':True})
        speaker.interrupt.assert_called_once(); transcribe.assert_not_called()
        for _ in range(11): a.feed(QUIET)
        self.assertEqual(a.feed(QUIET)['text'],'hello')
        speaker.speak.assert_called_once_with(response('hello'))
        transcribe.assert_called_once_with(LOUD*3+QUIET*12)

    def test_stop_command(self):
        speaker = Mock(); a = VoiceAgent(speaker, lambda _: 'stop')
        for frame in [LOUD]*3+[QUIET]*12: a.feed(frame)
        speaker.interrupt.assert_called_once(); speaker.speak.assert_not_called()

    def test_empty_command(self): self.assertEqual(response(''), '')

    def test_no_shell_command(self):
        self.assertIn('Available commands', response('delete all files'))

    def test_real_process_cancel(self):
        speaker = Speaker(executable=sys.executable)
        p = subprocess.Popen([sys.executable,'-c','import time; time.sleep(30)'])
        speaker.process = p
        try:
            self.assertTrue(speaker.interrupt()); self.assertIsNotNone(p.poll())
            self.assertFalse(speaker.interrupt())
        finally:
            if p.poll() is None: p.kill(); p.wait()

    @unittest.skipUnless(shutil.which('espeak-ng') or shutil.which('espeak'), 'speech runtime not installed')
    def test_actual_speech_wav(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'speech.wav'; Speaker().synthesize('Hello from a synthetic voice test.',path)
            with wave.open(str(path),'rb') as f:
                self.assertGreater(f.getnframes(),1000)
                self.assertEqual(f.getnchannels(),1)
                self.assertTrue(any(f.readframes(f.getnframes())))

    def test_text_limit(self):
        speaker = Speaker(executable=sys.executable)
        with self.assertRaises(ValueError): speaker.speak('x'*501)
