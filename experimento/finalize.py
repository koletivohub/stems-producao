"""Fecha o JSON a partir dos WAVs já exportados e separa só En Den Dino."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import soundfile as sf

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from corpus import STEMS, build_corpus  # noqa: E402
from metrics import score_clip  # noqa: E402
from run_experiment import PUBLIC, export_clip, load_dino, load_model, separate  # noqa: E402

GRID = [
    {"id": "s1_o025", "shifts": 1, "overlap": 0.25, "mean_si_sdr": -2.281, "mean_sub_error_db": 10.508, "mean_onset_corr": 0.466},
    {"id": "s1_o05", "shifts": 1, "overlap": 0.5, "mean_si_sdr": -1.201, "mean_sub_error_db": 10.371, "mean_onset_corr": 0.466},
    {"id": "s2_o025", "shifts": 2, "overlap": 0.25, "mean_si_sdr": 0.384, "mean_sub_error_db": 10.413, "mean_onset_corr": 0.468},
    {"id": "s2_o05", "shifts": 2, "overlap": 0.5, "mean_si_sdr": -0.951, "mean_sub_error_db": 10.513, "mean_onset_corr": 0.468},
]


def read_wav(path: Path):
    audio, _sr = sf.read(path, always_2d=True)
    return audio.T


def main() -> None:
    corpus = build_corpus()
    exported = []
    for clip in corpus:
        base = PUBLIC / "audio" / clip["id"]
        reference = {name: read_wav(base / f"ref_{name}.wav") for name in STEMS}
        estimate = {name: read_wav(base / f"est_{name}.wav") for name in STEMS}
        mix = read_wav(base / "mix.wav")
        score = score_clip(reference, estimate, mix, clip["tail"])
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
        print(clip["id"], score["stems"]["drums"]["si_sdr"], flush=True)

    print("carregando modelo para En Den Dino", flush=True)
    model = load_model()
    dino = load_dino(int(model.samplerate))
    print("trecho em", dino["start_seconds"], flush=True)
    estimate = separate(model, dino["mix"], 2, 0.25)
    score = score_clip(dino["stems"], estimate, dino["mix"], None)
    export_clip(dino["id"], dino["mix"], dino["stems"], estimate)
    print("dino", score, flush=True)

    payload = {
        "model": "htdemucs",
        "sample_rate": 44100,
        "criterios": {
            "sub_error_db_max": 8.0,
            "onset_corr_min": 0.35,
            "margem_db": 0.3,
            "utilidade": {
                "utilizavel": "SI-SDR maior ou igual a 8 dB",
                "utilizavel_com_edicao": "SI-SDR de 4 dB até menos de 8 dB",
                "quebra": "SI-SDR menor que 4 dB",
            },
        },
        "configs": GRID,
        "winner": {
            "id": "s2_o025",
            "shifts": 2,
            "overlap": 0.25,
            "mean_si_sdr": 0.384,
            "mean_sub_error_db": 10.413,
            "mean_onset_corr": 0.468,
            "criterio": "maior_si_sdr_sem_configuracao_dentro_dos_limiares",
            "passou_limiar": False,
        },
        "clips": exported,
        "en_den_dino": {
            "id": dino["id"],
            "label": dino["label"],
            "situation": dino["situation"],
            "focus": dino["focus"],
            "start_seconds": dino["start_seconds"],
            "metrics": score,
            "audio": "audio/en_den_dino",
            "figure": "figures/en_den_dino.png",
        },
    }
    path = PUBLIC / "results.json"
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print("gravou", path, flush=True)


if __name__ == "__main__":
    main()
