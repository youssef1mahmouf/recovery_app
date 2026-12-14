"""Database module for storing scan and recovery history."""

import logging
import sqlite3
import json
from datetime import datetime
from typing import Dict, List, Optional, Any

logger = logging.getLogger(__name__)


class RecoveryDatabase:
    """SQLite database for storing recovery operations history."""

    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        self._ensure_tables()

    def _get_connection(self) -> sqlite3.Connection:
        """Get a database connection with row factory."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=NORMAL")
        return conn

    def _ensure_tables(self) -> None:
        """Create tables if they don't exist."""
        with self._get_connection() as conn:
            cursor = conn.cursor()

            # Drive information table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS drives (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    device_path TEXT NOT NULL,
                    mountpoint TEXT NOT NULL,
                    filesystem TEXT,
                    total_space INTEGER NOT NULL,
                    free_space INTEGER NOT NULL,
                    drive_type INTEGER NOT NULL,
                    removable INTEGER NOT NULL,
                    scanned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Scan history table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS scan_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    drive_id INTEGER,
                    scan_type TEXT NOT NULL,
                    status TEXT NOT NULL,
                    files_found INTEGER DEFAULT 0,
                    scan_duration REAL DEFAULT 0,
                    scanned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (drive_id) REFERENCES drives (id)
                )
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS recoverable_files (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    scan_history_id INTEGER,
                    file_path TEXT NOT NULL,
                    file_name TEXT NOT NULL,
                    file_extension TEXT,
                    file_size INTEGER,
                    file_signature TEXT,
                    location TEXT,
                    recovered INTEGER NOT NULL DEFAULT 0,
                    FOREIGN KEY (scan_history_id) REFERENCES scan_history (id)
                )
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS recovery_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    file_id INTEGER NOT NULL,
                    recovery_type TEXT NOT NULL,
                    destination_path TEXT NOT NULL,
                    status TEXT NOT NULL,
                    recovered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (file_id) REFERENCES recoverable_files (id)
                )
            """)

            conn.commit()
        logger.info("Database tables ensured")

    def record_drive(self, drive_info: "DriveInfo") -> int:
        """Record a drive in the database. Returns drive ID."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """INSERT INTO drives (device_path, mountpoint, filesystem, total_space, free_space, drive_type, removable)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (
                    drive_info.device,
                    drive_info.mountpoint,
                    drive_info.filesystem,
                    drive_info.total_space,
                    drive_info.free_space,
                    drive_info.drive_type,
                    1 if drive_info.removable else 0,
                ),
            )
            return cursor.lastrowid

    def record_scan(
        self,
        drive_id: int,
        scan_type: str,
        status: str,
        files_found: int = 0,
        scan_duration: float = 0.0,
    ) -> int:
        """Record a scan operation. Returns scan history ID."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """INSERT INTO scan_history (drive_id, scan_type, status, files_found, scan_duration)
                   VALUES (?, ?, ?, ?, ?)""",
                (drive_id, scan_type, status, files_found, scan_duration),
            )
            return cursor.lastrowid

    def record_recoverable_file(
        self,
        scan_history_id: int,
        file_path: str,
        file_name: str,
        file_extension: str,
        file_size: Optional[int] = None,
        file_signature: Optional[str] = None,
        location: Optional[str] = None,
    ) -> int:
        """Record a recoverable file. Returns file ID."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """INSERT INTO recoverable_files
                   (scan_history_id, file_path, file_name, file_extension, file_size, file_signature, location)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (
                    scan_history_id,
                    file_path,
                    file_name,
                    file_extension,
                    file_size,
                    file_signature,
                    location,
                ),
            )
            return cursor.lastrowid

    def record_recovery(
        self,
        file_id: int,
        recovery_type: str,
        destination_path: str,
        status: str,
    ) -> int:
        """Record a recovery operation. Returns recovery history ID."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """INSERT INTO recovery_history
                   (file_id, recovery_type, destination_path, status)
                   VALUES (?, ?, ?, ?)""",
                (file_id, recovery_type, destination_path, status),
            )
            return cursor.lastrowid

    def get_scan_history(
        self, limit: int = 100, offset: int = 0
    ) -> List[Dict[str, Any]]:
        """Get scan history records."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """SELECT sh.id, d.mountpoint, sh.scan_type, sh.status,
                          sh.files_found, sh.scan_duration, sh.scanned_at
                   FROM scan_history sh
                   LEFT JOIN drives d ON sh.drive_id = d.id
                   ORDER BY sh.scanned_at DESC
                   LIMIT ? OFFSET ?""",
                (limit, offset),
            )
            return [dict(row) for row in cursor.fetchall()]

    def get_recovery_history(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Get recovery history records."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """SELECT rh.id, rf.file_name, rf.file_path, rh.recovery_type,
                          rh.destination_path, rh.status, rh.recovered_at
                   FROM recovery_history rh
                   JOIN recoverable_files rf ON rh.file_id = rf.id
                   ORDER BY rh.recovered_at DESC
                   LIMIT ?""",
                (limit,),
            )
            return [dict(row) for row in cursor.fetchall()]

    def get_statistics(self) -> Dict[str, Any]:
        """Get database statistics."""
        with self._get_connection() as conn:
            cursor = conn.cursor()

            cursor.execute("SELECT COUNT(*) FROM scan_history")
            total_scans = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM recoverable_files WHERE recovered = 1")
            total_recovered = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM drives")
            total_drives = cursor.fetchone()[0]

            cursor.execute(
                "SELECT AVG(scan_duration) FROM scan_history WHERE status = 'completed'"
            )
            avg_scan_duration = cursor.fetchone()[0] or 0.0

            return {
                "total_scans": total_scans,
                "total_recovered": total_recovered,
                "total_drives": total_drives,
                "average_scan_duration": round(avg_scan_duration, 2),
            }
