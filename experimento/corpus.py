"""Corpus sintético com stems conhecidos, em 44,1 kHz.

O mix de cada clipe é a soma dos quatro stems. O ganho de normalização
é único, para a soma continuar valendo depois do ajuste de pico.
"""

from __future__ import annotations

import numpy as np
from scipy.signal import butter, sosfilt

SR = 44100
DUR = 10.0
BPM = 124.0
STEMS = ("drums", "bass", "other", "vocals")


def _n_samples() -> int:
    return int(SR * DUR)


def _time() -> np.ndarray:
    return np.arange(_n_samples()) / SR


def _rms(x: np.ndarray) -> float:
    return float(np.sqrt(np.mean(np.square(x)) + 1e-12))


def _lowpass(x: np.ndarray, cutoff: float) -> np.ndarray:
    sos = butter(4, cutoff, fs=SR, btype="low", output="sos")
    return sosfilt(sos, x)


def _highpass(x: np.ndarray, cutoff: float) -> np.ndarray:
    sos = butter(2, cutoff, fs=SR, btype="high", output="sos")
    return sosfilt(sos, x)


def _stereo(mono: np.ndarray, width: float = 0.15) -> np.ndarray:
    delay = int(SR * 0.00035)
    right = np.pad(mono, (delay, 0))[: len(mono)]
    mid = (mono + right) * 0.5
    side = (mono - right) * 0.5 * width
    return np.stack([mid + side, mid - side]).astype(np.float64)


def _silence() -> np.ndarray:
    return np.zeros(_n_samples(), dtype=np.float64)


def _scale_to(mono: np.ndarray, rms: float) -> np.ndarray:
    return mono * (rms / _rms(mono))


def _beat_starts(step_beats: float = 1.0) -> list[int]:
    step = int(SR * 60.0 / BPM * step_beats)
    return list(range(0, _n_samples() - int(0.2 * SR), step))


def make_kick(phase_cancel: bool = False) -> np.ndarray:
    y = _silence()
    rng = np.random.default_rng(11)
    for start in _beat_starts(1.0):
        m = int(0.32 * SR)
        end = min(_n_samples(), start + m)
        m = end - start
        tt = np.arange(m) / SR
        freq = 150.0 * np.exp(-tt * 16.0) + 49.0
        phase = 2.0 * np.pi * np.cumsum(freq) / SR
        body = np.sin(phase) * np.exp(-tt * 7.5)
        click = rng.normal(0.0, 1.0, min(360, m))
        click = np.pad(click, (0, m - len(click))) * np.exp(-np.arange(m) / 70.0)
        y[start:end] += body * 0.85 + click * 0.22
    if phase_cancel:
        delay = int(0.00045 * SR)
        shifted = np.pad(y, (delay, 0))[: len(y)]
        y = y - 0.92 * shifted
    return y


def make_snare(transient: bool = False) -> np.ndarray:
    y = _silence()
    rng = np.random.default_rng(17)
    starts = _beat_starts(1.0)
    for index, start in enumerate(starts):
        if index % 2 == 0:
            continue
        m = int(0.012 * SR) if transient else int(0.18 * SR)
        end = min(_n_samples(), start + m)
        m = end - start
        noise = rng.normal(0.0, 1.0, m)
        if transient:
            burst = noise * np.exp(-np.arange(m) / 18.0)
            y[start:end] += _highpass(burst, 1800.0)
        else:
            env = np.exp(-np.arange(m) / (0.045 * SR))
            tone = np.sin(2 * np.pi * 180.0 * np.arange(m) / SR) * env
            y[start:end] += _highpass(noise, 900.0) * env * 0.7 + tone * 0.35
    return y


def make_hats() -> np.ndarray:
    y = _silence()
    rng = np.random.default_rng(23)
    for index, start in enumerate(_beat_starts(0.5)):
        m = int(0.04 * SR)
        end = min(_n_samples(), start + m)
        m = end - start
        noise = rng.normal(0.0, 1.0, m)
        env = np.exp(-np.arange(m) / (0.012 * SR))
        gain = 0.55 if index % 2 == 0 else 0.28
        y[start:end] += _highpass(noise, 6000.0) * env * gain
    return y


def make_drums(phase_cancel: bool = False, transient: bool = False) -> np.ndarray:
    kick = make_kick(phase_cancel=phase_cancel)
    snare = make_snare(transient=transient)
    hats = make_hats()
    return kick * 1.0 + snare * 0.55 + hats * 0.28


def make_bass(sub: bool = False) -> np.ndarray:
    y = _silence()
    # Bb1, F2, Bb1, C2, em semínimas, com um sub opcional em 40 Hz.
    notes = [58.27, 87.31, 58.27, 65.41]
    starts = _beat_starts(1.0)
    for index, start in enumerate(starts):
        m = int(0.92 * SR * 60.0 / BPM)
        end = min(_n_samples(), start + m)
        m = end - start
        tt = np.arange(m) / SR
        freq = 40.0 if sub else notes[index % len(notes)]
        env = np.exp(-tt * 1.4)
        body = np.sin(2 * np.pi * freq * tt) * env
        harm = 0.18 * np.sin(2 * np.pi * freq * 2 * tt) * env
        y[start:end] += body + harm
    return y


def make_chords(masking: bool = False) -> np.ndarray:
    y = _silence()
    rng = np.random.default_rng(41)
    # Tríade de Si bemol maior, uma por compasso.
    freqs = (233.08, 293.66, 349.23) if not masking else (58.27, 116.54, 174.61)
    bar = int(SR * 60.0 / BPM * 4.0)
    for start in range(0, _n_samples() - int(0.2 * SR), bar):
        m = min(bar, _n_samples() - start)
        tt = np.arange(m) / SR
        chord = np.zeros(m)
        for freq in freqs:
            saw = 2.0 * ((freq * tt) % 1.0) - 1.0
            chord += saw
        cutoff = 220.0 if masking else 1800.0
        chord = _lowpass(chord, cutoff)
        env = np.minimum(1.0, tt / 0.03) * np.exp(-tt * (0.35 if masking else 0.7))
        noise = rng.normal(0.0, 0.04, m) if masking else 0.0
        y[start : start + m] += (chord + noise) * env
    return y


def make_vocal(dry_until: float | None = None) -> np.ndarray:
    y = _silence()
    # Pentatônica de Si bemol, notas longas.
    melody = [466.16, 523.25, 587.33, 698.46, 523.25, 466.16]
    note_len = int(SR * 60.0 / BPM * 2.0)
    limit = _n_samples() if dry_until is None else int(SR * dry_until)
    for index, start in enumerate(range(0, limit - int(0.05 * SR), note_len)):
        m = min(note_len, limit - start)
        tt = np.arange(m) / SR
        freq = melody[index % len(melody)]
        carrier = np.sin(2 * np.pi * freq * tt)
        formant = (
            np.sin(2 * np.pi * 700.0 * tt)
            + 0.6 * np.sin(2 * np.pi * 1200.0 * tt)
            + 0.25 * np.sin(2 * np.pi * 2500.0 * tt)
        )
        env = np.minimum(1.0, tt / 0.04) * np.minimum(1.0, (m / SR - tt) / 0.08)
        env = np.clip(env, 0.0, 1.0)
        y[start : start + m] += _lowpass(carrier * formant, 3500.0) * env
    return y


def add_reverb(mono: np.ndarray, taps: int = 14) -> np.ndarray:
    wet = np.zeros_like(mono)
    for index in range(1, taps + 1):
        delay = int(SR * 0.07 * index)
        if delay >= len(mono):
            break
        gain = float(np.exp(-index / 4.2))
        wet[delay:] += gain * mono[: len(mono) - delay]
    return mono + 0.85 * wet


def chop_loop(mono: np.ndarray) -> np.ndarray:
    slice_n = int(SR * 60.0 / BPM * 0.5)
    bar = int(SR * 60.0 / BPM * 4.0)
    loop = np.pad(mono[:bar], (0, max(0, bar - len(mono[:bar]))))[:bar]
    slices = [loop[i : i + slice_n] for i in range(0, bar, slice_n)]
    order = [0, 3, 1, 2, 5, 4, 7, 6]
    pattern = np.concatenate([slices[i] for i in order if i < len(slices)])
    tiled = np.tile(pattern, int(np.ceil(_n_samples() / len(pattern))))
    return tiled[: _n_samples()]


def _pack(drums, bass, other, vocals, clip_id, label, situation, focus, tail=None):
    stems_m = {
        "drums": _scale_to(drums, 0.18),
        "bass": _scale_to(bass, 0.16),
        "other": _scale_to(other, 0.12),
        "vocals": _scale_to(vocals, 0.11) if _rms(vocals) > 1e-4 else vocals,
    }
    mix_m = sum(stems_m.values())
    peak = float(np.max(np.abs(mix_m)) + 1e-9)
    gain = 0.89 / peak
    stems = {name: _stereo(audio * gain, width=0.2 if name == "other" else 0.08) for name, audio in stems_m.items()}
    mix = sum(stems.values())
    return {
        "id": clip_id,
        "label": label,
        "situation": situation,
        "focus": focus,
        "sr": SR,
        "tail": tail,
        "stems": stems,
        "mix": mix,
    }


def build_corpus() -> list[dict]:
    drums = make_drums()
    bass = make_bass()
    chords = make_chords()
    vocal = make_vocal()
    vocal_tail = add_reverb(make_vocal(dry_until=6.0))
    return [
        _pack(
            drums, bass, chords, vocal,
            "remix_denso",
            "Remix denso",
            "remix",
            "Quatro stems ativos ao mesmo tempo, no arranjo mais próximo de uma faixa eletrônica completa.",
        ),
        _pack(
            chop_loop(drums), chop_loop(bass), chop_loop(make_chords()) * 0.35, chop_loop(vocal) * 0.2,
            "sample_flip",
            "Sample flip",
            "sample_flip",
            "Um compasso é fatiado e reordenado, como num loop recortado de bateria e baixo.",
        ),
        _pack(
            make_drums(), make_bass(), make_chords(masking=True), make_vocal() * 0.25,
            "loop_mascarado",
            "Rebalance de loop",
            "rebalance",
            "Síntese grave no stem de harmonia ocupa a mesma região do kick e do baixo.",
        ),
        _pack(
            drums * 0.7, bass * 0.55, chords * 0.45, make_vocal(),
            "vocal_seco",
            "Remoção de vocal seco",
            "vocal_seco",
            "Voz sem cauda longa, com acompanhamento presente e seco.",
        ),
        _pack(
            drums * 0.7, bass * 0.55, chords * 0.45, vocal_tail,
            "vocal_reverb",
            "Remoção de vocal com reverberação",
            "reverb",
            "A voz seca cessa por volta de 6 s e a cauda segue até o fim do clipe.",
            tail=(int(7.0 * SR), _n_samples()),
        ),
        _pack(
            make_drums(phase_cancel=True, transient=True),
            make_bass(sub=True),
            chords * 0.35,
            vocal * 0.15,
            "estresse",
            "Estresse de transiente, subgrave e fase",
            "estresse",
            "Kick com cancelamento de fase, caixa de ataque curtíssimo e baixo em 40 Hz.",
        ),
    ]
