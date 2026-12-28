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
    beat_times = librosa.frames_to_time(beat_frames, sr=sr, hop_length=hop)
    intervals = np.diff(beat_times)
    median_interval = float(np.median(intervals)) if len(intervals) else 0.0
    if len(intervals) and median_interval > 0:
        jitter_pct = float(
            np.median(np.abs(intervals - median_interval)) / median_interval * 100
        )
    else:
        jitter_pct = 0.0
    # Estimate the strongest beat position in a four-beat bar from onset accents.
    # This is a heuristic phase estimate, not a guaranteed musical downbeat.
    downbeat_phase = 0
    downbeat_confidence = 0.0
    downbeat_seconds = float(beat_times[0]) if len(beat_times) else 0.0
    if len(beat_frames) >= 8:
        frame_values = np.clip(beat_frames, 0, len(onset_env) - 1)
        beat_strengths = onset_env[frame_values]
        phase_means = [
            float(np.mean(beat_strengths[phase::4]))
            for phase in range(4)
            if len(beat_strengths[phase::4])
        ]
        if len(phase_means) == 4:
            best_phase = int(np.argmax(phase_means))
            baseline = float(np.mean(phase_means))
            peak = phase_means[best_phase]
            downbeat_phase = best_phase + 1
            downbeat_confidence = (
                float(np.clip((peak - baseline) / max(peak, 1e-9) * 100, 0, 100))
                if peak > 0 else 0.0
            )
            if best_phase < len(beat_times):
                downbeat_seconds = float(beat_times[best_phase])
    return {"beat tracker": beat_raw, "tempogram": tempogram_raw,
            "onset autocorrelation": float(autocorr_raw),
            "beat_count": int(len(beat_frames)),
            "first_beat_seconds": float(beat_times[0]) if len(beat_times) else 0.0,
            "beat_interval_ms": median_interval * 1000,
            "grid_jitter_pct": jitter_pct,
            "bar_phase_beat": downbeat_phase,
            "downbeat_estimate_seconds": downbeat_seconds,
            "downbeat_confidence": downbeat_confidence}


def _agreement(values: list[float]) -> tuple[float, int, str]:
    usable = [v for v in values if v > 0]
    if not usable:
        return 0.0, 0, "No reliable tempo detected"
    bpm = float(np.median(usable))
    spread = float(max(usable) - min(usable)) if len(usable) > 1 else 0.0
    score = int(np.clip(100 - spread / max(bpm, 1.0) * 180, 0, 100))
    label = ("GOOD AGREEMENT" if score >= 85 else
             "CHECK ESTIMATE" if score >= 60 else "ESTIMATORS DISAGREE")
    return bpm, score, label


def _estimate_tempo(y: np.ndarray, sr: int, role: str) -> dict:
    hop = 512
    standard_env = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop)
    standard = _measure_onsets(standard_env, sr, hop)
    raw = {
        "beat tracker": standard["beat tracker"],
        "tempogram": standard["tempogram"],
        "onset autocorrelation": standard["onset autocorrelation"],
    }
    primary = {name: _canonical_bpm(value) for name, value in raw.items()}
    bpm, confidence, agreement = _agreement(list(primary.values()))
    secondary_bpm = 0.0
    related_tempo_candidates = []

    if role == "vocal":
        vocal_env = librosa.onset.onset_strength(
            y=y, sr=sr, hop_length=hop, lag=2, max_size=5,
            aggregate=np.median,
        )
        vocal = _measure_onsets(vocal_env, sr, hop)
        vocal_raw = {
            "vocal flux tracker": vocal["beat tracker"],
            "vocal flux tempogram": vocal["tempogram"],
            "vocal flux autocorrelation": vocal["onset autocorrelation"],
        }
        raw.update(vocal_raw)
        vocal_values = [_canonical_bpm(v) for v in vocal_raw.values()]
        secondary_bpm, _, _ = _agreement(vocal_values)
        # Expose simple metrical relationships as hypotheses, not as a
        # replacement for measured tempo. 3:2 can arise when phrase accents
        # are detected instead of quarter-note beats.
        for name, value in vocal_raw.items():
            base = _canonical_bpm(value)
            candidate = base * 1.5
            if 70 <= candidate <= 180:
                related_tempo_candidates.append({
                    "source": name,
                    "relationship": "3:2",
                    "bpm": float(candidate),
                })

    normalized = {name: _canonical_bpm(value) for name, value in raw.items()
                  if _canonical_bpm(value) > 0}
    return {
        "bpm": bpm, "confidence": confidence, "agreement": agreement,
        "estimates": raw, "normalized_estimates": normalized,
        "secondary_bpm": secondary_bpm,
        "related_tempo_candidates": related_tempo_candidates,
        "beat_count": standard["beat_count"],
        "first_beat_seconds": standard["first_beat_seconds"],
        "beat_interval_ms": standard["beat_interval_ms"],
        "grid_jitter_pct": standard["grid_jitter_pct"],
        "bar_phase_beat": standard["bar_phase_beat"],
        "downbeat_estimate_seconds": standard["downbeat_estimate_seconds"],
        "downbeat_confidence": standard["downbeat_confidence"],
    }


def analyze_audio(file_path: str | Path, role: str = "instrumental") -> dict:
    """Analyze audio with separate primary and vocal-onset estimates."""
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
        **tempo,
    }
