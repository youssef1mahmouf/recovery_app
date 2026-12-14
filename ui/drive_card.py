"""Drive card widget for displaying drive information in the UI."""

from PySide6.QtWidgets import QWidget, QHBoxLayout, QVBoxLayout,QLabel, QFrame
from PySide6.QtCore import Qt

from core.drive_manager import DriveInfo


class DriveCard(QWidget):
    """Widget displaying drive information with scan checkbox."""
    
    def __init__(self, drive_info: DriveInfo, parent=None) -> None:
        super().__init__(parent)
        self.drive_info = drive_info
        self._init_ui()
        
    def _init_ui(self) -> None:
        """Initialize UI components."""
        self.setMinimumHeight(100)
        self.setStyleSheet("""
            QWidget {
                background-color: #FFFFFF;
                border: 1px solid #E0E0E0;
                border-radius: 6px;
                margin: 4px;
            }
            QWidget:hover {
                border: 1px solid #CCCCCC;
            }
        """)
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        
        # Drive icon
        icon_label = QLabel("USB" if self.drive_info.removable else "Disk")
        icon_label.setFixedSize(42, 32)
        icon_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(icon_label)
        
        # Drive info
        info_layout = QVBoxLayout()
        info_layout.setSpacing(2)
        
        device_label = QLabel(self.drive_info.device)
        device_label.setStyleSheet("font-weight: bold; font-size: 13px;")
        info_layout.addWidget(device_label)
        
        type_label = QLabel(f"Type: {self.drive_info.drive_type}")
        type_label.setStyleSheet("color: #666666; font-size: 11px;")
        info_layout.addWidget(type_label)
        
        capacity_label = QLabel(
            f"{self.drive_info.capacity_gb:.1f} GB "
            f"({self.drive_info.free_gb:.1f} GB free)"
        )
        capacity_label.setStyleSheet("color: #666666; font-size: 11px;")
        info_layout.addWidget(capacity_label)
        
        layout.addLayout(info_layout)
        layout.addStretch()
        
        # Checkbox for selection
        from PySide6.QtWidgets import QCheckBox
        self.checkbox = QCheckBox()
        self.checkbox.setChecked(True)
        layout.addWidget(self.checkbox)
        
    def is_checked(self) -> bool:
        """Return whether the drive is selected for scanning."""
        return self.checkbox.isChecked()
