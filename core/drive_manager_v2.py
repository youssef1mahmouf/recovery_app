"""Storage scanning engine for detecting and enumerating drives."""

import logging
import os
from typing import List, Optional, Tuple

import psutil

logger = logging.getLogger(__name__)


class DriveInfo:
    """Information about a storage drive."""

    def __init__(
        self,
        device: str,
        mountpoint: str,
        filesystem: str,
        total_space: int,
        free_space: int,
        drive_type: str,
        removable: bool = False,
    ) -> None:
        self.device = device
        self.mountpoint = mountpoint
        self.filesystem = filesystem
        self.total_space = total_space
        self.free_space = free_space
        self.drive_type = drive_type
        self.removable = removable

    @property
    def capacity_gb(self) -> float:
        """Return total capacity in GB."""
        return self.total_space / (1024 ** 3)

    @property
    def free_gb(self) -> float:
        """Return free space in GB."""
        return self.free_space / (1024 ** 3)

    @property
    def used_gb(self) -> float:
        """Return used space in GB."""
        return (self.total_space - self.free_space) / (1024 ** 3)

    @property
    def percent_used(self) -> float:
        """Return percentage of used space."""
        if self.total_space == 0:
            return 0.0
        return (self.total_space - self.free_space) / self.total_space * 100.0

    def __repr__(self) -> str:
        return f"DriveInfo(device={self.device}, mountpoint={self.mountpoint}, type={self.drive_type})"


class DriveManager:
    """Manages storage drive detection and scanning operations."""

    REMOVABLE = 2
    FIXED = 3
    REMOVABLE_UNKNOWN = 5

    def __init__(self) -> None:
        self._drives: Optional[List[DriveInfo]] = None

    def scan_drives(self) -> List[DriveInfo]:
        """Scan all available drives and return DriveInfo objects."""
        try:
            partitions = psutil.disk_partitions(all=False)
            drives = []

            for partition in partitions:
                try:
                    device = partition.device
                    mountpoint = partition.mountpoint
                    filesystem = partition.fstype or "NTFS"
                    usage = psutil.disk_usage(mountpoint)
                    drive_type = self._determine_drive_type(partition.opts, device)
                    removable = drive_type == self.REMOVABLE or "\\?\\Floppy" in device

                    drive_info = DriveInfo(
                        device=device,
                        mountpoint=mountpoint,
                        filesystem=filesystem,
                        total_space=usage.total,
                        free_space=usage.free,
                        drive_type=drive_type,
                        removable=removable,
                    )
                    drives.append(drive_info)
                    logger.info(f"Detected drive: {drive_info}")
                except (OSError, PermissionError) as e:
                    logger.warning(f"Cannot access partition {partition.device}: {e}")
                    continue

            self._drives = drives
            return drives
        except Exception as e:
            logger.error(f"Failed to scan drives: {e}")
            raise

    def _determine_drive_type(self, opts: List[str], device: str) -> int:
        """Determine the Windows drive type from partition options."""
        if "removable" in opts or "cdrom" in opts:
            return self.REMOVABLE
        return self.FIXED

    def get_fixed_drives(self) -> List[DriveInfo]:
        """Get only fixed drives (HDD/SSD)."""
        drives = self.scan_drives()
        return [d for d in drives if not d.removable]

    def get_removable_drives(self) -> List[DriveInfo]:
        """Get removable drives (USB, SD cards)."""
        drives = self.scan_drives()
        return [d for d in drives if d.removable]

    def get_drive_by_mountpoint(self, mountpoint: str) -> Optional[DriveInfo]:
        """Get drive information by mount point."""
        drives = self.scan_drives()
        for drive in drives:
            if drive.mountpoint.lower() == mountpoint.lower():
                return drive
        return None

    def is_drive_accessible(self, drive: DriveInfo) -> bool:
        """Check if a drive is accessible for reading."""
        try:
            return os.path.exists(drive.mountpoint) and os.access(drive.mountpoint, os.R_OK)
        except Exception as e:
            logger.error(f"Error checking drive accessibility: {e}")
            return False

    def get_all_mountpoints(self) -> List[str]:
        """Get all mounted partition mount points."""
        return [d.mountpoint for d in self.scan_drives()]


class SafeReader:
    """Safe read-only reader for drive operations.

    Ensures no writes to source drives during scanning operations.
    """

    def __init__(self, drive_info: DriveInfo) -> None:
        self.drive_info = drive_info
        self._is_readonly = True

    def is_source_drive(self, path: str) -> bool:
        """Check if path is on the source drive (safety check)."""
        try:
            source_prefix = self.drive_info.mountpoint
            if not source_prefix.endswith(os.sep):
                source_prefix += os.sep
            abs_path = os.path.abspath(path)
            return abs_path.startswith(os.path.abspath(source_prefix))
        except Exception:
            return False