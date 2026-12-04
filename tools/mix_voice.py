"""Lay the narration WAVs (cue_00.wav ...) on the demo video at the cue start times and mux.
    python tools/mix_voice.py <video.mp4> <wav folder> <timing.json> <out.mp4>
timing.json comes from the recorder (starts[] in seconds); each cue starts 0.3 s after its segment."""
import json, subprocess, sys
from pathlib import Path

video, wavdir, timing, out = sys.argv[1:5]
starts = json.load(open(timing))['starts']
wavs = sorted(Path(wavdir).glob('cue_*.wav'))
assert len(wavs) == len(starts), f'{len(wavs)} wavs for {len(starts)} cues'
args = ['ffmpeg', '-y', '-i', video]
flt = []
for i, (w, t) in enumerate(zip(wavs, starts)):
    args += ['-i', str(w)]
    ms = int((t + 0.3) * 1000)
    flt.append(f'[{i + 1}:a]aresample=48000,adelay={ms}|{ms}[a{i}]')
mix = ''.join(f'[a{i}]' for i in range(len(wavs)))
flt.append(f'{mix}amix=inputs={len(wavs)}:normalize=0,loudnorm=I=-16:TP=-1.5[a]')
args += ['-filter_complex', ';'.join(flt), '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-shortest', out]
subprocess.run(args, check=True)
print('->', out)
