"""Mashup Engineer desktop application entry point."""

import sys

from PySide6.QtWidgets import QApplication

from app.interface.main_window import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Mashup Engineer")
    app.setOrganizationName("Mashup Engineer")
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
