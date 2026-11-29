"""Small speech-cloud popup used for buddy messages and errors."""

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QLabel, QFrame, QVBoxLayout


class SpeechCloud(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent, Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setObjectName("speechCloud")
        self.setStyleSheet(
            "QFrame#speechCloud { background: #fff8df; border: 2px solid #e8b94f; "
            "border-radius: 14px; } QLabel { color: #342b1d; padding: 8px; }"
        )
        self.label = QLabel(wordWrap=True)
        self.label.setMinimumWidth(190)
        self.label.setMaximumWidth(300)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 3, 5, 3)
        layout.addWidget(self.label)
        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.timeout.connect(self.hide)

    def say(self, text: str, duration_ms: int = 6000) -> None:
        self.label.setText(text)
        self.adjustSize()
        self.show()
        self.raise_()
        self._hide_timer.start(duration_ms)
