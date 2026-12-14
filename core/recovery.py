"""Recovery engine for restoring recovered files to destination drives."""

import logging
import os
import shutil
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, List, Optional, Tuple

from core.database import RecoveryDatabase
from core.drive_manager import DriveInfo, DriveManager
from core.file_carver import FileCarver
from core.ntfs_deleted import DeletedFile, copy_deleted_file

logger = logging.getLogger(__name__)


class RecoveryProgress:
    """Progress tracking for recovery operations."""
    
    def __init__(self) -> None:
        self.total_files: int = 0
        self.recovered_files: int = 0
        self.failed_files: int = 0
        self.skipped_files: int = 0
        self.bytes_copied: int = 0
        self.bytes_total: int = 0
        self.start_time: Optional[float] = None
        self.end_time: Optional[float] = None
    
    @property
    def percent_complete(self) -> float:
        """Return percentage complete."""
        if self.total_files == 0:
            return 0.0
        return (self.recovered_files / self.total_files) * 100.0

    @property
    def speed(self) -> float:
        """Return recovery speed in MB/s."""
        if self.start_time is None or self.bytes_copied == 0:
            return 0.0
        elapsed = (self.end_time or time.time()) - self.start_time
        if elapsed == 0:
            return 0.0
        return (self.bytes_copied / 1024 / 1024) / elapsed


class RecoveryManager:
    """Manager for recovering files to destination drives."""
    
    def __init__(self, database: RecoveryDatabase) -> None:
        self.database = database
        self.manager = DriveManager()
        self.carver = FileCarver()
    
    def recover_file(
        self,
        source_path: str,
        destination_drive: DriveInfo,
        progress: Optional["RecoveryProgress"] = None,
    ) -> bool:
        """Recover a single file to the destination drive."""
        try:
            if progress:
                progress.start_time = time.time()
            
            source_path = os.path.abspath(source_path)
            destination_root = os.path.abspath(destination_drive.mountpoint)

            # Never copy a file back onto the drive it came from.
            source_drive = None
            for drive in self.manager.scan_drives():
                try:
                    if os.path.commonpath(
                        [source_path, os.path.abspath(drive.mountpoint)]
                    ).casefold() == os.path.abspath(drive.mountpoint).casefold():
                        source_drive = drive
                        break
                except ValueError:
                    continue
            source_volume = os.path.splitdrive(source_path)[0].casefold()
            destination_volume = os.path.splitdrive(destination_root)[0].casefold()
            same_volume = bool(source_volume and destination_volume and source_volume == destination_volume)
            if same_volume or (
                source_drive
                and os.path.normcase(source_drive.mountpoint) == os.path.normcase(destination_root)
            ):
                logger.error("Cannot recover to the source drive")
                return False

            # Recover into a dedicated folder on the selected destination.
            dest_dir = os.path.join(destination_root, "Recovered")
            os.makedirs(dest_dir, exist_ok=True)
            
            # Copy the file
            source_file = os.path.basename(source_path)
            dest_path = os.path.join(dest_dir, source_file)
            shutil.copy2(source_path, dest_path)
            
            if progress:
                progress.recovered_files += 1
                progress.bytes_copied += os.path.getsize(source_path)
            
            logger.info(f"Recovered {source_path} to {dest_path}")
            return True
            
        except (OSError, shutil.Error) as e:
            logger.error(f"Failed to recover {source_path}: {e}")
            if progress:
                progress.failed_files += 1
            return False

    def recover_deleted_file(
        self,
        candidate: DeletedFile,
        destination_drive: DriveInfo,
        progress: Optional["RecoveryProgress"] = None,
    ) -> bool:
        """Recover an NTFS deleted-file record to a separate destination volume."""
        destination_root = os.path.abspath(destination_drive.mountpoint)
        source_root = os.path.abspath(candidate.source_mountpoint)
        try:
            if os.path.splitdrive(destination_root)[0].casefold() == os.path.splitdrive(source_root)[0].casefold():
                logger.error("Cannot recover to the source drive")
                if progress:
                    progress.failed_files += 1
                return False

            dest_dir = os.path.join(destination_root, "Recovered")
            os.makedirs(dest_dir, exist_ok=True)
            stem, extension = os.path.splitext(os.path.basename(candidate.file_name))
            destination = os.path.join(
                dest_dir,
                f"{stem} (recovered {candidate.mft_segment}){extension}",
            )
            if os.path.exists(destination):
                raise FileExistsError(f"Recovery destination already exists: {destination}")

            copied = copy_deleted_file(candidate, destination)
            if progress:
                progress.recovered_files += 1
                progress.bytes_copied += copied
            logger.info("Recovered deleted MFT entry %s to %s", candidate.mft_segment, destination)
            return True
        except Exception as exc:
            logger.error("Failed to recover deleted MFT entry %s: %s", candidate.mft_segment, exc)
            if progress:
                progress.failed_files += 1
            return False
    
    def recover_all(
        self,
        files: List[object],
        destination_drive: DriveInfo,
        progress: Optional["RecoveryProgress"] = None,
    ) -> "RecoveryProgress":
        """Recover all files to the destination drive."""
        if progress is None:
            progress = RecoveryProgress()
        
        progress.total_files = len(files)
        progress.start_time = time.time()
        
        try:
            recoverable = []
            for file in files:
                if isinstance(file, DeletedFile):
                    recoverable.append(file)
                elif os.path.exists(file) and os.access(file, os.R_OK):
                    recoverable.append(file)
                else:
                    progress.failed_files += 1
            
            with ThreadPoolExecutor(max_workers=4) as executor:
                futures = {
                    executor.submit(
                        self.recover_deleted_file if isinstance(file, DeletedFile) else self.recover_file,
                        file,
                        destination_drive,
                        progress,
                    ): file
                    for file in recoverable
                }
                
                for future in as_completed(futures):
                    try:
                        future.result()
                    except Exception as e:
                        logger.error(f"Recovery error: {e}")
                        if progress:
                            progress.failed_files += 1
            
            progress.end_time = time.time()
            
        except Exception as e:
            logger.error(f"Recovery operation failed: {e}")
            if progress:
                progress.failed_files = progress.total_files
        
        return progress
