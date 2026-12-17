"""Métricas objetivas contra o stem original."""

from __future__ import annotations

import numpy as np
from scipy.signal import butter, sosfilt

from corpus import SR, STEMS


def _mono(audio: np.ndarray) -> np.ndarray:
    audio = np.asarray(audio, dtype=np.float64)
    if audio.ndim == 1:
        return audio
    return np.mean(audio, axis=0)


def _match(reference: np.ndarray, estimate: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    ref = _mono(reference)
    est = _mono(estimate)
    n = min(len(ref), len(est))
    return ref[:n], est[:n]


def si_sdr(reference: np.ndarray, estimate: np.ndarray) -> float | None:
    ref, est = _match(reference, estimate)
    ref = ref - np.mean(ref)
    est = est - np.mean(est)
    ref_energy = float(np.dot(ref, ref))
    if ref_energy < 1e-8:
        return None
    alpha = float(np.dot(est, ref) / (ref_energy + 1e-12))
    target = alpha * ref
    noise = est - target
    return float(10.0 * np.log10((np.dot(target, target) + 1e-12) / (np.dot(noise, noise) + 1e-12)))


def _band_energy(mono: np.ndarray, fmax: float) -> float:
    spec = np.fft.rfft(mono)
    freqs = np.fft.rfftfreq(len(mono), 1.0 / SR)
    power = np.square(np.abs(spec))
    return float(np.sum(power[freqs <= fmax]))


def sub_error_db(reference: np.ndarray, estimate: np.ndarray, fmax: float = 80.0) -> float | None:
    ref, est = _match(reference, estimate)
    ref_e = _band_energy(ref, fmax)
    if ref_e < 1e-8:
        return None
    est_e = _band_energy(est, fmax)
    return float(abs(10.0 * np.log10(est_e + 1e-12) - 10.0 * np.log10(ref_e + 1e-12)))


def onset_curve(audio: np.ndarray, hop: int = 256) -> np.ndarray:
    mono = _mono(audio)
    sos = butter(2, 1500.0, fs=SR, btype="high", output="sos")
    high = sosfilt(sos, mono)
    usable = len(high) // hop * hop
    frames = high[:usable].reshape(-1, hop)
    energy = np.sqrt(np.mean(np.square(frames), axis=1) + 1e-12)
    flux = np.diff(energy, prepend=energy[0])
    return np.maximum(flux, 0.0)


def pearson(a: np.ndarray, b: np.ndarray) -> float:
    n = min(len(a), len(b))
    a = a[:n] - np.mean(a[:n])
    b = b[:n] - np.mean(b[:n])
    denom = float(np.sqrt(np.dot(a, a) * np.dot(b, b)) + 1e-12)
    return float(np.dot(a, b) / denom)


def onset_corr(reference: np.ndarray, estimate: np.ndarray) -> float | None:
    ref, est = _match(reference, estimate)
    if float(np.sqrt(np.mean(np.square(ref)))) < 1e-4:
        return None
    return pearson(onset_curve(ref), onset_curve(est))


def tail_ratio_db(estimates: dict[str, np.ndarray], tail: tuple[int, int] | None) -> float | None:
    if tail is None:
        return None
    start, end = tail
    vocal = _mono(estimates["vocals"])[start:end]
    others = sum(_mono(estimates[name])[start:end] for name in ("drums", "bass", "other"))
    vocal_e = float(np.mean(np.square(vocal)) + 1e-12)
    other_e = float(np.mean(np.square(others)) + 1e-12)
    return float(10.0 * np.log10(other_e / vocal_e))


def bleed_corr(estimates: dict[str, np.ndarray]) -> float:
    values = []
    names = list(STEMS)
    for i, left in enumerate(names):
        for right in names[i + 1 :]:
            a, b = _match(estimates[left], estimates[right])
            if float(np.sqrt(np.mean(np.square(a)))) < 1e-4 or float(np.sqrt(np.mean(np.square(b)))) < 1e-4:
                continue
            values.append(abs(pearson(a, b)))
    if not values:
        return 0.0
    return float(np.mean(values))


def empty_vocal_db(mix: np.ndarray, vocal_est: np.ndarray) -> float | None:
    mix_m, vocal_m = _match(mix, vocal_est)
    if float(np.mean(np.square(mix_m))) < 1e-10:
        return None
    return float(10.0 * np.log10((np.mean(np.square(vocal_m)) + 1e-12) / (np.mean(np.square(mix_m)) + 1e-12)))


def utility(si: float | None) -> str:
    if si is None:
        return "nao_se_aplica"
    if si >= 8.0:
        return "utilizavel"
    if si >= 4.0:
        return "utilizavel_com_edicao"
    return "quebra"


def score_clip(reference: dict[str, np.ndarray], estimate: dict[str, np.ndarray], mix: np.ndarray, tail) -> dict:
    per_stem = {}
    for name in STEMS:
        si = si_sdr(reference[name], estimate[name])
        per_stem[name] = {
            "si_sdr": None if si is None else round(si, 3),
            "sub_error_db": _round(sub_error_db(reference[name], estimate[name])),
            "onset_corr": _round(onset_corr(reference[name], estimate[name])),
            "utilidade": utility(si),
        }
    vocal_ref = _mono(reference["vocals"])
    vocal_empty = float(np.sqrt(np.mean(np.square(vocal_ref)))) < 1e-4
    return {
        "stems": per_stem,
        "bleed_corr": round(bleed_corr(estimate), 3),
        "tail_leak_db": _round(tail_ratio_db(estimate, tail)),
        "vocal_vazio_db": _round(empty_vocal_db(mix, estimate["vocals"])) if vocal_empty else None,
    }


def _round(value: float | None) -> float | None:
    if value is None:
        return None
    return round(float(value), 3)


def aggregate(clip_scores: list[dict]) -> dict:
    si_values = []
    sub_values = []
    onset_values = []
    for score in clip_scores:
        for stem in score["stems"].values():
            if stem["si_sdr"] is not None:
                si_values.append(stem["si_sdr"])
            if stem["sub_error_db"] is not None:
                sub_values.append(stem["sub_error_db"])
            if stem["onset_corr"] is not None:
                onset_values.append(stem["onset_corr"])
    return {
        "mean_si_sdr": round(float(np.mean(si_values)), 3) if si_values else None,
        "mean_sub_error_db": round(float(np.mean(sub_values)), 3) if sub_values else None,
        "mean_onset_corr": round(float(np.mean(onset_values)), 3) if onset_values else None,
    }
