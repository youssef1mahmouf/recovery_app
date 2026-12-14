import sys
sys.path.insert(0, r"F:\ReBacke\recovery_app")
from core.drive_manager import DriveInfo, DriveManager
print("Import OK")

# Test DriveInfo
drive = DriveInfo(
    device="C:/",
    mountpoint="C:/",
    filesystem="NTFS",
    total_space=500 * 1024**3,
    free_space=200 * 1024**3,
    drive_type="Fixed",
)
print(f"Drive: {drive}")
print(f"Capacity: {drive.capacity_gb:.2f} GB")
print(f"Free: {drive.free_gb:.2f} GB")
print(f"Used: {drive.used_gb:.2f} GB")
print(f"Percent used: {drive.percent_used:.1f}%")