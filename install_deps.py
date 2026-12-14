import subprocess
import sys

packages = [
    "pywin32",
    "psutil",
    "PySide6",
    "Pillow",
    "opencv-python",
    "watchdog",
    "reportlab",
    "python-magic",
]

for pkg in packages:
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", pkg])
        print(f"OK: {pkg}")
    except Exception as e:
        print(f"FAIL: {pkg} - {e}")