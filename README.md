# Data Recovery Application

A professional file recovery tool capable of scanning storage devices and recovering deleted files such as images, videos, documents, archives, and audio files.

## Features

### 1. Quick Scan
- Scan NTFS Master File Table records for deleted file entries
- Recover entries whose file data has not been overwritten
- Show file name, extension, size, and location

The deleted-file scan reads NTFS volumes directly and requires Windows administrator access. It does not scan FAT/exFAT, and recovery is not guaranteed if NTFS has reused the file record or its data clusters have been overwritten. Recover files to a different physical drive when possible.

### 2. Deep Scan
- Raw disk scan
- Signature-based recovery
- Supported file types:
  - Images: JPG, JPEG, PNG, GIF, BMP, WEBP
  - Videos: MP4, AVI, MOV, MKV
  - Audio: MP3, WAV
  - Documents: PDF, DOCX, XLSX
  - Archives: ZIP, RAR

### 3. File Carving Engine
- Detect files using signatures
- Recover files even when file name is lost
- Signature database:
  - JPG: FFD8FF
  - PNG: 89504E47
  - GIF: 47494638
  - PDF: 25504446
  - ZIP: 504B0304
  - MP4: 66747970

### 4. Drive Support
- HDD and SSD internal drives
- USB drives and flash sticks
- SD cards and memory cards
- External disks and enclosures

### 5. Recovery
- Recover selected files
- Recover all files
- Restore original folder structure when possible
- Save recovered data to another drive

### 6. Preview System
- Image preview and thumbnail generation
- Video thumbnail generation at specified timestamps
- PDF preview and text extraction
- File metadata viewer

### 7. Search Engine
- Search by file extension
- Search by file size
- Search by date modified
- Search by keyword in file contents

### 8. Database
- Scan history tracking
- Recovery history logging
- Drive information storage
- Recoverable files indexing

### 9. Reports
- HTML report generation
- JSON report format
- CSV report format

### 10. Security
- Read-only scan mode
- Never writes to source drive
- Recovery destination validation
- Error logging and exception handling

## Project Structure

```
recovery_app/
├── main.py                  # Application entry point
├── requirements.txt         # Python dependencies
├── core/
│   ├── __init__.py          # Core module exports
│   ├── drive_manager.py     # Drive detection and scanning
│   ├── deep_scan.py         # Raw disk scanning (Phase 2)
│   ├── signatures.py        # File signature database (Phase 2)
│   ├── recovery.py          # Recovery engine (Phase 3)
│   ├── file_carver.py       # Signature-based carving (Phase 2)
│   ├── preview.py           # File preview system (Phase 4)
│   └── database.py          # SQLite database (Phase 1)
│
├── ui/
│   ├── main_window.py       # Main application window
│   ├── scan_page.py         # Scan interface
│   ├── results_page.py      # Scan results display
│   └── preview_page.py      # File preview display
│
├── reports/                 # Generated reports
├── logs/                    # Application logs
└── recovered/               # Recovered files destination
```

## Requirements

- Python 3.12+
- PySide6
- SQLite (built-in)
- psutil
- pillow
- opencv-python
- pywin32
- watchdog

## Installation

```bash
# Windows: use the same virtual environment to install dependencies and run the app
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt

.venv\Scripts\python.exe main.py
```

## Usage

1. Launch the application as Administrator
2. Select an NTFS drive and choose **Find deleted files**
3. Browse found recoverable files
4. Select files to recover
5. Choose destination drive (must be different from source)
6. Initiate recovery process
7. Generate reports of scan and recovery operations

## Security

- All scans are read-only; no data is written to source drives
- Recovery always requires a different destination drive
- Source drive integrity is validated before and after operations
- All operations are logged for auditing

## License

This project is licensed under the MIT License.
