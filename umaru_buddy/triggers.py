"""Background AI request worker; keeps network calls off the UI thread."""

from PySide6.QtCore import QThread, Signal

from .api_client import ask_buddy


class AskWorker(QThread):
    answered = Signal(str)
    failed = Signal(str)

    def __init__(self, prompt: str, parent=None):
        super().__init__(parent)
        self.prompt = prompt

    def run(self) -> None:
        try:
            self.answered.emit(ask_buddy(self.prompt))
        except (RuntimeError, ValueError) as exc:
            self.failed.emit(str(exc))
