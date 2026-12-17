"""Grade fechada do HT Demucs sobre o corpus controlado e En Den Dino."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import soundfile as sf
import torch
from scipy.signal import resample_poly

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parent
PUBLIC = PROJECT / "web" / "public"
DINO_DIR = Path("/Users/arthurbarbosa/Music/En Den Dino - Base")
RESULTS_PATH = PUBLIC / "results.json"
CACHE = ROOT / ".cache"

CONFIGS = (
    {"shifts": 1, "overlap": 0.25},
    {"shifts": 1, "overlap": 0.5},
    {"shifts": 2, "overlap": 0.25},
    {"shifts": 2, "overlap": 0.5},
)
SUB_LIMIT_DB = 8.0
ONSET_FLOOR = 0.35
MARGIN_DB = 0.3

os.environ.setdefault("TORCH_HOME", str(CACHE / "torch"))
sys.path.insert(0, str(ROOT))

from corpus import SR, STEMS, build_corpus  # noqa: E402
from metrics import aggregate, score_clip  # noqa: E402


def write_wav(path: Path, audio: np.ndarray, sr: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    clipped = np.clip(np.asarray(audio, dtype=np.float64), -1.0, 1.0)
    sf.write(path, clipped.T, sr, subtype="PCM_16")


def load_model():
    from demucs.pretrained import get_model

    model = get_model("htdemucs")
    model.eval()
    return model


def separate(model, mix: np.ndarray, shifts: int, overlap: float) -> dict[str, np.ndarray]:
    from demucs.apply import apply_model

    wav = torch.tensor(mix, dtype=torch.float32)
    ref = wav.mean(0)
    wav = wav - ref.mean()
    wav = wav / ref.std()
    with torch.no_grad():
        sources = apply_model(
            model,
            wav[None],
            device="cpu",
            shifts=shifts,
            split=True,
            overlap=overlap,
            progress=False,
            num_workers=0,
            segment=7.8,
        )[0]
    sources = sources * ref.std() + ref.mean()
    audio = sources.cpu().numpy()
    n = mix.shape[1]
    return {name: audio[index, :, :n] for index, name in enumerate(model.sources)}


def spectrogram(path: Path, reference: dict, estimate: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(2, 4, figsize=(11, 4.2), sharex=True, sharey=True)
    for col, name in enumerate(STEMS):
        for row, source in enumerate((reference, estimate)):
            mono = np.mean(source[name], axis=0)
            axes[row, col].specgram(mono, NFFT=1024, Fs=SR, noverlap=768, cmap="magma")
            axes[row, col].set_title(f"{'ref' if row == 0 else 'est'} {name}", fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)


def export_clip(clip_id: str, mix, reference, estimate) -> None:
    base = PUBLIC / "audio" / clip_id
    write_wav(base / "mix.wav", mix, SR)
    for name in STEMS:
        write_wav(base / f"ref_{name}.wav", reference[name], SR)
        write_wav(base / f"est_{name}.wav", estimate[name], SR)
    spectrogram(PUBLIC / "figures" / f"{clip_id}.png", reference, estimate)


def choose_winner(rows: list[dict]) -> dict:
    def light(row: dict) -> tuple:
        return (row["shifts"], row["overlap"])

    valid = [
        row
        for row in rows
        if row["mean_sub_error_db"] is not None
        and row["mean_onset_corr"] is not None
        and row["mean_sub_error_db"] <= SUB_LIMIT_DB
        and row["mean_onset_corr"] >= ONSET_FLOOR
    ]
    pool = valid or rows
    pool = sorted(pool, key=lambda row: row["mean_si_sdr"], reverse=True)
    best = pool[0]
    near = [row for row in pool if best["mean_si_sdr"] - row["mean_si_sdr"] < MARGIN_DB]
    if len(near) > 1:
        best = sorted(near, key=light)[0]
        best = dict(best)
        best["criterio"] = "empate_dentro_de_0_3_db_escolheu_a_mais_leve"
    else:
        best = dict(best)
        best["criterio"] = "maior_si_sdr_dentro_dos_limiares" if valid else "maior_si_sdr_sem_configuracao_dentro_dos_limiares"
    best["passou_limiar"] = bool(valid)
    return best


def load_dino(samplerate: int) -> dict:
    names = {
        "kick": "En Den Dino-kick-Bb major-124bpm-440hz.wav",
        "hat": "En Den Dino-hat-Bb major-124bpm-440hz.wav",
        "snare": "En Den Dino-snare-Bb major-124bpm-440hz.wav",
        "bass": "En Den Dino-bass-Bb major-124bpm-440hz.wav",
        "strings": "En Den Dino-strings-Bb major-124bpm-440hz.wav",
    }
    tracks = {}
    file_sr = None
    for key, filename in names.items():
        audio, file_sr = sf.read(DINO_DIR / filename, always_2d=True)
        tracks[key] = audio.T.astype(np.float64)
    kick = np.mean(np.abs(tracks["kick"]), axis=0)
    window = int(file_sr * 20)
    power = np.square(kick)
    cumulative = np.cumsum(power)
    energy = cumulative[window:] - cumulative[:-window]
    start = int(np.argmax(energy))
    excerpt = {}
    for key, audio in tracks.items():
        piece = audio[:, start : start + window]
        if file_sr != samplerate:
            piece = resample_poly(piece, samplerate, file_sr, axis=1)
        excerpt[key] = piece
    n = min(item.shape[1] for item in excerpt.values())
    drums = excerpt["kick"][:, :n] + excerpt["hat"][:, :n] + excerpt["snare"][:, :n]
    bass = excerpt["bass"][:, :n]
    other = excerpt["strings"][:, :n]
    vocals = np.zeros_like(drums)
    mix = drums + bass + other
    peak = float(np.max(np.abs(mix)) + 1e-9)
    gain = 0.89 / peak
    stems = {"drums": drums * gain, "bass": bass * gain, "other": other * gain, "vocals": vocals}
    return {
        "id": "en_den_dino",
        "label": "En Den Dino",
        "situation": "material_alinhado",
        "focus": "Trecho de 20 s com maior energia de kick. Bateria é a soma de kick, hat e snare; strings entram como other; não há vocal. O mix é a soma dos stems.",
        "sr": samplerate,
        "tail": None,
        "start_seconds": round(start / file_sr, 3),
        "stems": stems,
        "mix": mix * gain,
    }


def main() -> None:
    PUBLIC.mkdir(parents=True, exist_ok=True)
    print("carregando htdemucs", flush=True)
    model = load_model()
    print("fontes", model.sources, "sr", model.samplerate, flush=True)
    corpus = build_corpus()
    rows = []
    per_config = []
    for cfg in CONFIGS:
        signature = f"s{cfg['shifts']}_o{str(cfg['overlap']).replace('.', '')}"
        print("config", signature, flush=True)
        clip_scores = []
        estimates = []
        for clip in corpus:
            print(" ", clip["id"], flush=True)
            estimate = separate(model, clip["mix"], cfg["shifts"], cfg["overlap"])
            score = score_clip(clip["stems"], estimate, clip["mix"], clip["tail"])
            score["id"] = clip["id"]
            clip_scores.append(score)
            estimates.append(estimate)
        summary = aggregate(clip_scores)
        row = {**cfg, "id": signature, **summary}
        rows.append(row)
        per_config.append({"config": row, "clips": clip_scores, "estimates": estimates})
        print(" ", summary, flush=True)
        partial = ROOT / "results" / "grid.json"
        partial.parent.mkdir(parents=True, exist_ok=True)
        partial.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")

    winner = choose_winner(rows)
    print("vencedora", winner, flush=True)
    winning_scores = next(item for item in per_config if item["config"]["shifts"] == winner["shifts"] and item["config"]["overlap"] == winner["overlap"])

    exported = []
    for clip, score, estimate in zip(corpus, winning_scores["clips"], winning_scores["estimates"]):
        export_clip(clip["id"], clip["mix"], clip["stems"], estimate)
        exported.append(
            {
                "id": clip["id"],
                "label": clip["label"],
                "situation": clip["situation"],
                "focus": clip["focus"],
                "metrics": score,
                "audio": f"audio/{clip['id']}",
                "figure": f"figures/{clip['id']}.png",
            }
        )

    dino = load_dino(int(model.samplerate))
    print("dino a partir de", dino["start_seconds"], "s", flush=True)
    dino_est = separate(model, dino["mix"], winner["shifts"], winner["overlap"])
    dino_score = score_clip(dino["stems"], dino_est, dino["mix"], None)
    export_clip(dino["id"], dino["mix"], dino["stems"], dino_est)

    payload = {
        "model": "htdemucs",
        "sample_rate": int(model.samplerate),
        "criterios": {
            "sub_error_db_max": SUB_LIMIT_DB,
            "onset_corr_min": ONSET_FLOOR,
            "margem_db": MARGIN_DB,
            "utilidade": {
                "utilizavel": "SI-SDR maior ou igual a 8 dB",
                "utilizavel_com_edicao": "SI-SDR de 4 dB até menos de 8 dB",
                "quebra": "SI-SDR menor que 4 dB",
            },
        },
        "configs": rows,
        "winner": {key: winner[key] for key in ("id", "shifts", "overlap", "mean_si_sdr", "mean_sub_error_db", "mean_onset_corr", "criterio", "passou_limiar")},
        "clips": exported,
        "en_den_dino": {
            "id": dino["id"],
            "label": dino["label"],
            "situation": dino["situation"],
            "focus": dino["focus"],
            "start_seconds": dino["start_seconds"],
            "metrics": dino_score,
            "audio": "audio/en_den_dino",
            "figure": "figures/en_den_dino.png",
        },
    }
    RESULTS_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print("gravou", RESULTS_PATH, flush=True)


if __name__ == "__main__":
    main()
