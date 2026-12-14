"""Read-only NTFS MFT scanning for deleted file entries."""

from __future__ import annotations

import os
import time
from dataclasses import dataclass
from typing import List


@dataclass
class DeletedFile:
    """A deleted NTFS file entry that may still have recoverable data."""

    file_name: str
    file_extension: str
    file_size: int
    file_type: str
    file_path: str
    source_mountpoint: str
    mft_segment: int
    mft_sequence: int


@dataclass
class DeletedScanResult:
    files: List[DeletedFile]
    scan_duration: float
    errors: List[str]


class _WindowsVolumeReader:
    """Minimal seekable read-only file interface over a Windows volume handle."""

    def __init__(self, mountpoint: str) -> None:
        import win32file

        volume = mountpoint.rstrip("\\/")
        if len(volume) != 2 or volume[1] != ":":
            raise ValueError("Choose a drive-letter volume to scan.")
        self.path = "\\\\.\\" + volume
        self._win32file = win32file
        self._handle = win32file.CreateFile(
            self.path,
            win32file.GENERIC_READ,
            win32file.FILE_SHARE_READ | win32file.FILE_SHARE_WRITE,
            None,
            win32file.OPEN_EXISTING,
            win32file.FILE_ATTRIBUTE_NORMAL,
            None,
        )
        self._position = 0

    def seek(self, offset: int, whence: int = os.SEEK_SET) -> int:
        if whence == os.SEEK_CUR:
            offset += self._position
        elif whence == os.SEEK_END:
            raise OSError("Seeking from end is not supported for raw volumes.")
        elif whence != os.SEEK_SET:
            raise ValueError("Invalid seek mode")
        if offset < 0:
            raise ValueError("Negative seek position")
        self._win32file.SetFilePointerEx(self._handle, offset, 0)
        self._position = offset
        return offset

    def tell(self) -> int:
        return self._position

    def read(self, size: int = -1) -> bytes:
        if size is None or size < 0:
            raise ValueError("A bounded read size is required for raw volumes.")
        _error, data = self._win32file.ReadFile(self._handle, size)
        self._position += len(data)
        return data

    def close(self) -> None:
        if self._handle is not None:
            self._win32file.CloseHandle(self._handle)
            self._handle = None

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        self.close()


class NTFSDeletedScanner:
    """Enumerate unallocated NTFS MFT file records without writing to the drive."""

    def scan(self, mountpoint: str) -> DeletedScanResult:
        from dissect.ntfs import NTFS
        from dissect.ntfs.c_ntfs import FILE_RECORD_SEGMENT_IN_USE

        started = time.time()
        files: List[DeletedFile] = []
        errors: List[str] = []
        try:
            with _WindowsVolumeReader(mountpoint) as volume:
                fs = NTFS(volume)
                if fs.mft is None:
                    raise RuntimeError("Could not read the NTFS Master File Table.")
                for record in fs.mft.segments():
                    try:
                        if record.header.Flags & FILE_RECORD_SEGMENT_IN_USE:
                            continue
                        if not record.is_file():
                            continue
                        name = record.filename
                        if not name or name in (".", ".."):
                            continue
                        size = record.size()
                        if size <= 0:
                            continue
                        extension = os.path.splitext(name)[1].lower()
                        files.append(DeletedFile(
                            file_name=name,
                            file_extension=extension,
                            file_size=size,
                            file_type=self._file_type(extension),
                            file_path=f"{mountpoint} [deleted MFT entry {record.segment}]",
                            source_mountpoint=mountpoint,
                            mft_segment=record.segment,
                            mft_sequence=record.header.SequenceNumber,
                        ))
                    except Exception as exc:
                        if len(errors) < 10:
                            errors.append(f"Skipped an unreadable MFT record: {exc}")
        except Exception as exc:
            errors.append(str(exc))
        return DeletedScanResult(files, time.time() - started, errors)

    @staticmethod
    def _file_type(extension: str) -> str:
        if extension in {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp"}:
            return "image"
        if extension in {".mp4", ".avi", ".mov", ".mkv"}:
            return "video"
        if extension in {".mp3", ".wav"}:
            return "audio"
        if extension in {".pdf", ".doc", ".docx", ".xls", ".xlsx", ".txt"}:
            return "document"
        if extension in {".zip", ".rar", ".7z"}:
            return "archive"
        return "unknown"


def copy_deleted_file(candidate: DeletedFile, destination_path: str) -> int:
    """Stream a deleted NTFS data attribute to a destination file."""
    from dissect.ntfs import NTFS
    from dissect.ntfs.c_ntfs import FILE_RECORD_SEGMENT_IN_USE

    with _WindowsVolumeReader(candidate.source_mountpoint) as volume:
        fs = NTFS(volume)
        record = fs.mft.get(candidate.mft_segment)
        if record.header.Flags & FILE_RECORD_SEGMENT_IN_USE:
            raise RuntimeError("This MFT entry has been reused; refusing to recover it.")
        if record.header.SequenceNumber != candidate.mft_sequence:
            raise RuntimeError("This MFT entry changed after scanning; refusing to recover it.")
        stream = record.open()
        copied = 0
        try:
            with stream, open(destination_path, "xb") as destination:
                while True:
                    block = stream.read(1024 * 1024)
                    if not block:
                        break
                    destination.write(block)
                    copied += len(block)
            if copied == 0:
                raise RuntimeError("The deleted file has no readable data.")
            return copied
        except Exception:
            if os.path.exists(destination_path):
                os.remove(destination_path)
            raise
