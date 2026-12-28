"""Background worker so audio analysis never freezes the interface."""
from PySide6.QtCore import QObject, Signal, Slot
from app.audio.analyzer import analyze_audio


class AnalysisWorker(QObject):
    finished = Signal(dict, dict)
    failed = Signal(str)

    def __init__(self, instrumental_path: str, vocal_path: str):
        super().__init__()
        self.instrumental_path = instrumental_path
        self.vocal_path = vocal_path

    @Slot()
    def run(self):
        try:
            instrumental = analyze_audio(self.instrumental_path, role="instrumental")
            vocal = analyze_audio(self.vocal_path, role="vocal")

            # Build a non-destructive synchronization proposal from the
            # explicitly unconfirmed 3:2 pulse hypothesis. Do not render audio
            # or treat the candidate as verified tempo at this stage.
            candidates = vocal.get("related_tempo_candidates", [])
            candidate = candidates[0]["bpm"] if candidates else 0.0
            master_bpm = instrumental.get("bpm", 0.0)
            if candidate > 0 and master_bpm > 0:
                stretch_rate = master_bpm / candidate
                vocal["sync_test_plan"] = {
                    "candidate_bpm": float(candidate),
                    "master_bpm": float(master_bpm),
                    "stretch_rate": float(stretch_rate),
                    "duration_change_pct": float((1.0 / stretch_rate - 1.0) * 100.0),
                    "status": "UNVERIFIED — LISTENING TEST REQUIRED",
                }
            self.finished.emit(instrumental, vocal)
        except Exception as exc:
            self.failed.emit(f"{type(exc).__name__}: {exc}")
