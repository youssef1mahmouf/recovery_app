import sys
sys.path.insert(0, r"F:\ReBacke\recovery_app")
from core.raw_disk import RawDiskReader

# Test import
print("Import successful")

# Test creating reader (won't open actual drive in test env)
try:
    reader = RawDiskReader(r"\\.\C:")
    print(f"Reader created for {reader.drive_path}")
    print(f"Sector size: {RawDiskReader.SECTOR_SIZE}")
except Exception as e:
    print(f"Expected error in test env: {type(e).__name__}: {e}")