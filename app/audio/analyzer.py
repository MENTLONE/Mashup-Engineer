"""Audio analysis primitives for Mashup Engineer."""

from pathlib import Path

import librosa
import numpy as np


# Krumhansl-Schmuckler key profiles, ordered C through B.
_MAJOR = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09,
                   2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
_MINOR = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53,
                   2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
_NOTES = ["C", "C♯", "D", "D♯", "E", "F",
          "F♯", "G", "G♯", "A", "A♯", "B"]


def analyze_audio(file_path: str | Path) -> dict:
    """Return duration, sample rate, tempo and estimated musical key."""
    path = Path(file_path)
    y, sr = librosa.load(str(path), sr=22050, mono=True)
    if y.size == 0:
        raise ValueError("The selected audio file contains no readable audio.")

    tempo, beat_frames = librosa.beat.beat_track(y=y, sr=sr, trim=False)
    bpm = float(np.asarray(tempo).reshape(-1)[0])
    if not np.isfinite(bpm) or bpm <= 0:
        bpm = 0.0

    chroma = librosa.feature.chroma_stft(y=y, sr=sr)
    chroma_mean = np.mean(chroma, axis=1)
    scores = []
    for profile in (_MAJOR, _MINOR):
        rotated = [
            np.corrcoef(chroma_mean, np.roll(profile, shift))[0, 1]
            for shift in range(12)
        ]
        scores.extend(rotated)

    best = int(np.nanargmax(np.nan_to_num(scores, nan=-1.0)))
    mode = "Major" if best < 12 else "Minor"
    note = _NOTES[best % 12]
    return {
        "filename": path.name,
        "duration_seconds": float(librosa.get_duration(y=y, sr=sr)),
        "sample_rate": int(sr),
        "bpm": bpm,
        "key": f"{note} {mode}",
        "beat_count": int(len(beat_frames)),
    }
