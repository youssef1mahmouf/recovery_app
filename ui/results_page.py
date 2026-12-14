"""Results page for displaying scan results."""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, QPushButton,
    QLabel, QTableWidget, QTableWidgetItem, QHeaderView
)
from PySide6.QtCore import Qt

from core.scanner import QuickScanResult


class ResultsPage(QWidget):
    """Page displaying scan results."""
    
    def __init__(self) -> None:
        super().__init__()
        self._init_ui()
        
    def _init_ui(self) -> None:
        """Initialize the user interface."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)
        
        # Summary
        self.summary_label = QLabel("No scan results")
        self.summary_label.setStyleSheet("font-size: 14px; color: #666;")
        layout.addWidget(self.summary_label)
        
        # Files table
        self.table = QTableWidget()
        self.table.setColumnCount(3)
        self.table.setHorizontalHeaderLabels(["Name", "Type", "Size"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Resize.Stretch)
        self.table.setAlternatingRowColors(True)
        layout.addWidget(self.table, 1)
        
        # Buttons
        btn_layout = QHBoxLayout()
        
        recover_btn = QPushButton("Recover Selected")
        recover_btn.setStyleSheet("QPushButton { background: #4CAF50; color: white; padding: 6px 12px; border-radius: 4px; }")
        
        all_btn = QPushButton("Recover All")
        all_btn.setStyleSheet("QPushButton { background: #2196F3; color: white; padding: 6px 12px; border-radius: 4px; }")
        
        btn_layout.addWidget(recover_btn)
        btn_layout.addWidget(all_btn)
        btn_layout.addStretch()
        
        layout.addLayout(btn_layout)
    
    def update_results(self, result: QuickScanResult) -> None:
        """Update UI with scan results."""
        self.summary_label.setText(
            f"Scanned {result.drives_scanned} drive(s), found {result.total_files} file(s) in {result.scan_duration:.1f}s"
        )
        
        self.table.setRowCount(result.total_files if result.total_files < 50 else 50)
        for i, file in enumerate(result.files[:50]):
            data = file.to_dict() if hasattr(file, "to_dict") else file
            name_item = QTableWidgetItem(data.get("file_name", "unknown"))
            type_item = QTableWidgetItem(data.get("file_type", "unknown"))
            size = data.get("file_size", 0)
            size_text = f"{size / 1024:.1f} KB" if size else "unknown"
            size_item = QTableWidgetItem(size_text)
            
            self.table.setItem(i, 0, name_item)
            self.table.setItem(i, 1, type_item)
            self.table.setItem(i, 2, size_item)
