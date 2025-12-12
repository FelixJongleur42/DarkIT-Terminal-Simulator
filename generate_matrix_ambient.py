import argparse
import os
import numpy as np
from scipy import signal
from scipy.io import wavfile


def make_sine(freq, length, sr, phase=0.0):
    t = np.linspace(0, length, int(sr * length), endpoint=False)
    return np.sin(2 * np.pi * freq * t + phase)


def lfo(rate, length, sr, depth=1.0, wave='sine'):
    t = np.linspace(0, length, int(sr * length), endpoint=False)
    if wave == 'sine':
        return depth * np.sin(2 * np.pi * rate * t)
    return depth * signal.square(2 * np.pi * rate * t)


def bandpass(x, sr, low, high):
    ny = sr / 2
    lown = low / ny
    highn = high / ny
    b, a = signal.butter(3, [lown, highn], btype='band')
    return signal.lfilter(b, a, x)


def softclip(x):
    # gentle tanh soft clip
    return np.tanh(x)


def pan_stereo(mono, pan):
    # pan: -1 left, 0 center, 1 right
    left = np.cos((pan + 1) * np.pi / 4) * mono
    right = np.sin((pan + 1) * np.pi / 4) * mono
    return np.vstack([left, right]).T


def make_ambient(duration=312.0, sr=44100):
    n = int(duration * sr)
    out = np.zeros((n,))

    # base drones: a few detuned low sines
    freqs = [36.0, 45.0, 55.0]
    for i, f in enumerate(freqs):
        detune = f * (1 + (i - 1) * 0.002)
        mod = lfo(0.01 * (i + 1), duration, sr, depth=0.5)
        osc = make_sine(detune + 0.5 * mod, duration, sr, phase=np.random.rand() * 2 * np.pi)
        env = np.linspace(0.3, 0.9, n)  # slow fade up
        out += 0.6 * osc * env

    # high airy pad from filtered noise
    noise = np.random.normal(0, 1, n)
    airy = bandpass(noise, sr, 300.0, 1200.0)
    airy *= signal.tukey(n, 0.02) * 0.3
    out += airy

    # subtle rhythmic pulses (filtered noise) roughly every 2 seconds
    pulse = np.zeros(n)
    interval = int(sr * 2.0)
    for start in range(0, n, interval):
        length = int(sr * 0.6 + np.random.randint(0, int(sr * 0.4)))
        end = min(n, start + length)
        seg = np.random.normal(0, 1, end - start)
        seg = signal.lfilter(*signal.butter(2, 0.15), seg)
        pulse[start:end] += seg * np.hanning(end - start)
    pulse = bandpass(pulse, sr, 100.0, 800.0) * 0.18
    out += pulse

    # gentle stereo movement: create left and right with slight phase/pan shifts
    left = np.roll(out * 0.98, int(sr * 0.02))
    right = np.roll(out * 1.02, -int(sr * 0.018))

    stereo = np.vstack([left, right]).T

    # apply light global filtering and a final soft clip
    for ch in range(2):
        stereo[:, ch] = stereo[:, ch]

    stereo = softclip(stereo * 0.9)

    # normalize to int16
    maxv = np.max(np.abs(stereo))
    if maxv < 1e-9:
        maxv = 1.0
    stereo = stereo / maxv * 0.95
    stereo_int16 = np.int16(stereo * 32767)

    return sr, stereo_int16


def main():
    parser = argparse.ArgumentParser(description='Generate an ambient Matrix-style WAV')
    parser.add_argument('--duration', type=float, default=312.0, help='Duration in seconds (default 312 = 5m12s)')
    parser.add_argument('--out', type=str, default='output/matrix_ambient.wav', help='Output WAV path')
    args = parser.parse_args()

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    sr, data = make_ambient(duration=args.duration)
    wavfile.write(args.out, sr, data)
    print(f'WAV written: {args.out} ({args.duration}s, {sr} Hz)')


if __name__ == '__main__':
    main()
