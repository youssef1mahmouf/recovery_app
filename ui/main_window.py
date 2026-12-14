"""Main window controls for the recovery application."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QAbstractItemView,
    QHeaderView,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)


class MainWindowUI:
    """Build the drive scanning and recovery interface."""

    def __init__(self, window: QMainWindow) -> None:
        self.window = window
        self.drives = []
        self.files = []

    def setup_ui(self, window: QMainWindow) -> None:
        root = QWidget(window)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(12)

        title = QLabel("Data Recovery")
        title.setStyleSheet("font-size: 24px; font-weight: 600;")
        layout.addWidget(title)

        controls = QHBoxLayout()
        self.source_combo = QComboBox()
        self.destination_combo = QComboBox()
        self.refresh_button = QPushButton("Refresh drives")
        self.scan_button = QPushButton("Find deleted files")
        self.recover_button = QPushButton("Recover selected files")
        controls.addWidget(QLabel("Scan:"))
        controls.addWidget(self.source_combo, 1)
        controls.addWidget(QLabel("Save to:"))
        controls.addWidget(self.destination_combo, 1)
        controls.addWidget(self.refresh_button)
        controls.addWidget(self.scan_button)
        layout.addLayout(controls)

        self.status_label = QLabel("Choose a drive to scan.")
        layout.addWidget(self.status_label)

        self.results_table = QTableWidget(0, 4)
        self.results_table.setHorizontalHeaderLabels(["Name", "Type", "Size", "Location"])
        self.results_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.results_table.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.results_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.results_table.horizontalHeader().setStretchLastSection(True)
        self.results_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        layout.addWidget(self.results_table, 1)
        layout.addWidget(self.recover_button, alignment=Qt.AlignRight)

        self.refresh_button.clicked.connect(self.refresh_drives)
        self.scan_button.clicked.connect(self.scan_selected)
        self.recover_button.clicked.connect(self.recover_selected)
        window.setCentralWidget(root)
        self.refresh_drives()

    def refresh_drives(self) -> None:
        try:
            self.drives = self.window.drive_manager.scan_drives()
        except Exception as exc:
            self.drives = []
            QMessageBox.warning(self.window, "Drive scan", str(exc))
        self.source_combo.clear()
        self.destination_combo.clear()
        for drive in self.drives:
            label = f"{drive.mountpoint} — {drive.capacity_gb:.1f} GB ({drive.filesystem})"
            self.source_combo.addItem(label, drive.mountpoint)
            self.destination_combo.addItem(label, drive.mountpoint)
        self.status_label.setText(f"Found {len(self.drives)} accessible drive(s).")

    def scan_selected(self) -> None:
        mountpoint = self.source_combo.currentData()
        if not mountpoint:
            QMessageBox.information(self.window, "No drive", "No drive is available to scan.")
            return
        selected_drive = next(
            (drive for drive in self.drives if drive.mountpoint == mountpoint),
            None,
        )
        if selected_drive and selected_drive.filesystem.upper() != "NTFS":
            self.status_label.setText(
                f"Deleted-file scanning supports NTFS only. {mountpoint} uses {selected_drive.filesystem}."
            )
            return
        self.scan_button.setEnabled(False)
        self.status_label.setText("Scanning…")
        try:
            result = self.window.deleted_scanner.scan(mountpoint)
            self.files = result.files
            self.results_table.setRowCount(len(self.files))
            for row, file in enumerate(self.files):
                values = (
                    file.file_name,
                    file.file_type,
                    f"{file.file_size / 1024:.1f} KB",
                    file.file_path,
                )
                for column, value in enumerate(values):
                    item = QTableWidgetItem(value)
                    item.setData(Qt.UserRole, file)
                    self.results_table.setItem(row, column, item)
            self.status_label.setText(
                f"Deleted-file scan finished: {len(self.files)} NTFS entries found in {result.scan_duration:.1f}s."
            )
            if result.errors:
                self.status_label.setText(
                    self.status_label.text() + f" Scan warning: {result.errors[0]}"
                )
        except Exception as exc:
            self.status_label.setText(f"Scan failed: {exc}")
        finally:
            self.scan_button.setEnabled(True)

    def recover_selected(self) -> None:
        destination = self.destination_combo.currentData()
        rows = sorted({index.row() for index in self.results_table.selectionModel().selectedRows()})
        files = [self.files[row] for row in rows if row < len(self.files)]
        if not files:
            QMessageBox.information(self.window, "No files selected", "Select one or more files first.")
            return
        if not destination:
            QMessageBox.information(self.window, "No destination", "Choose a recovery destination drive.")
            return
        self.window.recover_selected(files, destination)

