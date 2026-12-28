"""Non-destructive vocal time-stretch test rendering."""
from pathlib import Path
import librosa
import soundfile as sf


def render_vocal_sync_test(vocal_path: str, master_bpm: float,
                           candidate_bpm: float, output_dir: str = "exports") -> dict:
    """Render a pitch-preserving tempo test; this is not a finished mashup."""
    if master_bpm <= 0 or candidate_bpm <= 0:
        raise ValueError("Valid master and candidate tempos are required.")
    rate = master_bpm / candidate_bpm
    if not 0.90 <= rate <= 1.10:
        raise ValueError(
            f"Proposed stretch rate {rate:.4f} is outside the safe test range (0.90–1.10)."
        )

    source = Path(vocal_path)
    audio, sample_rate = librosa.load(str(source), sr=22050, mono=False)
    stretched = librosa.effects.time_stretch(audio, rate=rate, axis=-1)

    destination_dir = Path(output_dir)
    destination_dir.mkdir(parents=True, exist_ok=True)
    destination = destination_dir / f"{source.stem}_sync_test_{master_bpm:.1f}bpm.wav"
    sf.write(str(destination), stretched.T if stretched.ndim > 1 else stretched,
             sample_rate, subtype="PCM_24")

    original_duration = audio.shape[-1] / sample_rate
    rendered_duration = stretched.shape[-1] / sample_rate
    return {
        "path": str(destination.resolve()),
        "rate": float(rate),
        "original_duration": float(original_duration),
        "rendered_duration": float(rendered_duration),
        "sample_rate": int(sample_rate),
    }
