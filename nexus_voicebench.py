"""Measure actual local PCM WAV signals. No speech recognition or subjective quality claim."""
import argparse
import json
import math
import struct
import wave
from pathlib import Path


def analyze_wav(path):
    path=Path(path)
    if not path.is_file() or path.stat().st_size > 32*1024*1024: raise ValueError('Bounded WAV file required')
    with wave.open(str(path),'rb') as w:
        channels, width, hz, frames=w.getnchannels(),w.getsampwidth(),w.getframerate(),w.getnframes()
        if width!=2 or channels not in (1,2) or not 8000<=hz<=48000 or not 1<=frames<=hz*120: raise ValueError('Require 16-bit PCM mono/stereo, 8–48 kHz, up to 120 seconds')
        raw=w.readframes(frames)
    if len(raw)!=frames*channels*2: raise ValueError('Truncated PCM data')
    square=peak=clipped=quiet=0; total=frames*channels
    for (x,) in struct.iter_unpack('<h',raw):
        a=abs(x); square+=x*x; peak=max(peak,a); clipped+=a>=32767; quiet+=a<=32
    return {'sample_rate_hz':hz,'channels':channels,'frames':frames,'duration_seconds':round(frames/hz,6),'peak_dbfs':round(20*math.log10(peak/32768),3) if peak else None,'rms_dbfs':round(20*math.log10(math.sqrt(square/total)/32768),3) if square else None,'clipped_sample_fraction':round(clipped/total,6),'near_zero_sample_fraction':round(quiet/total,6),'scope':'PCM signal measurements; not intelligibility, ASR, naturalness or latency'}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('wav',type=Path);a=p.parse_args();print(json.dumps(analyze_wav(a.wav),indent=2))
