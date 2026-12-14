"""Preview page for file previews and metadata."""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, QLabel,
    QProgressBar, QScrollArea
)
from PySide6.QtCore import Qt


class PreviewPage(QWidget):
    """Page for displaying file previews and metadata."""
    
    def __init__(self) -> None:
        super().__init__()
        self._init_ui()
        
    def _init_ui(self) -> None:
        """Initialize the user interface."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)
        
        # Title
        title = QLabel("File Preview")
        title.setStyleSheet("font-size: 24px; font-weight: bold; color: #2C3E50;")
        layout.addWidget(title)
        
        # Preview area
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        
        self.preview_area = QWidget()
        self.preview_layout = QVBoxLayout(self.preview_area)
        self.preview_layout.setSpacing(8)
        
        self.scroll.setWidget(self.preview_area)
        layout.addWidget(self.scroll, 1)
        
        # Info
        self.info = QLabel("Select a file to preview")
        self.info.setStyleSheet("color: #666; font-size: 12px; min-height: 50px;")
        self.info.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.info)