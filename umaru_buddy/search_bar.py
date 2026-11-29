"""Small web-search dialog opened from the buddy shortcut."""

from urllib.parse import quote_plus

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLineEdit, QPushButton, QVBoxLayout


class SearchBar(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Search the web")
        self.setMinimumWidth(360)
        self.query = QLineEdit(self)
        self.query.setPlaceholderText("Search Google…")
        search = QPushButton("Search", self)
        search.clicked.connect(self.open_search)
        self.query.returnPressed.connect(self.open_search)
        row = QHBoxLayout()
        row.addWidget(self.query)
        row.addWidget(search)
        layout = QVBoxLayout(self)
        layout.addLayout(row)

    def open_search(self) -> None:
        query = self.query.text().strip()
        if query:
            QDesktopServices.openUrl(QUrl(f"https://www.google.com/search?q={quote_plus(query)}"))
            self.accept()
