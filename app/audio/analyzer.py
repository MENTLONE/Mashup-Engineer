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


def _estimate_tempo(y: np.ndarray, sr: int) -> dict:
    """Cross-check global tempo and inspect overlapping 30-second sections."""
    hop = 512
    onset_env = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop)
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

    raw = {"beat tracker": beat_raw, "tempogram": tempogram_raw,
           "onset autocorrelation": float(autocorr_raw)}
    normalized = {name: _canonical_bpm(value) for name, value in raw.items()
                  if _canonical_bpm(value) > 0}
    if normalized:
        values = np.array(list(normalized.values()), dtype=float)
        bpm = float(np.median(values))
        spread = float(np.max(values) - np.min(values)) if len(values) > 1 else 0.0
        confidence = int(np.clip(100 - spread / max(bpm, 1.0) * 180, 0, 100))
    else:
        bpm, confidence = 0.0, 0

    window_samples = int(30 * sr)
    step_samples = int(15 * sr)
    segment_bpms = []
    if len(y) >= window_samples:
        for start in range(0, len(y) - window_samples + 1, step_samples):
            segment = y[start:start + window_samples]
            segment_onsets = librosa.onset.onset_strength(
                y=segment, sr=sr, hop_length=hop
            )
            estimate = librosa.feature.tempo(
                onset_envelope=segment_onsets, sr=sr,
                hop_length=hop, aggregate=np.mean
            )
            value = _canonical_bpm(float(np.asarray(estimate).reshape(-1)[0]))
            if value:
                segment_bpms.append(value)

    segment_median = float(np.median(segment_bpms)) if segment_bpms else 0.0
    segment_spread = (float(np.max(segment_bpms) - np.min(segment_bpms))
                      if segment_bpms else 0.0)
    agreement = ("GOOD AGREEMENT" if confidence >= 85 else
                 "CHECK ESTIMATE" if confidence >= 60 else
                 "ESTIMATORS DISAGREE")
    return {
        "bpm": bpm, "confidence": confidence, "estimates": raw,
        "normalized_estimates": normalized, "agreement": agreement,
        "beat_count": int(len(beat_frames)),
        "segment_bpms": segment_bpms,
        "segment_median_bpm": segment_median,
        "segment_spread_bpm": segment_spread,
    }


def analyze_audio(file_path: str | Path) -> dict:
    """Return duration, sample rate, tempo estimates and estimated musical key."""
    path = Path(file_path)
    y, sr = librosa.load(str(path), sr=22050, mono=True)
    if y.size == 0:
        raise ValueError("The selected audio file contains no readable audio.")
    tempo = _estimate_tempo(y, sr)
    chroma = librosa.feature.chroma_stft(y=y, sr=sr)
    chroma_mean = np.mean(chroma, axis=1)
    scores = []
    for profile in (_MAJOR, _MINOR):
        scores.extend([
            np.corrcoef(chroma_mean, np.roll(profile, shift))[0, 1]
            for shift in range(12)
        ])
    best = int(np.nanargmax(np.nan_to_num(scores, nan=-1.0)))
    mode = "Major" if best < 12 else "Minor"
    return {
        "filename": path.name,
        "duration_seconds": float(librosa.get_duration(y=y, sr=sr)),
        "sample_rate": int(sr),
        "key": f"{_NOTES[best % 12]} {mode}",
        **tempo,
    }
