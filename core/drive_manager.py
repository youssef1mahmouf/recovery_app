"""Storage drive discovery and read-only path checks."""

import logging
import os
from typing import List, Optional

import psutil

logger = logging.getLogger(__name__)


class DriveInfo:
    """Information about one mounted storage volume."""

    def __init__(
        self,
        device: str,
        mountpoint: str,
        filesystem: str,
        total_space: int,
        free_space: int,
        drive_type: int,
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
        return self.total_space / (1024 ** 3)

    @property
    def free_gb(self) -> float:
        return self.free_space / (1024 ** 3)

    @property
    def used_gb(self) -> float:
        return max(0, self.total_space - self.free_space) / (1024 ** 3)

    @property
    def percent_used(self) -> float:
        if not self.total_space:
            return 0.0
        return (self.total_space - self.free_space) / self.total_space * 100

    def __repr__(self) -> str:
        return f"DriveInfo(device={self.device!r}, mountpoint={self.mountpoint!r})"


class DriveManager:
    """Find mounted drives and provide basic read access checks."""

    REMOVABLE = 2
    FIXED = 3
    REMOVABLE_UNKNOWN = 5

    def __init__(self) -> None:
        self._drives: List[DriveInfo] = []

    def scan_drives(self) -> List[DriveInfo]:
        drives: List[DriveInfo] = []
        for partition in psutil.disk_partitions(all=False):
            try:
                usage = psutil.disk_usage(partition.mountpoint)
                opts = partition.opts.lower().split(",")
                removable = "removable" in opts or "cdrom" in opts
                drives.append(
                    DriveInfo(
                        device=partition.device,
                        mountpoint=partition.mountpoint,
                        filesystem=partition.fstype or "Unknown",
                        total_space=usage.total,
                        free_space=usage.free,
                        drive_type=self.REMOVABLE if removable else self.FIXED,
                        removable=removable,
                    )
                )
            except (OSError, PermissionError) as exc:
                logger.warning("Cannot access partition %s: %s", partition.device, exc)
        self._drives = drives
        return list(drives)

    def _determine_drive_type(self, opts: List[str], device: str) -> int:
        del device
        return self.REMOVABLE if any(x.lower() in ("removable", "cdrom") for x in opts) else self.FIXED

    def get_fixed_drives(self) -> List[DriveInfo]:
        return [drive for drive in self.scan_drives() if not drive.removable]

    def get_removable_drives(self) -> List[DriveInfo]:
        return [drive for drive in self.scan_drives() if drive.removable]

    def get_drive_by_mountpoint(self, mountpoint: str) -> Optional[DriveInfo]:
        target = os.path.normcase(os.path.abspath(mountpoint))
        return next(
            (drive for drive in self.scan_drives()
             if os.path.normcase(os.path.abspath(drive.mountpoint)) == target),
            None,
        )

    def is_drive_accessible(self, drive: DriveInfo) -> bool:
        return os.path.isdir(drive.mountpoint) and os.access(drive.mountpoint, os.R_OK)

    def get_all_mountpoints(self) -> List[str]:
        return [drive.mountpoint for drive in self.scan_drives()]


class SafeReader:
    """Read-only guard used to prevent recovery writes to a source volume."""

    def __init__(self, drive_info: DriveInfo) -> None:
        self.drive_info = drive_info
        self._is_readonly = True

    def is_source_drive(self, path: str) -> bool:
        try:
            common_path = os.path.commonpath(
                [os.path.abspath(path), os.path.abspath(self.drive_info.mountpoint)]
            )
            return os.path.normcase(common_path) == os.path.normcase(
                os.path.abspath(self.drive_info.mountpoint)
            )
        except ValueError:
            return False
