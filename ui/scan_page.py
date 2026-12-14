"""Scan page for drive selection and scanning operations."""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, QPushButton,
    QLabel, QProgressBar, QFrame, QScrollArea, QSpacerItem,
    QSizePolicy, QMessageBox, QCheckBox
)
from PySide6.QtCore import Qt

from core.drive_manager import DriveManager
from core.scanner import QuickScanner, QuickScanResult, RecoverableFile
from core.deep_scan import DeepScanner
from core.file_carver import FileCarver


class ScanPage(QWidget):
    """Scan page for selecting drives and performing scans."""
    
    def __init__(self) -> None:
        super().__init__()
        self.scan_results: QuickScanResult = QuickScanResult()
        self.drive_cards = []
        
        self._init_ui()
        
    def _init_ui(self) -> None:
        """Initialize the user interface."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)
        
        # Title
        title = QLabel("Drive Scanner")
        title.setStyleSheet("font-size: 24px; font-weight: bold; color: #2C3E50;")
        layout.addWidget(title)
        
        # Drives group
        drives_group = QGroupBox("Available Drives")
        drives_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 1px solid #DDDDDD;
                border-radius: 6px;
                margin: 4px 0;
                padding: 8px;
            }
        """)
        drives_layout = QVBoxLayout(drives_group)
        
        # Scroll area for drives
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        
        self.drives_container = QWidget()
        self.drives_layout = QVBoxLayout(self.drives_container)
        self.drives_layout.setSpacing(6)
        
        self.scroll_area.setWidget(self.drives_container)
        drives_layout.addWidget(self.scroll_area)
        
        # Load drives
        try:
            drives = DriveManager().scan_drives()
            for drive in drives:
                from ui.drive_card import DriveCard
                card = DriveCard(drive)
                self.drive_cards.append(card)
                self.drives_layout.addWidget(card)
        except Exception as e:
            error_label = QLabel(f"Error: {e}")
            error_label.setStyleSheet("color: #ff5555;")
            drives_layout.addWidget(error_label)
        
        layout.addWidget(drives_group, 1)
        
        # Controls
        controls_layout = QHBoxLayout()
        
        self.quick_scan_btn = QPushButton("Quick Scan")
        self.quick_scan_btn.clicked.connect(self._on_quick_scan)
        
        self.deep_scan_btn = QPushButton("Deep Scan")
        self.deep_scan_btn.clicked.connect(self._on_deep_scan)
        
        self.include_cb = QCheckBox("Include removable")
        self.include_cb.setChecked(True)
        
        controls_layout.addWidget(self.quick_scan_btn)
        controls_layout.addWidget(self.deep_scan_btn)
        controls_layout.addStretch()
        controls_layout.addWidget(self.include_cb)
        
        layout.addLayout(controls_layout)
        
        # Progress
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)
        self.progress_label = QLabel("")
        layout.addWidget(self.progress_label)
        
        # Results
        self.results_label = QLabel("No scan performed")
        self.results_label.setStyleSheet("""
            QLabel { color: #666; font-size: 12px; min-height: 30px; 
                     padding: 8px; border: 1px solid #EEE; border-radius: 4px; }
        """)
        self.results_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.results_label)
    
    def _get_selected_drives(self) -> list:
        """Get selected drives."""
        return [
            card.drive_info for card in self.drive_cards
            if card.is_checked() and (self.include_cb.isChecked() or not card.drive_info.removable)
        ]
    
    def _on_quick_scan(self) -> None:
        """Handle quick scan."""
        drives = self._get_selected_drives()
        if not drives:
            QMessageBox.information(self, "No Drives", "No drives selected.")
            return
        
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 0)
        self.progress_label.setText("Scanning...")
        
        scanner = QuickScanner()
        self.scan_results = scanner.scan(drives=drives)
        self.progress_bar.setVisible(False)
        self.progress_label.setText("")
        
        self._update_summary()

    def _on_deep_scan(self) -> None:
        """Run signature-based scanning over files on selected drives."""
        drives = self._get_selected_drives()
        if not drives:
            QMessageBox.information(self, "No Drives", "No drives selected.")
            return
        self.deep_scan_btn.setEnabled(False)
        self.quick_scan_btn.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 0)
        self.progress_label.setText("Scanning file signatures…")
        try:
            result = QuickScanResult()
            scanner = DeepScanner(FileCarver())
            for drive in drives:
                deep_result = scanner.deep_scan(drive.mountpoint)
                result.files.extend(
                    RecoverableFile(
                        file_path=item["file_path"],
                        file_name=item["file_name"],
                        file_extension=item["file_extension"],
                        file_size=item["file_size"],
                        location=drive.mountpoint,
                        file_type=item["file_type"],
                        signature=item.get("signature"),
                    )
                    for item in deep_result.files
                )
                result.scan_duration += deep_result.scan_duration
                result.errors.extend(deep_result.errors)
                result.drives_scanned += 1
            self.scan_results = result
            self._update_summary()
        except Exception as exc:
            QMessageBox.warning(self, "Deep scan failed", str(exc))
        finally:
            self.progress_bar.setVisible(False)
            self.progress_label.setText("")
            self.deep_scan_btn.setEnabled(True)
            self.quick_scan_btn.setEnabled(True)
    
    def _update_summary(self) -> None:
        """Update results summary."""
        if self.scan_results.total_files == 0:
            self.results_label.setText("No recoverable files found.")
        else:
            self.results_label.setText(
                f"Found {self.scan_results.total_files} file(s) in {self.scan_results.scan_duration:.1f}s"
            )
