"""Window-scoped keyboard shortcuts for search and AI prompts."""

from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import QInputDialog, QWidget

from .search_bar import SearchBar


class BuddyShortcuts:
    def __init__(self, window: QWidget):
        self.window = window
        self.search_shortcut = QShortcut(QKeySequence("Ctrl+Alt+S"), window)
        self.search_shortcut.activated.connect(self.show_search)
        self.ask_shortcut = QShortcut(QKeySequence("Ctrl+Alt+G"), window)
        self.ask_shortcut.activated.connect(self.ask_buddy)

    def show_search(self) -> None:
        SearchBar(self.window).exec()

    def ask_buddy(self) -> None:
        prompt, accepted = QInputDialog.getText(self.window, "Ask Umaru", "What should Umaru help with?")
        if accepted and prompt.strip():
            self.window.ask_ai(prompt.strip())
