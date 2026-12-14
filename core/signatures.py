"""File signature-based carving engine for signature-based recovery."""

import logging
from typing import Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)


# File signatures (hex-based magic numbers)
# These are used to identify and recover files even when file system metadata is lost

SIGNATURES: Dict[str, bytes] = {
    "JPG": b"\xff\xd8\xff",  # JPEG start marker
    "JPEG": b"\xff\xd8\xff",  # JPEG start marker
    "PNG": b"\x89\x50\x4e\x47",  # PNG signature
    "GIF": b"GIF8",  # GIF signature (first 4 chars)
    "PDF": b"\x25\x50\x44\x46",  # PDF header
    "ZIP": b"PK\x03\x04",  # ZIP local file header
    "MP4": b"\x66\x74\x79\x70",  # MP4 ftyp box start
}

# Extended signatures with full header ranges
EXTENDED_SIGNATURES: Dict[str, Tuple[bytes, Optional[bytes]]] = {
    "JPG": (b"\xff\xd8\xff\xff", b"\xff\xd9"),  # JPEG: start and end markers
    "PNG": (b"\x89\x50\x4e\x47\x0d\x0a\x1a\x0a", b"\x00\x00\x00\x0a\x49\x48\x44\x52"),  # PNG: full header
    "GIF89a": (b"GIF89a", b"GIF89a"),  # GIF 89a version
    "GIF87a": (b"GIF87a", b"GIF87a"),  # GIF 87a version
    "PDF": (b"\x25\x50\x44\x46\x2d\x31", b"\x25\x50\x44\x46\xff\x0a"),  # PDF with version
    "ZIP": (b"PK\x03\x04", b"PK\x05\x06 or PK\x07\x08"),  # ZIP: local or central header
    "MP4": (b"\x66\x74\x79\x70\x00\x00\x00\x0a", b"\x00\x00\x00\x00"),  # MP4 ftyp box
}

# File extensions mapped to their signatures
EXTENSION_SIGNATURES: Dict[str, bytes] = {
    ".jpg": b"\xff\xd8\xff",
    ".jpeg": b"\xff\xd8\xff",
    ".png": b"\x89\x50\x4e\x47",
    ".gif": b"GIF8",
    ".pdf": b"\x25\x50\x44\x46",
    ".zip": b"PK\x03\x04",
    ".mp4": b"\x66\x74\x79\x70",
}


def detect_signature(file_path: str, size: int = 8192) -> Optional[str]:
    """Detect file type using signature matching.
    
    Reads the beginning of a file and matches it against known signatures.
    Returns the file type name if matched, None otherwise.
    
    Args:
        file_path: Path to the file to scan
        size: Number of bytes to read for signature matching (default: 8192)
    
    Returns:
        File type name string or None if no match found
    """
    try:
        with open(file_path, "rb") as f:
            header = f.read(size)
        
        if not header:
            return None
        
        # Check exact extension signatures first
        for ext, sig in EXTENSION_SIGNATURES.items():
            if header.startswith(sig):
                return ext
        
        # Check full signatures
        for name, sig in SIGNATURES.items():
            if header.startswith(sig):
                return name
        
        # Check extended signatures
        for name, (start, end) in EXTENDED_SIGNATURES.items():
            if header.startswith(start):
                # If end marker is specified, verify it exists too
                if end and end not in header[:size]:
                    continue
                return name
        
        return None
    
    except (OSError, IOError) as e:
        logger.warning(f"Cannot read file {file_path} for signature detection: {e}")
        return None


def detect_signature_bytes(data: bytes) -> Optional[str]:
    """Detect file type using signature matching from raw bytes.
    
    Args:
        data: Raw byte data to scan
    
    Returns:
        File type name string or None if no match found
    """
    if not data or len(data) < 4:
        return None
    
    # Check exact extension signatures first
    for ext, sig in EXTENSION_SIGNATURES.items():
        if data.startswith(sig):
            return ext
    
    # Check full signatures
    for name, sig in SIGNATURES.items():
        if data.startswith(sig):
            return name
    
    # Check extended signatures
    for name, (start, end) in EXTENDED_SIGNATURES.items():
        if data.startswith(start):
            if end and end not in data:
                continue
            return name
    
    return None


# Signature map for the file carver
SIGNATURE_MAP = {
    "JPG": b"\xff\xd8\xff",
    "JPEG": b"\xff\xd8\xff",
    "PNG": b"\x89\x50\x4e\x47",
    "GIF": b"GIF8",
    "PDF": b"\x25\x50\x44\x46",
    "ZIP": b"PK\x03\x04",
    "MP4": b"\x66\x74\x79\x70",
}

# File signature map (without dot prefix)
FILE_SIGNATURES = {
    "jpg": b"\xff\xd8\xff",
    "png": b"\x89\x50\x4e\x47",
    "gif": b"GIF8",
    "pdf": b"\x25\x50\x44\x46",
    "zip": b"PK\x03\x04",
    "mp4": b"\x66\x74\x79\x70",
}

__all__ = [
    "SIGNATURES",
    "EXTENDED_SIGNATURES",
    "EXTENSION_SIGNATURES",
    "FILE_SIGNATURES",
    "detect_signature",
    "detect_signature_bytes",
    "SIGNATURE_MAP",
]