"""File carving engine for signature-based recovery of deleted files."""

import logging
import os
from typing import Dict, List, Optional, Tuple

from core.signatures import SIGNATURES, detect_signature_bytes

logger = logging.getLogger(__name__)


class FileSignature:
    """Represents a file signature for carving operations."""
    
    def __init__(self, name: str, signature: bytes, extension: str,
                 min_size: int = 0, max_size: int = 0) -> None:
        self.name = name
        self.signature = signature
        self.extension = extension
        self.min_size = min_size
        self.max_size = max_size
    
    def matches(self, data: bytes) -> bool:
        """Check if binary data matches this signature."""
        return data.startswith(self.signature)
    
    def get_extension(self) -> str:
        """Return the file extension with dot."""
        return self.extension if self.extension.startswith(".") else f".{self.extension}"


# Pre-defined signatures for supported file types
# JPG: FFD8FF, PNG: 89504E47, GIF: 47494638, PDF: 25504446, ZIP: 504B0304, MP4: 66747970
FILE_SIGNATURES: List[FileSignature] = [
    FileSignature("JPG", b"\xff\xd8\xff", ".jpg", min_size=100, max_size=100000000),
    FileSignature("JPEG", b"\xff\xd8\xff", ".jpeg", min_size=100, max_size=100000000),
    FileSignature("PNG", b"\x89\x50\x4e\x47", ".png", min_size=100, max_size=100000000),
    FileSignature("GIF", b"GIF8", ".gif", min_size=100, max_size=100000000),
    FileSignature("PDF", b"\x25\x50\x44\x46", ".pdf", min_size=100, max_size=100000000),
    FileSignature("ZIP", b"PK\x03\x04", ".zip", min_size=100, max_size=100000000),
    FileSignature("MP4", b"\x66\x74\x79\x70", ".mp4", min_size=100, max_size=100000000),
]


class FileCarver:
    """Signature-based file carving engine for recovering deleted files."""
    
    def __init__(self) -> None:
        self.signature_map: Dict[str, FileSignature] = {
            fs.name: fs for fs in FILE_SIGNATURES
        }
    
    def carve_file(self, data: bytes, offset: int = 0) -> Optional[Tuple[str, bytes]]:
        """Carve a file from binary data using signature detection."""
        if not data or len(data) < 4:
            return None
        
        # Try to detect signature from the data
        detected = detect_signature_bytes(data[offset:])
        
        if not detected:
            return None
        
        # Find matching signature
        signature = self.signature_map.get(detected)
        if not signature:
            for fs in FILE_SIGNATURES:
                if fs.matches(data[offset:]):
                    signature = fs
                    detected = fs.name
                    break
        
        if not signature:
            return None
        
        # Extract file data
        file_data = data[offset:]
        
        # For JPEG, find end marker (0xFFD9)
        if detected == "JPG":
            idx = file_data.find(b"\xff\xd9")
            if idx >= 0:
                file_data = file_data[:idx + 2]
        
        # Size validation
        if signature.min_size and len(file_data) < signature.min_size:
            logger.warning(f"File too small ({len(file_data)} bytes)")
            return None
        
        if signature.max_size and len(file_data) > signature.max_size:
            logger.warning(f"File too large ({len(file_data)} bytes)")
            return None
        
        logger.info(f"Carved {detected} file: {len(file_data)} bytes")
        return (signature.get_extension(), file_data)
    
    def carve_from_file(self, file_path: str, offset: int = 0) -> Optional[Tuple[str, bytes]]:
        """Carve a file from a file on disk."""
        try:
            with open(file_path, "rb") as f:
                data = f.read()
            
            if not data:
                return None
            
            return self.carve_file(data, offset)
        except (OSError, IOError) as e:
            logger.error(f"Cannot read file {file_path}: {e}")
            return None
    
    def scan_directory(self, directory: str) -> List[Dict[str, str]]:
        """Scan a directory for recoverable files using signature carving."""
        recovered: List[Dict[str, str]] = []
        
        try:
            for root, _dirs, files in os.walk(directory):
                for filename in files:
                    file_path = os.path.join(root, filename)
                    
                    try:
                        result = self.carve_from_file(file_path)
                        if result:
                            extension, _ = result
                            recovered.append({
                                "file_path": file_path,
                                "extension": extension,
                                "file_name": filename,
                            })
                    except Exception as e:
                        logger.warning(f"Error carving {file_path}: {e}")
                        continue
        except (OSError, PermissionError) as e:
            logger.error(f"Cannot scan directory {directory}: {e}")
        
        return recovered
