"""Raw disk access module for forensic-grade drive reading using win32file."""

import logging
import struct
import time
from typing import Optional, List, Tuple

import win32file
import win32con
import pywintypes

logger = logging.getLogger(__name__)

SECTOR_SIZE = 512


class RawDiskReader:
    """Forensic-grade raw disk reader using win32file.
    
    Provides direct sector-by-sector access to storage drives
    for data recovery and forensic analysis.
    """
    
    def __init__(self, drive_path: str) -> None:
        """Initialize raw disk reader.
        
        Args:
            drive_path: Windows device path (e.g., "\\\\.\\C:" or "\\\\.\\PhysicalDrive0")
        """
        self.drive_path = drive_path
        self._handle: Optional[int] = None
        self._total_sectors: int = 0
        self._is_ssd: bool = False
        self._trim_alerts: int = 0
    
    def open(self) -> bool:
        """Open the drive for raw read access.
        
        Returns:
            True if successful, False otherwise
        """
        try:
            # Try open as volume first
            self._handle = win32file.CreateFile(
                self.drive_path,
                win32file.GENERIC_READ,
                win32file.FILE_SHARE_READ | win32file.FILE_SHARE_WRITE,
                None,
                win32file.OPEN_EXISTING,
                win32file.FILE_ATTRIBUTE_NORMAL,
                None
            )
            
            # Get drive geometry
            sectors = win32file.GetFileSize(self._handle)
            self._total_sectors = sectors // self.SECTOR_SIZE
            
            # Check if SSD
            self._check_smart_attributes()
            
            logger.info(f"Raw disk opened: {self.drive_path}, {self._total_sectors} sectors")
            return True
            
        except Exception as e:
            logger.error(f"Failed to open raw disk {self.drive_path}: {e}")
            self.close()
            return False
    
    def close(self) -> None:
        """Close the raw disk handle."""
        if self._handle:
            try:
                win32file.CloseHandle(self._handle)
            except:
                pass
            self._handle = None
            logger.info("Raw disk handle closed")
    
    def _check_smart_attributes(self) -> None:
        """Check SMART attributes to detect SSD vs HDD."""
        try:
            import pywintypes as win32ioctl
            
            # SMART control code
            smart_in = struct.pack("<I", 0)  # Structure size
            smart_out = bytearray(512)
            
            result = win32file.DeviceIoControl(
                self._handle,
                0x70080,  # IOCTL_DISK_GET_SMART_DATA
                smart_in,
                smart_out
            )
            
            # Parse SMART data for SSD indicators
            if len(smart_out) >= 512:
                vendor = smart_out[53:63].split(b"\x00")[0].decode("ascii", errors="ignore")
                model = smart_out[20:52].split(b"\x00")[0].decode("ascii", errors="ignore")
                
                self._is_ssd = "SSD" in vendor.upper() or "FLASH" in model.upper()
                
        except Exception as e:
            logger.warning(f"Could not determine drive type: {e}")
            self._is_ssd = False
    
    def get_drive_info(self) -> Dict[str, any]:
        """Get drive information including type and capacity."""
        return {
            "path": self.drive_path,
            "total_sectors": self._total_sectors,
            "capacity_bytes": self._total_sectors * self.SECTOR_SIZE,
            "capacity_gb": (self._total_sectors * self.SECTOR_SIZE) / (1024 ** 3),
            "is_ssd": self._is_ssd,
            "sector_size": self.SECTOR_SIZE,
            "handle_open": self._handle is not None
        }
    
    def detect_trim_areas(self, start_sector: int, end_sector: int) -> List[int]:
        """Detect areas likely affected by TRIM (SSD).
        
        Args:
            start_sector: Starting sector
            end_sector: Ending sector (exclusive)
        
        Returns:
            List of sector numbers likely TRIMmed
        """
        trim_sectors = []
        
        if self._is_ssd:
            # Read areas and check for zeros (indicates TRIM)
            batch_size = 1000
            for sector in range(start_sector, end_sector, batch_size):
                count = min(batch_size, end_sector - sector)
                data = self.read_sectors(sector, count)
                
                # Check if all zeros (common TRIM pattern)
                if data == b"\x00" * (count * self.SECTOR_SIZE):
                    trim_sectors.extend(range(sector, min(sector + count, end_sector)))
            
            self._trim_alerts = len(trim_sectors)
        
        return trim_sectors
    
    def __enter__(self):
        """Context manager entry."""
        self.open()
        return self
    
    def __exit__(self, *args):
        """Context manager exit."""
        self.close()
    
    def read_sectors(self, start_sector: int, count: int) -> bytes:
        """Read specified number of sectors from the drive.
        
        Args:
            start_sector: Starting sector number (0-based)
            count: Number of sectors to read
        
        Returns:
            Raw byte data from the sectors
        """
        if not self._handle:
            raise RuntimeError("Disk not open. Call open() first.")
        
        try:
            overlap = win32file.OVERLAPPED()
            overlap.Offset = start_sector * self.SECTOR_SIZE
            
            bytes_read = win32file.DIO(self._handle, overlap, count * self.SECTOR_SIZE)
            
            return bytes_read[:count * self.SECTOR_SIZE]
            
        except pywinties.error as e:
            logger.error(f"Error reading sectors {start_sector}-{start_sector+count}: {e}")
            return b"\x00" * (count * self.SECTOR_SIZE)
    
    def read_sector(self, sector_number: int) -> bytes:
        """Read a single sector.
        
        Args:
            sector_number: Sector number (0-based)
        
        Returns:
            512 bytes of sector data
        """
        return self.read_sectors(sector_number, 1)