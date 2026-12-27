"""Rebuild M1 sound cues from the two original Sound recordings, without engine tools."""
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile


HERE = Path(__file__).resolve().parent
OUTPUT = HERE.parents[2] / 'Saved/AudioLab/Waves'
OUTPUT.mkdir(parents=True, exist_ok=True)
RATE = 48000


def source(name):
    rate, wave = wavfile.read(HERE / name)
    assert rate == RATE and wave.dtype == np.int16 and wave.shape[1] == 2
    return wave.astype(np.float64) / 32768


def clean(x, hz):
    return signal.sosfilt(signal.butter(2, hz, btype='highpass', fs=RATE, output='sos'), x, axis=0)


def level(x, db=0):
    peak = np.max(np.abs(x))
    assert peak > 1e-7
    return x * (10 ** (db / 20) / peak)


def cut(start, end, speed=1, fade=.003, tail=.045, reverse=False):
    x = effects[round(start * RATE):round(end * RATE)].copy()
    if reverse:
        x = x[::-1].copy()
    if speed != 1:
        x = signal.resample_poly(x, 100, round(speed * 100))
    n = min(len(x)//2, round(RATE * fade))
    x[:n] *= np.linspace(0, 1, n)
    n = min(len(x)//2, round(RATE * tail))
    x[-n:] *= np.linspace(1, 0, n)
    return level(x)


def layer(*tracks):
    buf = np.zeros(max(round(delay * RATE) + len(x) for delay, gain, x in tracks))
    for delay, gain, x in tracks:
        offset = round(delay * RATE)
        buf[offset:offset + len(x)] += gain * x
    return buf


def write(name, x, db):
    x = level(x, db)
    assert np.isfinite(x).all() and np.max(np.abs(x)) < 1
    data = np.round(x * 32767).astype(np.int16)
    wavfile.write(OUTPUT / ('SW_' + name + '.wav'), RATE, data)
    print('%-12s %4d ms, peak %+5.1f, rms %+5.1f dB' %
          (name, round(1000 * len(x) / RATE), db, 20 * np.log10(np.std(x))))


# Blend across a one-second overlap; preserve sample continuity at the wrap point.
field = clean(source('NightCourt.wav'), 95)
n = RATE
a = np.linspace(0, np.pi / 2, n)[:, None]
seam = field[-n:] * np.cos(a) + field[:n] * np.sin(a)
bed = np.vstack((seam, field[n:-n]))
assert np.max(abs(bed[-1] - bed[0])) < .005
write('Moonlit', np.tanh(bed * 180), -6)

effects = clean(source('TrainingFoley.wav').mean(axis=1), 38)
cloth = cut(.065, .61)
air = cut(1.555, 1.91)
wood = cut(4.49, 4.94, fade=.001)
deep = cut(7.49, 7.94, fade=.001)
click = cut(10.475, 10.91)
spark = cut(16.13, 17.88, fade=.02, tail=.22)
gust = cut(3, 3.97)
chip = cut(15.007, 15.26)
write('Sleeve', layer((0, .75, cloth), (.097, .32, air)), -9)
write('Evade', layer((0, 1, gust), (.032, .33, cloth)), -7)
write('Step', layer((0, .35, cut(11.84, 12.05, 1.2)), (.011, .6, cut(7.49, 7.72, 1.58)),
                    (.02, .23, chip)), -11)
write('Tap', layer((0, 1, wood), (.005, .36, chip)), -5)
write('Hook', layer((0, 1, deep), (.002, .48, click)), -5)
write('Strike', layer((0, 1, cut(4.49, 4.99, .79)), (.004, .57, click),
                      (.015, .26, gust)), -4)
write('Gather', layer((0, 1, cut(3.03, 3.71, 1.87, reverse=True)),
                      (0, .27, cut(16.28, 16.92, 1.75, reverse=True))), -9)
write('Slide', layer((0, .72, cut(11.94, 12.38, 2.2)), (0, 1, air)), -9)
write('Catch', layer((0, .72, click), (0, .58, cut(7.49, 7.84, 1.5))), -7)
write('Charge', layer((0, .65, cut(.12, .52, 1.41, reverse=True)),
                      (0, .74, cut(12.55, 13.45, 3.18))), -9)
write('Burst', layer((0, 1, cut(13.49, 14.9)), (.001, .67, wood), (.009, .39, click),
                     (.021, .45, cut(7.49, 8.02, .69))), -3)
write('Complete', spark, -10)
