"""Run the desktop buddy with ``python3 -m umaru_buddy``."""

import sys

from PySide6.QtWidgets import QApplication

from .buddy import BuddyWindow
from .config import APP_NAME


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setQuitOnLastWindowClosed(True)
    buddy = BuddyWindow()
    buddy.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
