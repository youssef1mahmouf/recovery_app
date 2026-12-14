"""Core modules for the Data Recovery Application."""

from .drive_manager import DriveManager, DriveInfo, SafeReader
from .database import RecoveryDatabase
from .signatures import SIGNATURES, EXTENDED_SIGNATURES, EXTENSION_SIGNATURES, detect_signature, detect_signature_bytes, SIGNATURE_MAP
from .scanner import QuickScanResult, RecoverableFile, QuickScanner
from .deep_scan import DeepScanner, DeepScanResult
from .file_carver import FileCarver, FileSignature
from .recovery import RecoveryManager, RecoveryProgress
from .preview import FilePreview
from reports import HTMLReportGenerator, JSONReportGenerator, CSVReportGenerator

__all__ = [
    "DriveManager",
    "DriveInfo",
    "SafeReader",
    "RecoveryDatabase",
    "SIGNATURES",
    "EXTENDED_SIGNATURES",
    "EXTENSION_SIGNATURES",
    "detect_signature",
    "detect_signature_bytes",
    "SIGNATURE_MAP",
    "QuickScanResult",
    "RecoverableFile",
    "QuickScanner",
    "DeepScanner",
    "DeepScanResult",
    "FileCarver",
    "FileSignature",
    "RecoveryManager",
    "RecoveryProgress",
    "FilePreview",
    "HTMLReportGenerator",
    "JSONReportGenerator",
    "CSVReportGenerator",
]
