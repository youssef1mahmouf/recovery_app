"""Main entry point for the Data Recovery Application."""

import sys
import logging
import os
from typing import Optional

from PySide6.QtWidgets import QApplication, QMainWindow, QMessageBox

from core.database import RecoveryDatabase
from core.drive_manager import DriveManager
from core.scanner import QuickScanner
from core.ntfs_deleted import NTFSDeletedScanner
from core.recovery import RecoveryManager, RecoveryProgress
from core.preview import FilePreview

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler()],
)

logger = logging.getLogger(__name__)


class MainWindow(QMainWindow):
    """Main application window for the Data Recovery Tool."""

    def __init__(self) -> None:
        super().__init__()
        
        self.setWindowTitle("Data Recovery Application")
        self.setMinimumSize(1200, 800)
        
        # Initialize components
        self.database: Optional[RecoveryDatabase] = None
        self.drive_manager: Optional[DriveManager] = None
        self.scanner: Optional[QuickScanner] = None
        self.deleted_scanner: Optional[NTFSDeletedScanner] = None
        self.recovery_manager: Optional[RecoveryManager] = None
        self.file_preview: Optional[FilePreview] = None
        
        self._init_components()
        self._init_ui()
    
    def _init_ui(self) -> None:
        """Initialize the user interface."""
        from ui.main_window import MainWindowUI
        self.ui = MainWindowUI(self)
        self.ui.setup_ui(self)
    
    def _init_components(self) -> None:
        """Initialize application components."""
        self.database = RecoveryDatabase(os.path.join(os.getcwd(), "recovery_data.db"))
        self.drive_manager = DriveManager()
        self.scanner = QuickScanner(self.database)
        self.deleted_scanner = NTFSDeletedScanner()
        self.recovery_manager = RecoveryManager(self.database)
        self.file_preview = FilePreview()
        
        logger.info("Application components initialized")
    
    def scan_drives(self) -> None:
        """Scan available drives for recoverable files."""
        if not self.drive_manager:
            return
        
        drives = self.drive_manager.scan_drives()
        if not drives:
            QMessageBox.information(self, "No Drives", "No drives found for scanning.")
            return
        
        # Show quick scan results
        result = self.scanner.scan(drives=[d.mountpoint for d in drives])
        
        # Display results
        file_count = len(result.files)
        msg = f"Quick scan completed.\n\n"
        msg += f"Drives scanned: {result.drives_scanned}\n"
        msg += f"Files found: {file_count}\n"
        msg += f"Duration: {result.scan_duration:.2f} seconds\n"
        
        if result.errors:
            msg += f"\nErrors:\n"
            for error in result.errors:
                msg += f"- {error}\n"
        
        QMessageBox.information(self, "Scan Results", msg)
        logger.info(f"Quick scan: {file_count} files found across {result.drives_scanned} drives")
    
    def recover_selected(self, files: list, destination: str) -> None:
        """Recover selected files to a destination."""
        if not self.recovery_manager or not self.database:
            return
        
        # Get destination drive info
        dest_drive = self.drive_manager.get_drive_by_mountpoint(destination)
        if not dest_drive:
            QMessageBox.critical(self, "Error", f"Destination drive not found: {destination}")
            return
        
        progress = RecoveryProgress()
        self.recovery_manager.recover_all(files, dest_drive, progress)
        
        # Show recovery results
        msg = f"Recovery operation completed.\n\n"
        msg += f"Total files: {progress.total_files}\n"
        msg += f"Recovered: {progress.recovered_files}\n"
        msg += f"Failed: {progress.failed_files}\n"
        duration = (progress.end_time or 0) - (progress.start_time or 0)
        msg += f"Duration: {duration:.2f} seconds\n"
        if progress.speed > 0:
            msg += f"Speed: {progress.speed:.2f} MB/s\n"
        
        if progress.failed_files > 0:
            msg += f"\n{progress.failed_files} files failed to recover."
        
        QMessageBox.information(self, "Recovery Results", msg)
        logger.info(f"Recovery: {progress.recovered_files}/{progress.total_files} files recovered")
    
    def preview_file(self, file_path: str) -> None:
        """Generate a preview for a file."""
        if not self.file_preview:
            return
        
        preview = self.file_preview.generate_preview(file_path)
        if preview:
            # In a real app, display the preview in a dedicated widget
            preview_type = preview.get("type", "unknown")
            msg = f"Preview generated: {preview_type}"
            if preview_type == "image":
                msg += f" ({preview.get('size', 'unknown')})"
            QMessageBox.information(self, "Preview", msg)
        else:
            QMessageBox.warning(self, "Preview", f"Could not generate preview for {file_path}")


def main() -> None:
    """Main function to start the application."""
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
