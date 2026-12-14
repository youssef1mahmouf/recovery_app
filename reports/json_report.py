"""JSON report generator for scan and recovery data."""

import json
from datetime import datetime
from typing import Dict, List, Any


class JSONReportGenerator:
    """Generates JSON reports from scan and recovery data."""
    
    @staticmethod
    def generate(scan_data: Dict[str, Any], file_path: str) -> None:
        """Generate a JSON report file.
        
        Args:
            scan_data: Dictionary containing scan/recovery data
            file_path: Path where to save the JSON report
        """
        files = scan_data.get("files", [])
        total_files = scan_data.get("total_files", len(files))
        drives_scanned = scan_data.get("drives_scanned", 0)
        scan_duration = scan_data.get("scan_duration", 0)
        
        report = {
            "report_date": datetime.now().isoformat(),
            "scan_info": {
                "drives_scanned": drives_scanned,
                "scan_duration": round(scan_duration, 2),
                "total_files_found": total_files,
            },
            "files": files,
            "statistics": {
                "total_files_found": total_files,
            }
        }
        
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, default=str)