"""The score: a held bed with a quiet pulse under the cuts.

The film is faster now, so the sound has a heartbeat: a soft low thump on a 112 BPM grid
from the index to the end card, a paper swipe on every whip, a sub impact where the mark
lands and where the film ends. Still no risers, no drum kit, no filter sweeps — the pulse is
a taiko more than a kick, and it sits well under the bed. Written with numpy, 48 kHz stereo.
"""
from __future__ import annotations

import math
import wave
from pathlib import Path

import numpy as np

import film

SR = 48000
BPM = 112.0
OUT = Path(__file__).resolve().parent / "out"
OUT.mkdir(exist_ok=True)


def raised(n, attack, release, sr=SR):
    """Raised-cosine in/out so every tone starts and stops without a click."""
    env = np.ones(n)
    a, r = int(attack * sr), int(release * sr)
    if a:
        env[:a] = 0.5 - 0.5 * np.cos(np.linspace(0, math.pi, a))
    if r:
        env[-r:] *= 0.5 + 0.5 * np.cos(np.linspace(0, math.pi, r))
    return env


def tone(n, freq, amp=1.0, attack=2.0, release=2.0, detune=0.0, phase=0.0, sr=SR):
    t = np.arange(n) / sr
    f = freq * (1 + detune)
    sig = np.sin(2 * math.pi * f * t + phase) + 0.18 * np.sin(2 * math.pi * 2 * f * t + phase)
    return sig * raised(n, attack, release) * amp


def bed(dur, sections):
    """sections: (start, end, [(freq, amp), ...]) — chords crossfaded, not cut.

    Each voice is two copies a few cents apart, which beat slowly against each other: that
    is what stops a hold like this sounding like a test tone.
    """
    n = int(dur * SR)
    out = np.zeros(n)
    rng = np.random.default_rng(11)
    for start, end, voices in sections:
        i0, i1 = int(start * SR), min(n, int(end * SR))
        if i1 <= i0:
            continue
        seg = np.zeros(i1 - i0)
        span = min(3.0, max(0.4, (end - start) / 3))
        for freq, amp in voices:
            phase = float(rng.uniform(0, 2 * math.pi))
            for detune in (-0.0016, 0.0016):
                seg += tone(i1 - i0, freq, amp / 2, attack=span, release=span,
                            detune=detune, phase=phase)
        out[i0:i1] += seg
    return out


def impact(dur, freq=58.0, glide=0.78, decay=2.1, amp=0.9):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = freq * (glide + (1 - glide) * np.exp(-t / 0.35))
    phase = 2 * math.pi * np.cumsum(f) / SR
    sig = np.sin(phase) * np.exp(-t / decay)
    click = np.random.default_rng(4).normal(0, 1, n) * np.exp(-t / 0.02) * 0.06
    return (sig + click) * amp


def tick(amp=0.10):
    """A small wooden tick: a short sine with a fast decay, plus a hint of noise."""
    n = int(0.09 * SR)
    t = np.arange(n) / SR
    body = np.sin(2 * math.pi * 780 * t) * np.exp(-t / 0.012)
    body += 0.5 * np.sin(2 * math.pi * 1560 * t) * np.exp(-t / 0.006)
    noise = np.random.default_rng(9).normal(0, 1, n) * np.exp(-t / 0.004) * 0.12
    return (body + noise) * amp * raised(n, 0.001, 0.03)


def thump(amp, rng):
    """One soft skin drum: a short pitch drop, no click of its own, tiny human timing."""
    m = int(0.20 * SR)
    t = np.arange(m) / SR
    f = 62.0 * np.exp(-t / 0.05) + 44.0
    phase = 2 * math.pi * np.cumsum(f) / SR
    body = np.sin(phase) * np.exp(-t / 0.06)
    skin = rng.normal(0, 1, m) * np.exp(-t / 0.004) * 0.03
    return (body + skin) * amp * raised(m, 0.002, 0.05)


def pulse(dur, start, end, amp=0.115, bpm=BPM):
    n = int(dur * SR)
    out = np.zeros(n)
    rng = np.random.default_rng(21)
    beat = 60.0 / bpm
    k = 0
    at = start
    while at < end:
        w = amp * (1.0 if k % 4 == 0 else 0.62)
        place(out, thump(w, rng), at + float(rng.normal(0, 0.004)))
        k += 1
        at += beat
    return out


def swipe(dur=0.55, amp=0.10):
    """Filtered noise shaped like paper moving: the whip has a sound, not a whoosh."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    noise = np.random.default_rng(33).normal(0, 1, n)
    sm = np.convolve(noise, np.ones(64) / 64, mode="same")
    env = np.exp(-((t - dur * 0.5) / (dur * 0.26)) ** 2)
    return sm * env * amp * 5.0


def place(track, sig, at):
    i = max(0, int(at * SR))
    end = min(len(track), i + len(sig))
    if end <= i:
        return track
    track[i:end] += sig[: end - i]
    return track


def render(cue):
    dur, starts, swipes = cue["total"], cue["starts"], cue["swipes"]
    ending = starts[-1]
    index_start = starts[1]
    detail_start = starts[2]

    sections = [
        (0.0, detail_start + 0.4, [(55.0, 0.28), (110.0, 0.20), (164.81, 0.10), (329.63, 0.045)]),
        (detail_start - 0.4, ending + 0.4, [(87.31, 0.14), (130.81, 0.11), (220.0, 0.07), (349.23, 0.04)]),
        (ending - 0.3, dur, [(55.0, 0.26), (110.0, 0.17), (261.63, 0.06)]),
    ]
    track = bed(dur, sections)
    track += 0.28 * bed(dur, [(0.0, dur, [(55.0, 0.10)])])  # sub reinforcement
    track *= 0.88 + 0.12 * np.sin(2 * math.pi * 0.03 * np.arange(len(track)) / SR)

    track += pulse(dur, index_start + 0.05, ending - 0.12)
    place(track, impact(2.6, amp=0.62), 0.42)
    for at in swipes:
        place(track, swipe(0.55, amp=0.10), at - 0.10)
        place(track, tick(0.05), at + 0.02)
    place(track, impact(3.4, freq=52.0, amp=0.78), ending)

    # soft clip, then normalise: the bed should sit under the picture, not over it
    track = np.tanh(1.15 * track) / math.tanh(1.15)
    track *= 0.70 / max(1e-9, np.abs(track).max())
    track *= raised(len(track), 0.7, 1.6)

    right = np.roll(track, int(0.007 * SR)) * 0.97
    return np.stack([track, right], axis=1)


def write(path, stereo):
    data = np.clip(stereo, -1, 1)
    pcm = (data * 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    peak = float(np.abs(data).max())
    rms = float(np.sqrt((data ** 2).mean()))
    print(f"{path.name}: {len(data) / SR:.2f}s peak {peak:.2f} rms {rms:.3f}")
    assert peak < 0.96, "clipping"
    assert rms > 0.01, "silently quiet"
    return path


if __name__ == "__main__":
    for name in ("long", "short"):
        write(OUT / f"score-{name}.wav", render(film.audio_cues(name)))
