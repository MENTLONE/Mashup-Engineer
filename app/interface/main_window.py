"""Main retro-futuristic workspace for Mashup Engineer."""

from pathlib import Path

from PySide6.QtCore import QThread, QUrl, Qt
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtWidgets import (
    QFileDialog, QFrame, QHBoxLayout, QLabel, QMainWindow,
    QMessageBox, QPushButton, QSlider, QVBoxLayout, QWidget,
)

from app.audio.worker import AnalysisWorker, SyncRenderWorker, MixRenderWorker


STYLE = """
QMainWindow, QWidget#root { background: #111713; color: #d8e6d5; font-family: "Segoe UI"; }
QLabel { color: #d8e6d5; }
QLabel#brand { color: #a8ff60; font-size: 25px; font-weight: 700; letter-spacing: 2px; }
QLabel#subtitle { color: #78917a; font-size: 10px; letter-spacing: 3px; }
QFrame#panel { background: #19231c; border: 1px solid #38543a; border-radius: 8px; }
QLabel#panelTitle { color: #a8ff60; font-size: 12px; font-weight: 700; letter-spacing: 2px; }
QLabel#trackName { color: #eff8e9; font-size: 15px; font-weight: 600; }
QLabel#trackHint, QLabel#muted { color: #829783; font-size: 11px; }
QLabel#analysis { color: #caff9a; font-size: 12px; }
QPushButton { background: #25372a; color: #caff9a; border: 1px solid #648b4b; border-radius: 5px; padding: 10px 16px; font-weight: 600; }
QPushButton:hover { background: #304b32; border-color: #a8ff60; }
QPushButton:disabled { color: #71816f; background: #1b241d; border-color: #354337; }
QPushButton#generate { background: #a8ff60; color: #102010; border: 2px solid #d1ff9f; font-size: 14px; padding: 14px 24px; }
QPushButton#generate:hover { background: #c1ff8a; }
QLabel#status { color: #a8ff60; background: #101a13; border: 1px solid #38543a; border-radius: 4px; padding: 8px; }
"""


class TrackPanel(QFrame):
    def __init__(self, title: str, role: str, parent=None):
        super().__init__(parent)
        self.setObjectName("panel")
        self.file_path: Path | None = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(10)
        heading = QLabel(title)
        heading.setObjectName("panelTitle")
        layout.addWidget(heading)
        self.name_label = QLabel("No audio loaded")
        self.name_label.setObjectName("trackName")
        self.name_label.setWordWrap(True)
        layout.addWidget(self.name_label)
        hint = QLabel(role)
        hint.setObjectName("trackHint")
        layout.addWidget(hint)
        self.details = QLabel("Waiting for source file  •  WAV / AIFF / FLAC / MP3")
        self.details.setObjectName("muted")
        self.details.setWordWrap(True)
        layout.addWidget(self.details)
        self.analysis = QLabel("ANALYSIS  //  PENDING")
        self.analysis.setObjectName("analysis")
        self.analysis.setWordWrap(True)
        layout.addWidget(self.analysis)
        self.load_button = QPushButton("＋  LOAD AUDIO")
        layout.addWidget(self.load_button)

    def set_file(self, path: str) -> None:
        self.file_path = Path(path)
        self.name_label.setText(self.file_path.name)
        self.details.setText("Loaded locally")
        self.analysis.setText("ANALYSIS  //  READY TO SCAN")


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Mashup Engineer")
        self.resize(1040, 700)
        self.setMinimumSize(820, 580)
        self.setStyleSheet(STYLE)
        self._thread = None
        self._worker = None
        self._analysis_results = None
        self._preview_path = None
        self.player = QMediaPlayer(self)
        self.audio_output = QAudioOutput(self)
        self.player.setAudioOutput(self.audio_output)
        self.audio_output.setVolume(0.85)

        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        page = QVBoxLayout(root)
        page.setContentsMargins(30, 24, 30, 24)
        page.setSpacing(18)

        header = QHBoxLayout()
        brand_block = QVBoxLayout()
        brand = QLabel("MASHUP ENGINEER")
        brand.setObjectName("brand")
        subtitle = QLabel("AUTOMATED AUDIO WORKSTATION  //  BUILD 0023")
        subtitle.setObjectName("subtitle")
        brand_block.addWidget(brand)
        brand_block.addWidget(subtitle)
        header.addLayout(brand_block)
        header.addStretch()
        badge = QLabel("●  SYSTEM READY")
        badge.setObjectName("status")
        header.addWidget(badge)
        page.addLayout(header)

        divider = QFrame()
        divider.setFrameShape(QFrame.Shape.HLine)
        divider.setStyleSheet("color: #38543a;")
        page.addWidget(divider)
        section = QLabel("SOURCE DECKS")
        section.setObjectName("panelTitle")
        page.addWidget(section)

        decks = QHBoxLayout()
        decks.setSpacing(16)
        self.instrumental = TrackPanel("01  INSTRUMENTAL", "MASTER CLOCK  •  RHYTHM BED")
        self.vocal = TrackPanel("02  VOCAL / ACAPELLA", "VOCAL SOURCE  •  SYNC TARGET")
        self.instrumental.load_button.clicked.connect(lambda: self.load_track(self.instrumental))
        self.vocal.load_button.clicked.connect(lambda: self.load_track(self.vocal))
        decks.addWidget(self.instrumental)
        decks.addWidget(self.vocal)
        page.addLayout(decks)

        preview = QFrame()
        preview.setObjectName("panel")
        preview_layout = QVBoxLayout(preview)
        preview_layout.setContentsMargins(18, 14, 18, 14)
        preview_layout.setSpacing(9)
        preview_title = QLabel("MASHUP PREVIEW  //  AUDITION BEFORE EXPORT")
        preview_title.setObjectName("panelTitle")
        preview_layout.addWidget(preview_title)
        self.preview_status = QLabel("No preview yet. Analyze sources, then generate a mashup.")
        self.preview_status.setObjectName("muted")
        preview_layout.addWidget(self.preview_status)
        preview_controls = QHBoxLayout()
        self.play_button = QPushButton("▶  PLAY")
        self.play_button.setEnabled(False)
        self.play_button.clicked.connect(self.toggle_playback)
        preview_controls.addWidget(self.play_button)
        self.position_slider = QSlider(Qt.Orientation.Horizontal)
        self.position_slider.setRange(0, 0)
        self.position_slider.sliderMoved.connect(self.player.setPosition)
        preview_controls.addWidget(self.position_slider, 1)
        self.time_label = QLabel("00:00 / 00:00")
        self.time_label.setObjectName("muted")
        preview_controls.addWidget(self.time_label)
        self.export_button = QPushButton("↓  EXPORT APPROVED MIX")
        self.export_button.setEnabled(False)
        self.export_button.clicked.connect(self.export_preview)
        preview_controls.addWidget(self.export_button)
        preview_layout.addLayout(preview_controls)
        self.player.positionChanged.connect(self.update_playback_position)
        self.player.durationChanged.connect(self.update_playback_duration)
        self.player.playbackStateChanged.connect(self.update_play_button)
        page.addWidget(preview)
        page.addStretch()

        controls = QFrame()
        controls.setObjectName("panel")
        controls_layout = QVBoxLayout(controls)
        controls_layout.setContentsMargins(18, 16, 18, 16)
        controls_layout.setSpacing(12)
        controls_title = QLabel("ENGINE CONTROLS")
        controls_title.setObjectName("panelTitle")
        controls_layout.addWidget(controls_title)
        info = QLabel("Cross-check tempo using three estimators. Half-time and double-time readings are normalized; low agreement is flagged for review.")
        info.setWordWrap(True)
        info.setObjectName("muted")
        controls_layout.addWidget(info)
        action_row = QHBoxLayout()
        action_row.addStretch()
        self.generate_button = QPushButton("⌁  ANALYZE SOURCES")
        self.generate_button.setObjectName("generate")
        self.generate_button.clicked.connect(self.handle_primary_action)
        action_row.addWidget(self.generate_button)
        controls_layout.addLayout(action_row)
        page.addWidget(controls)
        self.statusBar().showMessage("READY  //  Load source audio to begin")

    def load_track(self, panel: TrackPanel) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Select audio file", "",
            "Audio files (*.wav *.wave *.aiff *.aif *.flac *.mp3 *.ogg);;All files (*.*)",
        )
        if path:
            panel.set_file(path)
            # Any source change invalidates the previous analysis and render plan.
            self._analysis_results = None
            self._preview_path = None
            self.player.stop()
            self.player.setSource(QUrl())
            self.play_button.setEnabled(False)
            self.export_button.setEnabled(False)
            self.preview_status.setText("Source changed. Generate a new preview.")
            self.generate_button.setText("⌁  ANALYZE SOURCES")
            self.statusBar().showMessage(
                f"LOADED  //  {Path(path).name}  •  REANALYSIS REQUIRED"
            )

    def handle_primary_action(self) -> None:
        if self._analysis_results:
            self.render_first_mix()
        else:
            self.analyze_sources()

    def analyze_sources(self) -> None:
        if not self.instrumental.file_path or not self.vocal.file_path:
            QMessageBox.information(self, "Two source tracks required",
                                    "Load an instrumental and an acapella before analysis.")
            return
        self.generate_button.setEnabled(False)
        self.generate_button.setText("◌  ANALYZING...")
        self.instrumental.analysis.setText("ANALYSIS  //  SCANNING...")
        self.vocal.analysis.setText("ANALYSIS  //  SCANNING...")
        self.statusBar().showMessage("ANALYZING  //  Reading audio and estimating tempo/key")

        self._thread = QThread(self)
        self._worker = AnalysisWorker(str(self.instrumental.file_path), str(self.vocal.file_path))
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.finished.connect(self.analysis_complete)
        self._worker.failed.connect(self.analysis_failed)
        self._worker.finished.connect(self._thread.quit)
        self._worker.failed.connect(self._thread.quit)
        self._thread.finished.connect(self._worker.deleteLater)
        self._thread.finished.connect(self._thread.deleteLater)
        self._thread.finished.connect(self._analysis_thread_finished)
        self._thread.start()

    def analysis_complete(self, instrumental: dict, vocal: dict) -> None:
        self._analysis_results = (instrumental, vocal)
        self._show_analysis(self.instrumental, instrumental)
        self._show_analysis(self.vocal, vocal)
        if vocal.get("sync_test_plan"):
            self.generate_button.setText("⌁  GENERATE PREVIEW")
        difference = vocal["bpm"] - instrumental["bpm"]
        self.statusBar().showMessage(
            f"ANALYSIS COMPLETE  //  TEMPO DIFFERENCE: {difference:+.2f} BPM"
        )

    def _show_analysis(self, panel: TrackPanel, result: dict) -> None:
        minutes, seconds = divmod(int(result["duration_seconds"]), 60)
        bpm_text = f'{result["bpm"]:.1f} BPM' if result["bpm"] else "Not detected"
        estimates = result.get("normalized_estimates", {})
        methods = ("  •  ".join(
            f'{name}: {value:.1f}' for name, value in estimates.items()
        ) if estimates else "No usable estimator readings")
        panel.analysis.setText(
            f'KEY  {result["key"]}   •   TEMPO  {bpm_text}\n'
            f'DURATION  {minutes}:{seconds:02d}   •   DECODED  {result["sample_rate"]:,} Hz\n'
            f'AGREEMENT  {result["confidence"]}%  •  {result["agreement"]}\n'
            f'ESTIMATORS  {methods}\n'
            f'BEAT GRID  {result.get("beat_count", 0)} beats  •  '
            f'FIRST DETECTED  {result.get("first_beat_seconds", 0):.2f}s  •  '
            f'INTERVAL  {result.get("beat_interval_ms", 0):.1f}ms  •  '
            f'JITTER  {result.get("grid_jitter_pct", 0):.1f}%\n'
            f'BAR PHASE EST.  BEAT {result.get("bar_phase_beat", 0)}  •  '
            f'DOWNBEAT OFFSET EST.  {result.get("downbeat_estimate_seconds", 0):.2f}s  •  '
            f'ACCENT CONFIDENCE  {result.get("downbeat_confidence", 0):.0f}%' + (
                f'\nVOCAL PASS  {result["secondary_bpm"]:.1f} BPM (separate estimate)'
                if result.get("secondary_bpm", 0) else ""
            ) + (
                f'\nRELATED PULSE HYPOTHESIS  '
                f'{result["related_tempo_candidates"][0]["bpm"]:.1f} BPM '
                f'(3:2 relationship; unconfirmed)'
                if result.get("related_tempo_candidates") else ""
            ) + (
                f'\nSYNC TEST PLAN  {result["sync_test_plan"]["candidate_bpm"]:.1f} → '
                f'{result["sync_test_plan"]["master_bpm"]:.1f} BPM  •  '
                f'STRETCH RATE {result["sync_test_plan"]["stretch_rate"]:.4f}  •  '
                f'DURATION +{result["sync_test_plan"]["duration_change_pct"]:.2f}%'
                if result.get("sync_test_plan") else ""
            )
        )

    def render_first_mix(self) -> None:
        if not self._analysis_results or not self.instrumental.file_path or not self.vocal.file_path:
            return
        instrumental, vocal = self._analysis_results
        if not vocal.get("bpm", 0) or vocal["bpm"] <= 0:
            QMessageBox.warning(self, "No vocal tempo",
                                "No usable primary vocal BPM estimate is available.")
            return
        self.generate_button.setEnabled(False)
        self.generate_button.setText("◌  MIXING TRACKS...")
        self.statusBar().showMessage(
            f"FORCING TEMPO  //  Vocal {vocal['bpm']:.1f} BPM → "
            f"Instrumental {instrumental['bpm']:.1f} BPM; preserving vocal pitch"
        )
        self._thread = QThread(self)
        self._worker = MixRenderWorker(
            str(self.instrumental.file_path), str(self.vocal.file_path),
            instrumental, vocal
        )
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.finished.connect(self.mix_complete)
        self._worker.failed.connect(self.analysis_failed)
        self._worker.finished.connect(self._thread.quit)
        self._worker.failed.connect(self._thread.quit)
        self._thread.finished.connect(self._worker.deleteLater)
        self._thread.finished.connect(self._thread.deleteLater)
        self._thread.finished.connect(self._analysis_thread_finished)
        self._thread.start()

    def mix_complete(self, result: dict) -> None:
        self._preview_path = Path(result["path"])
        self.player.setSource(QUrl.fromLocalFile(str(self._preview_path.resolve())))
        self.play_button.setEnabled(True)
        self.export_button.setEnabled(True)
        self.preview_status.setText(
            f'PREVIEW READY  //  {result["duration_seconds"]:.1f}s  •  '
            f'{result["sample_rate"]:,} Hz  •  '
            f'4/4 BAR ALIGN  •  PITCH PRESERVED  •  '
            f'BPM {self._analysis_results[1]["bpm"]:.1f} → '
            f'{self._analysis_results[0]["bpm"]:.1f}  •  '
            f'STRETCH {result["vocal_stretch_rate"]:.4f}  •  '
            f'PEAK {result["peak_dbfs"]:.1f} dBFS'
        )
        self.generate_button.setText("⌁  REGENERATE PREVIEW")
        self.statusBar().showMessage(
            f'PREVIEW READY  //  Vocal centered and aligned to the 4/4 bar grid; '
            f'original vocal pitch preserved (entry offset {result["vocal_offset_seconds"]:.2f}s)'
        )

    def toggle_playback(self) -> None:
        if self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.player.pause()
        else:
            self.player.play()

    def update_play_button(self, state) -> None:
        playing = state == QMediaPlayer.PlaybackState.PlayingState
        self.play_button.setText("Ⅱ  PAUSE" if playing else "▶  PLAY")

    def update_playback_position(self, position: int) -> None:
        if not self.position_slider.isSliderDown():
            self.position_slider.setValue(position)
        self.update_time_label(position, self.player.duration())

    def update_playback_duration(self, duration: int) -> None:
        self.position_slider.setRange(0, duration)
        self.update_time_label(self.player.position(), duration)

    def update_time_label(self, position: int, duration: int) -> None:
        def clock(milliseconds):
            total = max(0, milliseconds // 1000)
            return f"{total // 60:02d}:{total % 60:02d}"
        self.time_label.setText(f"{clock(position)} / {clock(duration)}")

    def export_preview(self) -> None:
        if not self._preview_path or not self._preview_path.exists():
            QMessageBox.warning(self, "No preview", "Generate a preview before exporting.")
            return
        suggested = str(Path("exports") / "Mashup_Engineer_Mashup.wav")
        destination, _ = QFileDialog.getSaveFileName(
            self, "Export approved mashup", suggested, "WAV audio (*.wav)"
        )
        if not destination:
            return
        if not destination.lower().endswith(".wav"):
            destination += ".wav"
        try:
            self.player.pause()
            Path(destination).parent.mkdir(parents=True, exist_ok=True)
            from shutil import copy2
            copy2(self._preview_path, destination)
            self.statusBar().showMessage(f"EXPORTED  //  {destination}")
            QMessageBox.information(self, "Mashup exported", f"Approved mashup saved to:\\n{destination}")
        except Exception as exc:
            QMessageBox.critical(self, "Export failed", str(exc))

    def render_sync_test(self) -> None:
        if not self._analysis_results or not self.vocal.file_path:
            return
        instrumental, vocal = self._analysis_results
        candidates = vocal.get("related_tempo_candidates", [])
        if not candidates:
            QMessageBox.warning(self, "No sync candidate",
                                "No usable vocal tempo hypothesis is available.")
            return
        candidate_bpm = candidates[0]["bpm"]
        master_bpm = instrumental["bpm"]
        self.generate_button.setEnabled(False)
        self.generate_button.setText("◌  RENDERING TEST...")
        self.statusBar().showMessage("RENDERING  //  Pitch-preserving vocal sync test")
        self._thread = QThread(self)
        self._worker = SyncRenderWorker(str(self.vocal.file_path), master_bpm, candidate_bpm)
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.finished.connect(self.sync_test_complete)
        self._worker.failed.connect(self.analysis_failed)
        self._worker.finished.connect(self._thread.quit)
        self._worker.failed.connect(self._thread.quit)
        self._thread.finished.connect(self._worker.deleteLater)
        self._thread.finished.connect(self._thread.deleteLater)
        self._thread.finished.connect(self._analysis_thread_finished)
        self._thread.start()

    def sync_test_complete(self, result: dict) -> None:
        self.statusBar().showMessage("SYNC TEST RENDERED  //  Listening validation required")
        QMessageBox.information(
            self, "Vocal sync test created",
            "A pitch-preserving tempo test was rendered. This is the vocal only, "
            "not the finished mashup.\n\n"
            f'File: {result["path"]}\n'
            f'Duration: {result["original_duration"]:.1f}s → '
            f'{result["rendered_duration"]:.1f}s\n\n'
            "Please listen to it and compare it with the original before we trust "
            "the tempo hypothesis."
        )

    def analysis_failed(self, message: str) -> None:
        self.instrumental.analysis.setText("ANALYSIS  //  FAILED")
        self.vocal.analysis.setText("ANALYSIS  //  FAILED")
        QMessageBox.critical(self, "Audio analysis failed", message)
        self.statusBar().showMessage("ANALYSIS FAILED  //  Check the selected audio files")

    def _analysis_thread_finished(self) -> None:
        self.generate_button.setEnabled(True)
        self.generate_button.setText(
            ("⌁  REGENERATE PREVIEW" if self._preview_path else "⌁  GENERATE PREVIEW")
            if self._analysis_results else "⌁  ANALYZE SOURCES"
        )
        self._worker = None
        self._thread = None
