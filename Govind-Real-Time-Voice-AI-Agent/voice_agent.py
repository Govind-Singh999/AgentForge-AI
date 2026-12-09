"""Local voice-command prototype with frame-based interruption and offline speech."""
import argparse
import json
import math
import queue
import shutil
import struct
import threading
import subprocess
import wave
from datetime import datetime
from pathlib import Path

RATE = 16000
FRAME = 320  # 20 ms, mono signed 16-bit little-endian PCM


def rms(frame):
    if len(frame) != FRAME * 2:
        raise ValueError('Expected exactly 20 ms of PCM16 mono at 16 kHz')
    values = struct.unpack('<320h', frame)
    return math.sqrt(sum(v*v for v in values) / FRAME)


class Segmenter:
    def __init__(self, threshold=700, onset=3, silence=12, maximum=500):
        if not (0 < threshold <= 32768 and 1 <= onset < maximum <= 500 and 1 <= silence < maximum):
            raise ValueError('Invalid VAD configuration')
        self.threshold, self.onset, self.silence, self.maximum = threshold, onset, silence, maximum
        self.reset()

    def reset(self):
        self.pending, self.active, self.quiet = [], False, 0

    def feed(self, frame):
        voiced = rms(frame) >= self.threshold
        if not self.active:
            if not voiced:
                self.pending.clear()
                return None, None
            self.pending.append(frame)
            if len(self.pending) >= self.onset:
                self.active = True
                return 'onset', None
            return None, None
        self.pending.append(frame)
        self.quiet = 0 if voiced else self.quiet + 1
        if self.quiet >= self.silence or len(self.pending) >= self.maximum:
            data = b''.join(self.pending)
            self.reset()
            return 'segment', data
        return None, None


class Speaker:
    def __init__(self, executable=None, spawn=subprocess.Popen):
        self.executable = executable or shutil.which('espeak-ng') or shutil.which('espeak')
        if not self.executable:
            raise RuntimeError('Install eSpeak NG or eSpeak separately')
        self.spawn, self.process = spawn, None

    def interrupt(self):
        p, self.process = self.process, None
        if p is None:
            return False
        if p.poll() is not None:
            p.wait()
            return False
        p.terminate()
        try:
            p.wait(timeout=0.5)
        except subprocess.TimeoutExpired:
            p.kill(); p.wait(timeout=1)
        return True

    def speak(self, text):
        if not isinstance(text, str) or not text.strip() or len(text) > 500:
            raise ValueError('Expected 1..500 characters')
        self.interrupt()
        self.process = self.spawn([self.executable, '--stdin'], stdin=subprocess.PIPE,
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            self.process.stdin.write(text.encode('utf-8'))
            self.process.stdin.close()
        except Exception:
            self.interrupt()
            raise

    def synthesize(self, text, path):
        if not isinstance(text, str) or not text.strip() or len(text) > 500:
            raise ValueError('Expected 1..500 characters')
        subprocess.run([self.executable, '-w', str(path), '--stdin'], input=text.encode(),
                       check=True, timeout=15, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


class VoskTranscriber:
    def __init__(self, model_path):
        from vosk import Model, KaldiRecognizer
        self.model, self.recognizer = Model(str(model_path)), KaldiRecognizer

    def __call__(self, pcm):
        rec = self.recognizer(self.model, RATE)
        if rec.AcceptWaveform(pcm):
            return json.loads(rec.Result()).get('text', '')
        return json.loads(rec.FinalResult()).get('text', '')


def response(text):
    text = ' '.join(text.casefold().split())
    if text in ('stop', 'quiet', 'be quiet'):
        return ''
    if text in ('hello', 'hi'):
        return 'Hello. I am your local voice assistant.'
    if text in ('time', 'what time is it'):
        return datetime.now().strftime('The local time is %H:%M.')
    return 'Available commands are hello, time, and stop.' if text else ''


class VoiceAgent:
    def __init__(self, speaker, transcribe, segmenter=None):
        self.speaker, self.transcribe = speaker, transcribe
        self.segmenter = segmenter or Segmenter()

    def feed(self, frame):
        event, pcm = self.segmenter.feed(frame)
        if event == 'onset':
            return {'event': event, 'interrupted': self.speaker.interrupt()}
        if event == 'segment':
            text = self.transcribe(pcm)
            reply = response(text)
            if reply:
                self.speaker.speak(reply)
            return {'event': event, 'text': text, 'reply': reply}
        return None


def live(model, speaker):
    import sounddevice as sd
    agent = VoiceAgent(speaker, VoskTranscriber(model))
    frames = queue.Queue(maxsize=100)
    dropped = threading.Event()
    def callback(indata, count, timing, status):
        if status:
            dropped.set()
        try:
            frames.put_nowait(bytes(indata))
        except queue.Full:
            dropped.set()
    try:
        with sd.RawInputStream(samplerate=RATE, blocksize=FRAME, channels=1, dtype='int16', callback=callback):
            while True:
                frame = frames.get()
                if dropped.is_set():
                    dropped.clear()
                    agent.segmenter.reset()
                    while True:
                        try: frames.get_nowait()
                        except queue.Empty: break
                    continue
                event = agent.feed(frame)
                if event:
                    print(json.dumps(event), flush=True)
    except KeyboardInterrupt:
        pass
    finally:
        speaker.interrupt()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='mode', required=True)
    synth = sub.add_parser('synthesize'); synth.add_argument('text'); synth.add_argument('wav', type=Path)
    mic = sub.add_parser('live'); mic.add_argument('--model', type=Path, required=True)
    args = p.parse_args()
    speaker = Speaker()
    if args.mode == 'synthesize':
        speaker.synthesize(args.text, args.wav)
        with wave.open(str(args.wav), 'rb') as f:
            print(json.dumps({'sample_rate': f.getframerate(), 'frames': f.getnframes(), 'channels': f.getnchannels()}))
    else:
        live(args.model, speaker)


if __name__ == '__main__':
    main()
