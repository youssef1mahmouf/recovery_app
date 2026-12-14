"""CSV report generator for scan and recovery data."""

import csv
from datetime import datetime
from typing import Dict, List, Any


class CSVReportGenerator:
    """Generates CSV reports from scan data."""
    
    @staticmethod
    def generate(scan_data: Dict[str, Any], file_path: str) -> None:
        """Generate a CSV report file.
        
        Args:
            scan_data: Dictionary containing scan/recovery data
            file_path: Path where to save the CSV report
        """
        files = scan_data.get("files", [])
        
        with open(file_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["File Name", "Extension", "Size (bytes)", "File Type", "Location", "Signature"])
            
            for f in files:
                if isinstance(f, dict):
                    name = f.get("file_name", "")
                    ext = f.get("file_extension", "")
                    size = f.get("file_size", 0)
                    ftype = f.get("file_type", "")
                    location = f.get("location", "")
                    signature = f.get("signature", "")
                    
                    writer.writerow([name, ext, size, ftype, location, signature])