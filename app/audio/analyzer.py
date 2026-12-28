"""Audio analysis primitives for Mashup Engineer."""
from pathlib import Path
import librosa
import numpy as np

_MAJOR = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
_MINOR = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
_NOTES = ["C", "C♯", "D", "D♯", "E", "F", "F♯", "G", "G♯", "A", "A♯", "B"]


def _canonical_bpm(value: float) -> float:
    if not np.isfinite(value) or value <= 0:
        return 0.0
    while value < 70:
        value *= 2
    while value > 180:
        value /= 2
    return float(value)


def _measure_onsets(onset_env, sr: int, hop: int) -> dict:
    beat_tempo, beat_frames = librosa.beat.beat_track(
        onset_envelope=onset_env, sr=sr, hop_length=hop, trim=False
    )
    beat_raw = float(np.asarray(beat_tempo).reshape(-1)[0])
    tempogram_tempo = librosa.feature.tempo(
        onset_envelope=onset_env, sr=sr, hop_length=hop, aggregate=np.mean
    )
    tempogram_raw = float(np.asarray(tempogram_tempo).reshape(-1)[0])
    ac = librosa.autocorrelate(onset_env, max_size=sr * 2 // hop)
    min_lag = max(1, int(round(60 * sr / (hop * 180))))
    max_lag = min(len(ac) - 1, int(round(60 * sr / (hop * 70))))
    autocorr_raw = 0.0
    if max_lag > min_lag:
        lag = min_lag + int(np.argmax(ac[min_lag:max_lag + 1]))
        autocorr_raw = 60.0 * sr / (hop * lag)
    return {"beat tracker": beat_raw, "tempogram": tempogram_raw,
            "onset autocorrelation": float(autocorr_raw),
            "beat_count": int(len(beat_frames))}


def _estimate_tempo(y: np.ndarray, sr: int, role: str) -> dict:
    hop = 512
    standard_onsets = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop)
    standard = _measure_onsets(standard_onsets, sr, hop)
    raw = {
        "beat tracker": standard["beat tracker"],
        "tempogram": standard["tempogram"],
        "onset autocorrelation": standard["onset autocorrelation"],
    }
    if role == "vocal":
        # Vocal tracks lack drum transients; compare a longer spectral-flux window.
        vocal_onsets = librosa.onset.onset_strength(
            y=y, sr=sr, hop_length=hop, lag=2, max_size=5,
            aggregate=np.median,
        )
        vocal = _measure_onsets(vocal_onsets, sr, hop)
        raw["vocal flux tracker"] = vocal["beat tracker"]
        raw["vocal flux tempogram"] = vocal["tempogram"]
        raw["vocal flux autocorrelation"] = vocal["onset autocorrelation"]

    normalized = {name: _canonical_bpm(value) for name, value in raw.items()
                  if _canonical_bpm(value) > 0}
    if not normalized:
        return {"bpm": 0.0, "confidence": 0, "estimates": raw,
                "normalized_estimates": {}, "agreement": "No reliable tempo detected",
                "beat_count": standard["beat_count"]}
    values = np.array(list(normalized.values()), dtype=float)
    bpm = float(np.median(values))
    spread = float(np.max(values) - np.min(values)) if len(values) > 1 else 0.0
    confidence = int(np.clip(100 - spread / max(bpm, 1.0) * 180, 0, 100))
    agreement = ("GOOD AGREEMENT" if confidence >= 85 else
                 "CHECK ESTIMATE" if confidence >= 60 else
                 "ESTIMATORS DISAGREE")
    return {"bpm": bpm, "confidence": confidence, "estimates": raw,
            "normalized_estimates": normalized, "agreement": agreement,
            "beat_count": standard["beat_count"]}


def analyze_audio(file_path: str | Path, role: str = "instrumental") -> dict:
    """Analyze audio with an additional vocal-oriented onset pass when requested."""
    path = Path(file_path)
    y, sr = librosa.load(str(path), sr=22050, mono=True)
    if y.size == 0:
        raise ValueError("The selected audio file contains no readable audio.")
    tempo = _estimate_tempo(y, sr, role)
    chroma = librosa.feature.chroma_stft(y=y, sr=sr)
    chroma_mean = np.mean(chroma, axis=1)
    scores = []
    for profile in (_MAJOR, _MINOR):
        scores.extend([np.corrcoef(chroma_mean, np.roll(profile, shift))[0, 1]
                       for shift in range(12)])
    best = int(np.nanargmax(np.nan_to_num(scores, nan=-1.0)))
    return {
        "filename": path.name,
        "duration_seconds": float(librosa.get_duration(y=y, sr=sr)),
        "sample_rate": int(sr),
        "key": f"{_NOTES[best % 12]} {'Major' if best < 12 else 'Minor'}",
        "analysis_mode": "VOCAL-PHRASE" if role == "vocal" else "RHYTHM-BED",
        **tempo,
    }
