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
            self.finished.emit(instrumental, vocal)
        except Exception as exc:
            self.failed.emit(f"{type(exc).__name__}: {exc}")
