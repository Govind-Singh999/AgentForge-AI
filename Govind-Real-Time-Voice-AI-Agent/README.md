# Govind Real-Time Voice AI Agent | Local Speech & Interruptible Playback

**GOVIND AI LABS — Govind Singh Kushwah**

Independent local-first voice-command prototype with 20 ms PCM frame processing, energy-based voice activity detection, speech-onset cancellation, optional local Vosk transcription and eSpeak speech output. No mandatory paid API. The current assistant uses deterministic commands, not a generative LLM or native speech-to-speech model.

## Quick start

Python 3.10+; install eSpeak NG or eSpeak separately, with its executable on PATH. On Debian/Ubuntu, `sudo apt install espeak-ng` is one option. On Windows, install a compatible executable separately. Windows setup is untested.

```sh
python voice_agent.py synthesize "Hello from a local voice assistant." demo.wav
python -m unittest discover -s tests -v
```

Optional microphone mode (not validated here): use a Python version supported by Vosk, such as Python 3.11, install the optional dependencies and download a compatible local Vosk model from https://alphacephei.com/vosk/models after checking its license. Use headphones to limit echo and explicitly consent to microphone use before starting.

```sh
python -m pip install -r requirements-live.txt
python voice_agent.py live --model models/YOUR_MODEL_DIRECTORY
```

Say `hello`, `time`, or `stop`; Ctrl+C exits. No automatic microphone start or recording to disk. The CLI prints recognized text and replies locally. The local model must be installed separately. Optional dependencies are version selections, not a verified lockfile.

## Architecture

```mermaid
flowchart LR
 A[20 ms microphone PCM frames] --> B[Energy-based segmenter]
 B -->|Speech onset| C[Terminate active speech process]
 B -->|Utterance end| D[Optional Vosk transcription]
 D --> E[Local command dispatcher]
 E --> F[eSpeak speech subprocess]
```

Default onset is three consecutive above-threshold frames (60 ms of input), with 12 quiet frames (240 ms) for segmentation and a 10 second segment cap. These are configuration values, not measured end-to-end latency. Onset triggers cancellation before transcription. Cancellation terminates the active child process, waits briefly, then kills it if necessary. A bounded microphone queue resets segmentation on detected overflow. No shell commands are exposed to recognized speech.

## Validation — 2026-12-09

Linux / Python 3.13.5 / eSpeak 1.48.15: 14 tests passed, zero failures or skips. Actual eSpeak synthesis produced nonempty mono PCM WAV, 22050 Hz; the separate demo CLI emitted the metadata in RUNTIME_REPORT.json. Tests exercise synthetic PCM onset, silence, maximum segment length, interruption, command handling and real subprocess termination. Transcription in controller tests uses a mock. Microphone, Vosk model inference, actual speaker playback, acoustic interruption, Windows and end-to-end latency were not tested. See TEST_REPORT.txt.

## Limitations and responsible use

This is an utterance-based voice-command prototype, not full-duplex conversational AI. The VAD is an RMS threshold, not a learned speech classifier. It can trigger on noise or its own speaker; no echo cancellation. Recognition runs synchronously, so slow recognition can delay handling new frames. The process termination test uses a real Python child, not audible playback. The live mode is optional and requires hardware, PortAudio and compatible dependency versions. No LLM, multi-agent autonomy, phone integration, speaker identification or wake-word engine. Use only authorized microphone input; no hidden recording. Do not use for critical commands.

## License and attribution

Original implementation with AI assistance, MIT. [Vosk API](https://github.com/alphacep/vosk-api/blob/master/COPYING) Apache-2.0 and [python-sounddevice](https://github.com/spatialaudio/python-sounddevice/blob/master/LICENSE) MIT license files reviewed. [eSpeak NG](https://github.com/espeak-ng/espeak-ng/blob/master/COPYING) GPL-3.0 license reviewed; installed legacy eSpeak is GPL-3.0-or-later per system package copyright. Speech executables are invoked separately and not bundled; third-party model weights and native dependencies have their own licenses. No LiveKit or Pipecat integration or upstream source copied. No affiliation claimed. Proprietary OMEGA source and data excluded.

## Contributing

Use synthetic PCM and consented test inputs. Add tests for latency, audio overflow, echo handling, and model errors. Do not submit private recordings.

Search focus: local voice assistant, real-time voice AI, speech recognition, Vosk, eSpeak, voice activity detection, barge-in, interruption control, offline speech, Python, open source. Generative AI conversation is a future extension.

## GOVIND AI LABS portfolio

Local speech synthesis and interruptible audio processing. Vosk and microphone operation remain unverified. Explore related public prototypes and evidence in the [GOVIND AI LABS project directory](../PORTFOLIO.md). Maintained by Govind Singh Kushwah with AI assistance.
