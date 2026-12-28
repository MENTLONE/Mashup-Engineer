"""Main retro-futuristic workspace for Mashup Engineer."""

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


STYLE = """
QMainWindow, QWidget#root {
    background: #111713;
    color: #d8e6d5;
    font-family: "Segoe UI";
}
QLabel { color: #d8e6d5; }
QLabel#brand {
    color: #a8ff60;
    font-size: 25px;
    font-weight: 700;
    letter-spacing: 2px;
}
QLabel#subtitle {
    color: #78917a;
    font-size: 10px;
    letter-spacing: 3px;
}
QFrame#panel {
    background: #19231c;
    border: 1px solid #38543a;
    border-radius: 8px;
}
QLabel#panelTitle {
    color: #a8ff60;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 2px;
}
QLabel#trackName {
    color: #eff8e9;
    font-size: 15px;
    font-weight: 600;
}
QLabel#trackHint, QLabel#muted {
    color: #829783;
    font-size: 11px;
}
QPushButton {
    background: #25372a;
    color: #caff9a;
    border: 1px solid #648b4b;
    border-radius: 5px;
    padding: 10px 16px;
    font-weight: 600;
}
QPushButton:hover { background: #304b32; border-color: #a8ff60; }
QPushButton#generate {
    background: #a8ff60;
    color: #102010;
    border: 2px solid #d1ff9f;
    font-size: 14px;
    padding: 14px 24px;
}
QPushButton#generate:hover { background: #c1ff8a; }
QLabel#status {
    color: #a8ff60;
    background: #101a13;
    border: 1px solid #38543a;
    border-radius: 4px;
    padding: 8px;
}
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
        layout.addWidget(self.details)

        self.load_button = QPushButton("＋  LOAD AUDIO")
        layout.addWidget(self.load_button)

    def set_file(self, path: str) -> None:
        self.file_path = Path(path)
        self.name_label.setText(self.file_path.name)
        self.details.setText("Loaded locally  •  Analysis not run yet")


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Mashup Engineer")
        self.resize(1040, 700)
        self.setMinimumSize(820, 580)
        self.setStyleSheet(STYLE)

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
        subtitle = QLabel("AUTOMATED AUDIO WORKSTATION  //  BUILD 0001")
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
        self.instrumental = TrackPanel(
            "01  INSTRUMENTAL", "MASTER CLOCK  •  RHYTHM BED"
        )
        self.vocal = TrackPanel(
            "02  VOCAL / ACAPELLA", "VOCAL SOURCE  •  SYNC TARGET"
        )
        self.instrumental.load_button.clicked.connect(
            lambda: self.load_track(self.instrumental)
        )
        self.vocal.load_button.clicked.connect(
            lambda: self.load_track(self.vocal)
        )
        decks.addWidget(self.instrumental)
        decks.addWidget(self.vocal)
        page.addLayout(decks)

        page.addStretch()

        controls = QFrame()
        controls.setObjectName("panel")
        controls_layout = QVBoxLayout(controls)
        controls_layout.setContentsMargins(18, 16, 18, 16)
        controls_layout.setSpacing(12)
        controls_title = QLabel("ENGINE CONTROLS")
        controls_title.setObjectName("panelTitle")
        controls_layout.addWidget(controls_title)

        info = QLabel(
            "Load an instrumental and an acapella to prepare a new mashup. "
            "Tempo analysis, beat-grid alignment and arrangement controls "
            "will be connected in the next development stages."
        )
        info.setWordWrap(True)
        info.setObjectName("muted")
        controls_layout.addWidget(info)

        action_row = QHBoxLayout()
        action_row.addStretch()
        self.generate_button = QPushButton("✦  GENERATE MASHUP")
        self.generate_button.setObjectName("generate")
        self.generate_button.clicked.connect(self.generate_notice)
        action_row.addWidget(self.generate_button)
        controls_layout.addLayout(action_row)
        page.addWidget(controls)

        self.statusBar().showMessage("READY  //  Load source audio to begin")

    def load_track(self, panel: TrackPanel) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select audio file",
            "",
            "Audio files (*.wav *.wave *.aiff *.aif *.flac *.mp3 *.ogg);;All files (*.*)",
        )
        if path:
            panel.set_file(path)
            self.statusBar().showMessage(f"LOADED  //  {Path(path).name}")

    def generate_notice(self) -> None:
        if not self.instrumental.file_path or not self.vocal.file_path:
            QMessageBox.information(
                self,
                "Two source tracks required",
                "Load an instrumental and an acapella before generating a mashup.",
            )
            return
        QMessageBox.information(
            self,
            "Engine under construction",
            "Both source files are loaded. Audio analysis and rendering are the next modules to connect.",
        )
