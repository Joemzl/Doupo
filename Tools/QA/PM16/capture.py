"""Record a UE training run without playing sound on the desktop. Python 3.10+."""
import argparse
from collections import Counter
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import time

import numpy as np
from scipy import signal
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parents[3]
CLIPS = ROOT / 'Saved/AudioLab/Waves'
SAVED = ROOT / 'Saved/M1'
RATE = 48000
CUE = re.compile(r'\[\s*(\d+)\]LogTemp: Verbose: M1Audio cue=(\w+) gain=([.\d]+) pitch=([.\d]+)')
EVENT = re.compile(r'\[\s*(\d+)\]LogTemp: Display: M1Event .+?event=(\w+) action=(\w+) .+? frame=(\d+)')
ONSETS = {'Dodge': 'Evade', 'Pull': 'Gather', 'Burst': 'Charge',
          'Punch1': 'Sleeve', 'Punch2': 'Sleeve', 'Punch3': 'Sleeve'}
HITS = {'Punch1': 'Tap', 'Punch2': 'Hook', 'Punch3': 'Strike', 'Pull': 'Catch', 'Burst': 'Burst'}


@dataclass(frozen=True)
class Cue:
    frame: int
    name: str
    gain: float
    pitch: float


def check(ok, message):
    if not ok:
        raise ValueError(message)


def parse(log, tour, fps):
    # UE's prefix frame number wraps every 1000 ticks. Pair each audio cue with its
    # closest logged simulation event instead of relying on wall time or a fixed warm-up.
    show = 1 if tour else 3
    frames = round((22 if tour else 15.2) * fps)
    expected = f'M1Result PASS tutorial=1 free={show} rounds={2 if tour else 5} frames={frames}'
    check(expected in log and 'M1Audio clips=13 ambient=1' in log, 'Missing result or audio assets')
    check(log.count('M1Assets environment=1 target=1 skin=1 animations=8 effects=4 line=1 wave=1') == 1,
          'Missing scene, character or effects')
    check(log.count('M1Travel left=1 right=1 back=1') == 1 and log.count('M1Travel left=') == 1,
          'Missing directional movement clips')
    events = []
    sources = []
    resets = []
    required = []
    for index, line in enumerate(log.splitlines()):
        if found := CUE.search(line):
            sources.append((index, found.groups()))
        if found := EVENT.search(line):
            tick, kind, move, frame = found.groups()
            frame = int(frame)
            if kind == 'Reset':
                resets.append(frame)
            if frame > 0:
                events.append((index, int(tick), frame))
            name = (ONSETS.get(move) if kind == 'Start' else HITS.get(move) if kind == 'Hit'
                    else 'Slide' if kind == 'PullStart' else 'Complete' if kind == 'Chain' else None)
            if name:
                required.append((frame, name))
    check(len(resets) == (2 if tour else 5) and resets[0] == 0, 'Reset count mismatch')
    check(events and sources and required, 'No timed input, hit or sound events')
    check(len({(tick - frame) % 1000 for _, tick, frame in events}) == 1, 'Frame timestamps drifted')
    cues = []
    for index, (tick, key, gain, pitch) in sources:
        _, anchor, base = min(events, key=lambda row: abs(row[0] - index))
        frame = base + (int(tick) - anchor + 500) % 1000 - 500
        check(0 <= frame < frames and (not cues or cues[-1].frame <= frame), 'Out-of-sequence cue')
        cues.append(Cue(frame, key, float(gain), float(pitch)))
    check([(c.frame, c.name) for c in cues if c.name != 'Step'] == required, 'Cues differ from gameplay events')
    check(sum(c.name == 'Step' for c in cues) > 0, 'No footsteps')
    check(sum(c.name == 'Complete' for c in cues) == 1 + show, 'Missing combo')
    return frames, cues, resets


def wave(name):
    check(name == 'Moonlit' or name in {*ONSETS.values(), *HITS.values(), 'Slide', 'Complete', 'Step'},
          'Unrecognized sound name')
    rate, data = wavfile.read(CLIPS / f'SW_{name}.wav')
    check(rate == RATE and data.dtype == np.int16, 'Unexpected PCM format')
    return data.astype(np.float64) / 32768


def mix(output, frames, fps, cues, resets):
    n = round(frames * RATE / fps)
    bed = wave('Moonlit')
    check(bed.ndim == 2 and len(bed) >= n, 'Unexpected ambience length')
    buf = bed[:n] * .21
    fade = round(.7 * RATE)
    buf[:fade] *= np.linspace(0., 1., fade)[:, None]
    for cue in cues:
        start = round(cue.frame * RATE / fps)
        data = wave(cue.name)
        check(data.ndim == 1 and .4 < cue.pitch < 2 and 0 < cue.gain <= 1, 'Invalid cue')
        if cue.pitch != 1:
            data = signal.resample_poly(data, 1000, round(1000 * cue.pitch))
        end = min([n, start + len(data)] + [round(r * RATE / fps) for r in resets if r > cue.frame])
        tail = data[:end-start].copy()
        if len(tail) != len(data):
            k = min(len(tail), round(.005 * RATE))
            tail[-k:] *= np.linspace(1., 0., k)
        buf[start:end] += cue.gain * tail[:, None]
    buf[-RATE//4:] *= np.linspace(1., 0., RATE//4)[:, None]
    peak = np.max(np.abs(buf))
    check(np.isfinite(buf).all() and peak > .05, 'Silent or corrupt render')
    buf *= min(.88 / peak, 1.5)
    wavfile.write(output, RATE, np.round(buf * 32767).astype(np.int16))
    return round(float(20 * np.log10(np.max(np.abs(buf)))), 2)


def capture(args, out):
    engine = args.engine / 'Binaries/Win64/UnrealEditor-Cmd.exe'
    log = out / 'Run.log'
    cmd = [str(engine), str(ROOT / 'Doupo.uproject'), '-game', '-NoSplash', '-NoLiveCoding',
           '-unattended', '-nop4', '-NoRestoreOpenAssets', '-windowed', '-RenderOffscreen',
           '-NoScreenMessages', '-ForceRes', f'-ResX={args.width}', f'-ResY={args.height}',
           '-M1Volume=0', '-M1Replay', '-M1Movie', '-usefixedtimestep', f'-fps={args.fps}',
           '-NoVSync', '-stdout', f'-abslog={log}', '-LogCmds=LogTemp Verbose']
    if not args.standard:
        cmd += ['-M1Tour']
    if args.practice:
        cmd += ['-M1Practice']
    start = time.time_ns()
    with (out / 'Console.txt').open('wb') as stream:
        subprocess.run(cmd, cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT, check=True)
    check(log.stat().st_mtime_ns >= start, 'Missing current run log')
    return start, log.read_text(encoding='utf-8-sig', errors='replace')


def verify_frames(start, count, width, height):
    for frame in range(count):
        path = SAVED / 'Frames' / f'M1_{frame:05d}.png'
        check(path.stat().st_mtime_ns >= start, f'Stale frame {frame}')
        with path.open('rb') as stream:
            header = stream.read(24)
        check(header[:8] == b'\x89PNG\r\n\x1a\n' and struct.unpack('>II', header[16:]) == (width, height),
              f'Bad frame or resolution at {frame}')


def timeline(log, name):
    """Retain game events for review without local paths or engine metadata."""
    rows = []
    for line in log.splitlines():
        if 'Display: M1Event ' not in line:
            continue
        row = dict(re.findall(r'(\w+)=([^\s]+)', line))
        rows.append({**{k: int(row[k]) for k in ('round', 'frame', 'hits', 'damage')},
                     **{k: float(row[k]) for k in ('d', 't', 'real', 'qi')},
                     'event': row['event'], 'action': row['action']})
    if name == 'Practice':
        first = [r for r in rows if r['round'] == 1]
        # Verify two deliberate failures before the first success in one unbroken lesson.
        events = [r['event'] for r in first if r['event'] in ('Break', 'Arrive', 'Interrupted', 'Chain')]
        check(events == ['Break', 'Arrive', 'Interrupted', 'Arrive', 'Chain'], 'Wrong recovery route')
        stages = list(map(int, re.findall(r'Display: M1Lesson step=(\d+)', log)))
        check(stages == [2, 3, 4, 5, 4, 5, 6, 0], 'Did not return to pull after the timeout')
    completed = [(r['hits'], r['damage']) for r in rows if r['event'] == 'Chain']
    expected = [(7, 240) if name == 'Practice' else (5, 185)] + [(2, 85)] * (3 if name == 'Standard' else 1)
    check(completed == expected, 'Wrong chain totals')
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--engine', type=Path, default=Path('D:/Softwares/Epic Game/UE_5.8/Engine'))
    parser.add_argument('--fps', choices=(30, 60), type=int, default=30)
    parser.add_argument('--width', type=int, default=1920)
    parser.add_argument('--height', type=int, default=1080)
    route = parser.add_mutually_exclusive_group()
    route.add_argument('--standard', action='store_true', help='Record one tutorial and three free practice runs')
    route.add_argument('--practice', action='store_true', help='Break the streak, miss a follow-up and recover before F5')
    args = parser.parse_args()
    check(all(320 <= n <= 4096 and n % 2 == 0 for n in (args.width, args.height)), 'Use even dimensions')
    check(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'Requires local ffmpeg and ffprobe')
    name = 'Standard' if args.standard else 'Practice' if args.practice else 'Tour'
    out = SAVED / f'{name}-{args.fps}'
    out.mkdir(parents=True, exist_ok=True)
    revision = ['git', 'rev-parse', 'HEAD']
    inputs = ['git', 'status', '--porcelain', '--', 'Config', 'Source', 'Content', 'Doupo.uproject',
              'data', 'SourceArt/Audio/HillCourt', 'Tools/QA/PM16']
    commit = subprocess.check_output(revision, cwd=ROOT, text=True).strip()
    changes = subprocess.check_output(inputs, cwd=ROOT)
    subprocess.run([sys.executable, '-I', str(ROOT / 'SourceArt/Audio/HillCourt/mix.py')], check=True)
    start, log = capture(args, out)
    count, cues, resets = parse(log, not args.standard, args.fps)
    events = timeline(log, name)
    verify_frames(start, count, args.width, args.height)
    pcm = out / 'Training.wav'
    peak = mix(pcm, count, args.fps, cues, resets)
    video = out / 'Training.mp4'
    subprocess.run(['ffmpeg', '-hide_banner', '-v', 'error', '-y', '-framerate', str(args.fps),
                    '-start_number', '0', '-i', str(SAVED / 'Frames/M1_%05d.png'), '-i', str(pcm),
                    '-t', f'{count / args.fps:.6f}', '-c:v', 'libx264', '-preset', 'fast', '-crf', '16',
                    '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', str(video)],
                   check=True)
    probe = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-show_streams', '-of', 'json', str(video)]))
    picture, sound = probe['streams']
    check(int(picture['nb_frames']) == count and picture['codec_name'] == 'h264', 'Encoded frames missing')
    check(sound['codec_name'] == 'aac' and int(sound['sample_rate']) == RATE and sound['channels'] == 2,
          'Encoded audio missing')
    check(abs(float(sound['duration']) - count / args.fps) < .025, 'Duration mismatch')
    check(subprocess.check_output(revision, cwd=ROOT, text=True).strip() == commit and
          subprocess.check_output(inputs, cwd=ROOT) == changes, 'Checkout changed while recording')
    report = {'video': video.name, 'sha256': hashlib.sha256(video.read_bytes()).hexdigest(),
              'commit': commit, 'modified_input_paths': len(changes.splitlines()),
              'log_sha256': hashlib.sha256((out / 'Run.log').read_bytes()).hexdigest(),
              'source': 'UE offscreen frames and synchronized source PCM, not speaker capture',
              'fps': args.fps, 'frames': count, 'seconds': count / args.fps,
              'width': args.width, 'height': args.height, 'reset_frames': resets,
              'counts': Counter(c.name for c in cues), 'mix_peak_dbfs': peak,
              'sounds': [vars(cue) for cue in cues], 'route': name, 'events': events}
    (out / 'Recording.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print('Verified:', video, report['seconds'], 'seconds,', count, 'frames,', len(cues), 'sounds')


if __name__ == '__main__':
    main()
