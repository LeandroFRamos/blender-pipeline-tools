"""Gera os efeitos sonoros provisórios do Shonen World por síntese (sem licença de terceiros).

Uso (Python com numpy):
    python generate_sfx.py
Saída: output/<nome>.wav (mono, 22 050 Hz, 16 bits).
Os nomes seguem a ordem de Sfx.Kind.
"""
import os
import wave

import numpy as np

SR = 22050
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(7)


def t(dur):
    return np.arange(int(SR * dur)) / SR


def env(n, attack=0.005, decay=8.0):
    x = np.arange(n) / SR
    a = np.clip(x / attack, 0, 1) if attack > 0 else 1
    return a * np.exp(-x * decay)


def sweep(f0, f1, dur, shape=np.sin):
    x = t(dur)
    f = f0 * (f1 / f0) ** (x / dur)          # varredura exponencial
    phase = 2 * np.pi * np.cumsum(f) / SR
    return shape(phase)


def noise(dur):
    return rng.uniform(-1, 1, int(SR * dur))


def lowpass(x, k=8):
    return np.convolve(x, np.ones(k) / k, mode="same")


def square(phase):
    return np.sign(np.sin(phase)) * 0.6


def note(freq, dur, shape=np.sin, decay=5.0):
    x = t(dur)
    return shape(2 * np.pi * freq * x) * env(len(x), 0.004, decay)


def seq(*parts):
    return np.concatenate(parts)


def mix(*parts):
    n = max(len(p) for p in parts)
    out = np.zeros(n)
    for p in parts:
        out[: len(p)] += p
    return out


def save(name, x):
    x = x / (np.max(np.abs(x)) + 1e-9) * 0.9
    # micro fade-out para não estalar
    f = min(len(x), int(0.01 * SR))
    x[-f:] *= np.linspace(1, 0, f)
    data = (x * 32767).astype(np.int16)
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name + ".wav")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())
    print(f"{path}  {len(x) / SR:.2f}s")


C5, E5, G5, C6, A4, F4, D4 = 523.25, 659.25, 783.99, 1046.5, 440.0, 349.23, 293.66

sounds = {
    # soco: baque grave + estalo
    "punch": mix(sweep(160, 55, 0.14) * env(int(SR * 0.14), 0.002, 22),
                 lowpass(noise(0.05), 4) * env(int(SR * 0.05), 0.001, 60) * 0.6),
    # acerto: estalo curto e seco
    "hit": mix(lowpass(noise(0.07), 3) * env(int(SR * 0.07), 0.001, 55),
               sweep(420, 180, 0.07) * env(int(SR * 0.07), 0.001, 40) * 0.5),
    # inimigo derrotado: "bloop" de água + respingo
    "pop": mix(sweep(700, 160, 0.2) * env(int(SR * 0.2), 0.003, 16),
               lowpass(noise(0.15), 2) * env(int(SR * 0.15), 0.01, 25) * 0.35),
    # orbe de XP: blip agudo
    "pickup": sweep(1100, 1900, 0.07) * env(int(SR * 0.07), 0.002, 30),
    # level up: arpejo maior
    "levelup": seq(note(C5, 0.09, square, 9), note(E5, 0.09, square, 9),
                   note(G5, 0.09, square, 9), note(C6, 0.35, square, 5)),
    # shuriken: whoosh
    "shuriken": lowpass(noise(0.28), 6) * np.sin(np.linspace(0, np.pi, int(SR * 0.28))) ** 2
                + sweep(900, 400, 0.28) * 0.15 * np.sin(np.linspace(0, np.pi, int(SR * 0.28))),
    # jogador ferido
    "hurt": sweep(260, 110, 0.18, square) * env(int(SR * 0.18), 0.002, 12),
    # vitória: fanfarra curta
    "victory": seq(note(C5, 0.12, square, 6), note(E5, 0.12, square, 6), note(G5, 0.12, square, 6),
                   mix(note(C6, 0.7, square, 3), note(G5, 0.7, np.sin, 3) * 0.6)),
    # derrota: descida menor
    "defeat": seq(note(A4, 0.18, square, 5), note(F4, 0.18, square, 5), note(D4, 0.6, square, 3)),
    # mini-boss: tambor grave + rosnado
    "boss": mix(sweep(90, 40, 0.9) * env(int(SR * 0.9), 0.005, 4),
                lowpass(noise(0.9), 30) * env(int(SR * 0.9), 0.05, 3) * 0.8,
                sweep(70, 60, 0.9, square) * env(int(SR * 0.9), 0.1, 3) * 0.3),
    # nova onda: gongo (parciais inarmônicos)
    "wave": mix(*[note(f, 1.2, np.sin, d) * a for f, d, a in
                  [(196, 2.5, 1), (196 * 2.76, 3.5, 0.5), (196 * 5.4, 5, 0.3), (196 * 8.9, 7, 0.15)]]),
}

if __name__ == "__main__":
    for name, x in sounds.items():
        save(name, np.asarray(x, dtype=float))
