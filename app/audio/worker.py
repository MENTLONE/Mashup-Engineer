"""Background workers for analysis and sync-test rendering."""
from PySide6.QtCore import QObject, Signal, Slot
from app.audio.analyzer import analyze_audio
from app.audio.sync_engine import render_vocal_sync_test
from app.audio.mix_engine import render_first_mix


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
            # Use the vocal's primary BPM estimate. Related-pulse hypotheses
            # (such as 3:2) are experimental and must not override the measured tempo.
            candidate = float(vocal.get("bpm", 0.0) or 0.0)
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


class SyncRenderWorker(QObject):
    finished = Signal(dict)
    failed = Signal(str)

    def __init__(self, vocal_path: str, master_bpm: float, candidate_bpm: float):
        super().__init__()
        self.vocal_path = vocal_path
        self.master_bpm = master_bpm
        self.candidate_bpm = candidate_bpm

    @Slot()
    def run(self):
        try:
            result = render_vocal_sync_test(
                self.vocal_path, self.master_bpm, self.candidate_bpm
            )
            self.finished.emit(result)
        except Exception as exc:
            self.failed.emit(f"{type(exc).__name__}: {exc}")



class MixRenderWorker(QObject):
    finished = Signal(dict)
    failed = Signal(str)

    def __init__(self, instrumental_path, vocal_path, instrumental_result, vocal_result):
        super().__init__()
        self.instrumental_path = instrumental_path
        self.vocal_path = vocal_path
        self.instrumental_result = instrumental_result
        self.vocal_result = vocal_result

    @Slot()
    def run(self):
        try:
            # Force the vocal's primary detected tempo to the instrumental BPM.
            candidate_bpm = float(self.vocal_result.get("bpm", 0.0) or 0.0)
            if candidate_bpm <= 0:
                raise ValueError("No valid primary vocal BPM estimate is available.")
            result = render_first_mix(
                self.instrumental_path, self.vocal_path,
                self.instrumental_result["bpm"], candidate_bpm,
                self.instrumental_result.get("first_beat_seconds", 0.0),
                self.vocal_result.get("first_beat_seconds", 0.0),
            )
            self.finished.emit(result)
        except Exception as exc:
            self.failed.emit(f"{type(exc).__name__}: {exc}")
