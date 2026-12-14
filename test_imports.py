"""Test script to verify module imports."""
import sys
import os

# Add the recovery_app directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("Testing imports...")

try:
    from core.database import RecoveryDatabase
    print("✓ RecoveryDatabase imported successfully")
except Exception as e:
    print(f"✗ Failed to import RecoveryDatabase: {e}")

try:
    from core.drive_manager import DriveManager, DriveInfo, SafeReader
    print("✓ DriveManager imported successfully")
except Exception as e:
    print(f"✗ Failed to import DriveManager: {e}")

try:
    from core.signatures import SIGNATURES, detect_signature_bytes, FILE_SIGNATURES
    print("✓ Signatures imported successfully")
except Exception as e:
    print(f"✗ Failed to import Signatures: {e}")

try:
    from core.scanner import QuickScanResult, RecoverableFile, QuickScanner
    print("✓ Scanner imported successfully")
except Exception as e:
    print(f"✗ Failed to import Scanner: {e}")

try:
    from core.file_carver import FileCarver, FileSignature
    print("✓ FileCarver imported successfully")
except Exception as e:
    print(f"✗ Failed to import FileCarver: {e}")

try:
    from core.recovery import RecoveryManager, RecoveryProgress
    print("✓ Recovery imported successfully")
except Exception as e:
    print(f"✗ Failed to import Recovery: {e}")

try:
    from core.preview import FilePreview
    print("✓ Preview imported successfully")
except Exception as e:
    print(f"✗ Failed to import Preview: {e}")

try:
    from core.__init__ import __all__
    print("✓ Core __init__ imported successfully")
except Exception as e:
    print(f"✗ Failed to import Core __init__: {e}")

try:
    from PySide6.QtWidgets import QApplication
    print("✓ PySide6 imported successfully")
except Exception as e:
    print(f"✗ Failed to import PySide6: {e}")

print("\nImport test complete.")