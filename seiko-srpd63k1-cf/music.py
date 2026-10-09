import sys, wave
import numpy as np

SR, DUR = 44100, 24.5
t = np.arange(int(SR * DUR)) / SR
out = np.zeros((len(t), 2))

def env(n, a, r):
    e = np.ones(n)
    a, r = int(a * SR), int(r * SR)
    e[:a] = np.linspace(0, 1, a)
    e[-r:] *= np.linspace(1, 0, r)
    return e

def add(sig, start, gain=1.0, pan=0.0):
    i = int(start * SR)
    sig = sig[: len(out) - i]
    out[i:i + len(sig), 0] += sig * gain * (1 - pan) ** 0.5
    out[i:i + len(sig), 1] += sig * gain * (1 + pan) ** 0.5

def pad(freqs, dur):
    n = int(dur * SR); tt = np.arange(n) / SR
    s = sum(np.sin(2 * np.pi * f * tt + np.sin(2 * np.pi * 0.3 * tt) * 0.4) +
            0.5 * np.sin(2 * np.pi * f * 1.003 * tt) for f in freqs)
    return s / len(freqs) * env(n, 0.8, 1.2)

def kick():
    n = int(0.45 * SR); tt = np.arange(n) / SR
    f = 110 * np.exp(-tt * 18) + 42
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 7)

def tick(hi=True):
    n = int(0.03 * SR); tt = np.arange(n) / SR
    return np.random.randn(n) * np.exp(-tt * 260) * 0.6 + np.sin(2 * np.pi * (4200 if hi else 3100) * tt) * np.exp(-tt * 300)

def hat():
    n = int(0.08 * SR); tt = np.arange(n) / SR
    return np.diff(np.random.randn(n + 1)) * np.exp(-tt * 70) * 0.25

np.random.seed(7)
# intro clock ticks (6 ticks/s like a mechanical seconds hand rhythm, kept sparse: 2/s)
for k in range(7):
    add(tick(k % 2 == 0), 0.2 + k * 0.5, 0.35, 0.3 if k % 2 else -0.3)

# chords: Am - F - C - G (Hz)
A, Fc, C, G = [220, 261.6, 329.6], [174.6, 220, 261.6], [196, 261.6, 329.6], [196, 246.9, 293.7]
prog = [(0.0, A, 3.4), (3.0, A, 4.0), (6.8, Fc, 3.6), (10.0, C, 3.4), (13.0, G, 3.2), (15.8, Fc, 3.4), (18.8, A, 5.7)]
for st, ch, du in prog:
    add(pad(ch, du), st, 0.22)
    add(pad([ch[0] / 2], du), st, 0.25)

# beat from 3.0 s at 100 bpm until 18.4 s
beat = 60 / 100
b = 3.0
k = 0
while b < 18.4:
    add(kick(), b, 0.9)
    add(hat(), b + beat / 2, 0.5, 0.4)
    if k % 2 == 1:
        add(tick(), b, 0.25, -0.4)
    b += beat; k += 1

# riser into end card + impact
n = int(1.6 * SR); tt = np.arange(n) / SR
riser = np.random.randn(n) * np.linspace(0, 1, n) ** 2 * 0.25
add(riser, 17.2, 0.6)
add(kick(), 18.8, 1.3)
n = int(3 * SR); tt = np.arange(n) / SR
add(np.sin(2 * np.pi * 55 * tt) * np.exp(-tt * 1.2), 18.8, 0.5)

# master: fade out, normalize
out *= np.clip((DUR - 0.2 - t) / 1.5, 0, 1)[:, None]
out /= np.abs(out).max() * 1.12
pcm = (out * 32767).astype('<i2')
with wave.open(sys.argv[1], 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes(pcm.tobytes())
