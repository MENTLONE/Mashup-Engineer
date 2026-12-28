"""First-pass instrumental + synchronized vocal mix renderer."""
from pathlib import Path
import numpy as np
import librosa
import soundfile as sf


def _stereo(audio):
    if audio.ndim == 1:
        return np.column_stack((audio, audio))
    if audio.shape[1] == 1:
        return np.repeat(audio, 2, axis=1)
    return audio[:, :2]


def render_first_mix(instrumental_path, vocal_path, master_bpm, candidate_bpm,
                     instrumental_first_beat=0.0, vocal_first_beat=0.0,
                     output_dir="exports", instrumental_gain=0.82, vocal_gain=0.78):
    """Create an exploratory full-length mix; beat markers are heuristic."""
    if master_bpm <= 0 or candidate_bpm <= 0:
        raise ValueError("Valid master and vocal tempo candidates are required.")
    rate = master_bpm / candidate_bpm
    if not 0.90 <= rate <= 1.10:
        raise ValueError(f"Stretch rate {rate:.4f} is outside the safe range.")

    bed, bed_sr = sf.read(instrumental_path, dtype="float32", always_2d=True)
    voice, voice_sr = sf.read(vocal_path, dtype="float32", always_2d=True)
    bed, voice = _stereo(bed), _stereo(voice)
    target_sr = 44100
    if bed_sr != target_sr:
        bed = librosa.resample(bed.T, orig_sr=bed_sr, target_sr=target_sr).T
    if voice_sr != target_sr:
        voice = librosa.resample(voice.T, orig_sr=voice_sr, target_sr=target_sr).T

    stretched = np.column_stack([
        librosa.effects.time_stretch(voice[:, channel], rate=rate)
        for channel in range(2)
    ])
    offset = max(0.0, float(instrumental_first_beat) - float(vocal_first_beat))
    offset_samples = int(round(offset * target_sr))
    mix = np.zeros_like(bed, dtype=np.float32)
    mix[:] = bed * float(instrumental_gain)
    length = min(max(0, len(mix) - offset_samples), len(stretched))
    if length:
        mix[offset_samples:offset_samples + length] += stretched[:length] * float(vocal_gain)

    peak = float(np.max(np.abs(mix))) if mix.size else 0.0
    ceiling = 10 ** (-1.0 / 20.0)
    if peak > ceiling:
        mix *= ceiling / peak
    peak = float(np.max(np.abs(mix))) if mix.size else 0.0
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    destination = out_dir / "Mashup_Engineer_First_Mix.wav"
    sf.write(str(destination), mix, target_sr, subtype="PCM_24")
    return {
        "path": str(destination.resolve()),
        "duration_seconds": float(len(mix) / target_sr),
        "sample_rate": target_sr,
        "vocal_stretch_rate": float(rate),
        "vocal_offset_seconds": float(offset),
        "peak_dbfs": float(20 * np.log10(max(peak, 1e-9))),
    }
