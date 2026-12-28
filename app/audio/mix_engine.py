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
                     output_dir="preview", instrumental_gain=0.82, vocal_gain=0.78):
    """Create a temporary audition preview; beat markers are heuristic."""
    if master_bpm <= 0 or candidate_bpm <= 0:
        raise ValueError("Valid master and vocal tempo candidates are required.")
    rate = master_bpm / candidate_bpm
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
    # Find the actual vocal activity, ignoring leading/trailing silence.
    mono_voice = np.mean(stretched, axis=1)
    active = librosa.effects.split(
        mono_voice, top_db=35, frame_length=2048, hop_length=512
    )
    if len(active):
        active_start = float(active[0][0]) / target_sr
        active_end = float(active[-1][1]) / target_sr
    else:
        active_start, active_end = 0.0, float(len(stretched)) / target_sr

    bed_duration = float(len(bed)) / target_sr
    active_center = (active_start + active_end) / 2.0
    # Center the performance, not the file's leading silence, in the instrumental.
    desired_offset = (bed_duration / 2.0) - active_center
    max_offset = max(0.0, bed_duration - (len(stretched) / target_sr))
    desired_offset = float(np.clip(desired_offset, 0.0, max_offset))

    # Treat dance music as a 4/4 playground: align the vocal entry to the
    # nearest instrumental bar line (four beats), not merely any beat.
    beat_interval = 60.0 / float(master_bpm)
    bar_interval = beat_interval * 4.0
    anchor = max(0.0, float(instrumental_first_beat))
    if bar_interval > 0 and np.isfinite(bar_interval):
        bar_index = round((desired_offset - anchor) / bar_interval)
        snapped_offset = anchor + bar_index * bar_interval
        if 0.0 <= snapped_offset <= max_offset:
            desired_offset = snapped_offset
    offset = desired_offset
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
    destination = out_dir / "Mashup_Engineer_Preview.wav"
    sf.write(str(destination), mix, target_sr, subtype="PCM_24")
    return {
        "path": str(destination.resolve()),
        "duration_seconds": float(len(mix) / target_sr),
        "sample_rate": target_sr,
        "vocal_stretch_rate": float(rate),
        "vocal_offset_seconds": float(offset),
        "vocal_active_start_seconds": float(active_start),
        "vocal_active_end_seconds": float(active_end),
        "vocal_active_center_seconds": float(active_center),
        "placement_mode": "CENTERED VOCAL PERFORMANCE / 4-4 BAR-ALIGNED",
        "meter": "4/4",
        "pitch_preserved": True,
        "pitch_policy": "PRESERVE ORIGINAL VOCAL PITCH; NO KEY MATCHING",
        "peak_dbfs": float(20 * np.log10(max(peak, 1e-9))),
    }
