"""HTML report generator for scan and recovery data."""

import json
from datetime import datetime
from typing import Dict, List, Any


class HTMLReportGenerator:
    """Generates HTML reports from scan and recovery data."""
    
    @staticmethod
    def generate(scan_data: Dict[str, Any], file_path: str) -> None:
        """Generate an HTML report file.
        
        Args:
            scan_data: Dictionary containing scan/recovery data
            file_path: Path where to save the HTML report
        """
        files = scan_data.get("files", [])
        total_files = scan_data.get("total_files", len(files))
        drives_scanned = scan_data.get("drives_scanned", 0)
        scan_duration = scan_data.get("scan_duration", 0)
        
        # Generate HTML content
        html_content = f"""
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Data Recovery Scan Report</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 40px; line-height: 1.6; }}
                .container {{ max-width: 1200px; margin: 0 auto; border: 1px solid #ddd; border-radius: 8px; padding: 30px; }}
                h1 {{ color: #2c3e50; border-bottom: 2px solid #eee; padding-bottom: 20px; }}
                h2 {{ color: #2c3e50; margin: 30px 0 10px 0; }}
                table {{ width: 100%; border-collapse: collapse; margin: 20px 0; }}
                th, td {{ padding: 10px; border-bottom: 1px solid #eee; }}
                th {{ background-color: #f8f9fa; }}
                .stats {{ display: flex; gap: 20px; margin: 20px 0; }}
                .stat {{ flex: 1; text-align: center; }}
                .stat-number {{ font-size: 24px; font-weight: bold; color: #2c3e50; }}
                .stat-label {{ color: #666; font-size: 12px; margin-top: 5px; }}
                .file-row {{ background-color: #fafafa; margin: 8px 0; }}
                .timestamp {{ color: #888; font-size: 12px; margin-top: 30px; }}
            </style>
        </head>
        <body>
            <div class="container">
                <h1>Data Recovery Scan Report</h1>
                
                <div class="stats">
                    <div class="stat"><div class="stat-number">{total_files}</div><div class="stat-label">Files Found</div></div>
                    <div class="stat"><div class="stat-number">{drives_scanned}</div><div class="stat-label">Drives Scanned</div></div>
                    <div class="stat"><div class="stat-number">{scan_duration:.1f}s</div><div class="stat-label">Scan Duration</div></div>
                </div>
                
                <h2>Recoverable Files</h2>
                <table>
                    <tr>
                        <th>Name</th>
                        <th>Extension</th>
                        <th>Size</th>
                        <th>Type</th>
                        <th>Location</th>
                    </tr>
        """
        
        # Add file rows (limit to 50 for readability)
        for f in files[:50]:
            if isinstance(f, dict):
                name = f.get("file_name", "unknown")
                ext = f.get("file_extension", "")
                size = f.get("file_size", 0)
                size_str = f"{size / 1024:.1f} KB" if size else "unknown"
                ftype = f.get("file_type", "unknown")
                location = f.get("location", "unknown")
                
                html_content += f"""
                <tr>
                    <td>{name}</td>
                    <td>{ext}</td>
                    <td>{size_str}</td>
                    <td>{ftype}</td>
                    <td>{location}</td>
                </tr>
                """
        
        html_content += """
                </table>
                <p>Report generated """ + datetime.now().strftime("%Y-%m-%d %H:%M:%S") + """</p>
                <p class="timestamp">Data Recovery Application</p>
            </div>
        </body>
        </html>
        """
        
        # Write to file
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(html_content)