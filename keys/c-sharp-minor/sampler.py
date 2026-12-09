"""Minimal sample player for the Salamander Grand Piano (Yamaha C5, public domain samples).
Reads a type-0/1 MIDI file (tempo assumed constant), honours sustain pedal, returns stereo float array."""
import functools, math, os
import numpy as np, mido, soundfile as sf
from scipy.signal import fftconvolve

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # repo root: piano/ is shared by every key
SDIR = os.path.join(ROOT, 'piano', 'Samples')
SR = 44100
NAMES = {0: 'C', 3: 'D#', 6: 'F#', 9: 'A'}


@functools.lru_cache(maxsize=None)
def load(name):
    d, r = sf.read(f'{SDIR}/{name}.flac', dtype='float32', always_2d=True)
    return d, r


def sample_for(m, layer):
    base = min(NAMES, key=lambda k: min(abs((m % 12) - k), 12 - abs((m % 12) - k)))
    # nearest sampled note at or around m
    cands = []
    for octv in range(-1, 9):
        sm = 12 * (octv + 1) + base
        cands.append(sm)
    sm = min(cands, key=lambda c: abs(c - m))
    sm = max(21, min(108, sm)) if sm >= 21 else 21
    pc = sm % 12; octv = sm // 12 - 1
    name = f"{NAMES.get(pc, 'A')}{octv}v{layer}"
    return name, m - sm


def render(midi_path, total):
    mid = mido.MidiFile(midi_path)
    tempo = 500000; t = 0.0
    notes = []; on = {}; pedal = False; ped_events = []
    for msg in mido.merge_tracks(mid.tracks):
        t += mido.tick2second(msg.time, mid.ticks_per_beat, tempo)
        if msg.type == 'set_tempo':
            tempo = msg.tempo
        elif msg.type == 'control_change' and msg.control == 64:
            ped_events.append((t, msg.value >= 64))
        elif msg.type == 'note_on' and msg.velocity > 0:
            if msg.note in on:  # retrigger
                s0, v0 = on.pop(msg.note); notes.append((s0, t, msg.note, v0))
            on[msg.note] = (t, msg.velocity)
        elif msg.type in ('note_off', 'note_on'):
            if msg.note in on:
                s0, v0 = on.pop(msg.note); notes.append((s0, t, msg.note, v0))
    return synth([(s0, e0, m0, v0, 0.0) for s0, e0, m0, v0 in notes], ped_events, total)


def render_events(ev, ped, total):
    """ev: (start, dur, midi, vel[, cents]); ped: [(down, up)]. Same sound as render(), plus per-note cents."""
    notes, last = [], {}
    for s, d, m, v, *c in sorted(ev, key=lambda e: e[0]):
        key = (m, round(c[0] if c else 0.0, 1))          # a microtone is its own key: twins a few cents apart both sound
        if key in last and notes[last[key]][1] > s:      # same key again: cut the previous one, like MIDI did
            n0 = notes[last[key]]; notes[last[key]] = (n0[0], s) + n0[2:]
        last[key] = len(notes); notes.append((s, s + d, m, v, c[0] if c else 0.0))
    ped_events = sorted([(a, True) for a, b in ped] + [(b, False) for a, b in ped])
    return synth(notes, ped_events, total)


def synth(notes, ped_events, total):
    def pedal_up_after(x):
        down = False
        for tt, dn in ped_events:
            if tt <= x:
                down = dn
            elif down and not dn:
                return tt
        return x if not down else total

    out = np.zeros((int(total * SR) + SR, 2), dtype=np.float32)
    for s, e, m, v, cents in notes:
        layer = int(round(1 + (v - 1) * 15 / 126))
        layer = max(1, min(16, layer))
        name, shift = sample_for(m, layer)
        try:
            data, rate = load(name)
        except Exception:
            continue
        end = max(e, pedal_up_after(e))
        dur = end - s + 0.35
        step = 2 ** ((shift + cents / 100) / 12) * rate / SR
        n = int(min(dur * SR, (len(data) - 2) / step))
        if n <= 0: continue
        idx = np.arange(n) * step
        i0 = idx.astype(np.int64); fr = (idx - i0)[:, None]
        seg = data[i0] * (1 - fr) + data[i0 + 1] * fr
        rel = int(0.3 * SR); k = int((end - s) * SR)
        envl = np.ones(n, dtype=np.float32)
        if k < n:
            envl[k:] = np.exp(-np.arange(n - k) / (0.09 * SR))
        gain = 0.55 + 0.45 * ((v - 1) % 8) / 8 * 0.3 + 0.0
        a = int(s * SR)
        b = min(len(out), a + n)
        out[a:b] += seg[:b - a] * envl[:b - a, None] * gain
    # small hall reverb
    L = int(2.4 * SR)
    rng = np.random.default_rng(7)
    ir = rng.standard_normal((L, 2)).astype(np.float32) * np.exp(-np.arange(L) / (0.55 * SR))[:, None]
    ir[: int(0.012 * SR)] = 0
    ir /= np.sqrt((ir ** 2).sum(0))
    wet = np.stack([fftconvolve(out[:, c], ir[:, c])[: len(out)] for c in range(2)], 1)
    mix = out + 0.28 * wet
    return mix[: int(total * SR)]
