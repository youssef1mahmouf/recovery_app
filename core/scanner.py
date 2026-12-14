"""Quick scan module for scanning common deleted file locations."""

import logging
import datetime
import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, List, Optional, Tuple

import psutil

from core.drive_manager import DriveManager
from core.database import RecoveryDatabase

logger = logging.getLogger(__name__)


class QuickScanResult:
    """Result of a quick scan operation."""
    
    def __init__(self) -> None:
        self.files: List = []
        self.drives_scanned: int = 0
        self.scan_duration: float = 0.0
        self.errors: List[str] = []
    
    def add_file(self, file) -> None:
        """Add a recoverable file to the results."""
        self.files.append(file)

    @property
    def total_files(self) -> int:
        return len(self.files)
    
    def to_dict(self) -> Dict:
        """Convert results to dictionary."""
        return {
            "files": [f.to_dict() if hasattr(f, 'to_dict') else str(f) for f in self.files],
            "drives_scanned": self.drives_scanned,
            "scan_duration": self.scan_duration,
            "total_files": len(self.files),
            "errors": self.errors,
        }


class RecoverableFile:
    """Represents a recoverable file found during scanning."""
    
    def __init__(
        self,
        file_path: str,
        file_name: str,
        file_extension: str,
        file_size: int,
        location: str,
        file_type: str = "unknown",
        signature: Optional[str] = None,
    ) -> None:
        self.file_path = file_path
        self.file_name = file_name
        self.file_extension = file_extension
        self.file_size = file_size
        self.location = location
        self.file_type = file_type
        self.signature = signature
        self.recovered = False
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for serialization."""
        return {
            "file_path": self.file_path,
            "file_name": self.file_name,
            "file_extension": self.file_extension,
            "file_size": self.file_size,
            "location": self.location,
            "file_type": self.file_type,
            "signature": self.signature,
            "recovered": self.recovered,
        }
    
    @property
    def extension(self) -> str:
        """Return the file extension with dot."""
        return self.file_extension if self.file_extension.startswith(".") else f".{self.file_extension}"
    
    @property
    def size_gb(self) -> float:
        """Return size in GB."""
        return self.file_size / (1024 ** 3) if self.file_size else 0.0


class QuickScanner:
    """Quick scan engine for scanning common deleted file locations."""
    
    def __init__(self, database: RecoveryDatabase = None) -> None:
        self.database = database
        self.manager = DriveManager()
    
    def scan(self, drives: Optional[List] = None) -> QuickScanResult:
        """Scan specified drives for recoverable files."""
        result = QuickScanResult()
        start_time = datetime.datetime.now()
        
        try:
            target_drives = drives or self.manager.get_fixed_drives()
            # Callers may supply DriveInfo objects or mount-point strings.
            normalized_drives = []
            for drive in target_drives:
                if isinstance(drive, str):
                    drive_info = self.manager.get_drive_by_mountpoint(drive)
                    if drive_info is None:
                        result.errors.append(f"Drive not found: {drive}")
                        continue
                    drive = drive_info
                normalized_drives.append(drive)
            target_drives = normalized_drives
            result.drives_scanned = len(target_drives)
            
            with ThreadPoolExecutor(max_workers=4) as executor:
                futures = {
                    executor.submit(self._scan_drive, drive.mountpoint): drive
                    for drive in target_drives
                    if self.manager.is_drive_accessible(drive)
                }
                
                for future in as_completed(futures):
                    drive = futures[future]
                    try:
                        scan_result = future.result()
                        result.files.extend(scan_result.files)
                        logger.info(f"Scanned drive {drive.device}: {len(scan_result.files)} files found")
                    except Exception as e:
                        error_msg = f"Error scanning {drive.device}: {e}"
                        result.errors.append(error_msg)
                        logger.error(error_msg)
            
            result.scan_duration = (datetime.datetime.now() - start_time).total_seconds()

            if self.database:
                self.database.record_scan(
                    drive_id=None,
                    scan_type="quick",
                    status="completed",
                    files_found=len(result.files),
                    scan_duration=result.scan_duration,
                )
            
        except Exception as e:
            error_msg = f"Quick scan failed: {e}"
            result.errors.append(error_msg)
            logger.error(error_msg)
        
        return result
    
    def _scan_drive(self, mountpoint: str) -> QuickScanResult:
        """Scan a single drive for recoverable files."""
        result = QuickScanResult()
        
        try:
            for root, dirs, files in os.walk(mountpoint):
                dirs[:] = [d for d in dirs if not d.startswith("$") and d not in (
                    "System Volume Information", "Recycle Bin", "$Recycle.bin"
                )]
                
                for filename in files:
                    try:
                        file_path = os.path.join(root, filename)
                        
                        if filename.startswith(".") and len(filename) <= 2:
                            continue
                        
                        file_size = os.path.getsize(file_path) if os.path.exists(file_path) else 0
                        _, file_extension = os.path.splitext(filename)
                        
                        file = RecoverableFile(
                            file_path=file_path,
                            file_name=filename,
                            file_extension=file_extension.lower(),
                            file_size=file_size,
                            location=mountpoint,
                            file_type=self._determine_file_type(file_extension),
                        )
                        result.add_file(file)
                        
                    except (OSError, PermissionError) as e:
                        logger.warning(f"Cannot access file: {e}")
                        continue
                        
        except (OSError, PermissionError) as e:
            logger.error(f"Error scanning drive {mountpoint}: {e}")
        
        return result
    
    def _determine_file_type(self, extension: str) -> str:
        """Determine file type from extension."""
        extension = extension.lower()
        type_map = {
            ".jpg": "image",
            ".jpeg": "image",
            ".png": "image",
            ".gif": "image",
            ".bmp": "image",
            ".webp": "image",
            ".mp4": "video",
            ".avi": "video",
            ".mov": "video",
            ".mkv": "video",
            ".mp3": "audio",
            ".wav": "audio",
            ".pdf": "document",
            ".docx": "document",
            ".xlsx": "document",
            ".zip": "archive",
            ".rar": "archive",
        }
        return type_map.get(extension, "unknown")
