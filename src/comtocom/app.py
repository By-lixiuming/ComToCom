from __future__ import annotations

import os
from pathlib import Path

from PyQt6.QtWidgets import QApplication

from comtocom.ui.main_window import MainWindow
from comtocom.ui.viewmodels import AppContext


def create_application(argv: list[str]) -> QApplication:
    app = QApplication.instance()
    if app is None:
        app = QApplication(argv)
    app.setApplicationName("ComToCom")
    return app


def build_main_window() -> MainWindow:
    create_application([])
    config_dir = Path(os.environ.get("COMTOCOM_CONFIG_DIR", Path.home() / ".comtocom"))
    context = AppContext(config_dir)
    return MainWindow(context=context)


def main() -> int:
    app = create_application([])
    window = build_main_window()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
