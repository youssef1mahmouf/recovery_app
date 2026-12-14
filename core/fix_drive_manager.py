"""Fix drive_manager.py by removing duplicate classes."""

import re

filepath = r"F:\ReBacke\recovery_app\core\drive_manager.py"

with open(filepath, "r", encoding="utf8") as f:
    content = f.read()

# Remove duplicate classes - keep only the first occurrence of each
# The file has DriveInfo, DriveManager, SafeReader defined twice
# We need to keep the first occurrence and remove the second

# Find the positions of the second occurrences
# DriveInfo second occurrence
drive_info_dup_start = content.find("class DriveInfo:\n    \"\"\"Information about a storage drive.\"\"\"")
# DriveManager second occurrence
drive_manager_dup_start = content.find("class DriveManager:\n    \"\"\"Manages storage drive detection and scanning operations.\"\"\"")
# SafeReader second occurrence
safe_reader_dup_start = content.find("class SafeReader:\n    \"\"\"Safe read-only reader for drive operations.\n")

# Find the end of each duplicate class
# For DriveInfo duplicate
drive_info_dup_end = content.find("\nclass DriveManager:", drive_info_dup_start)
# For DriveManager duplicate
drive_manager_dup_end = content.find("\nclass SafeReader:", drive_manager_dup_start)
# For SafeReader duplicate
safe_reader_dup_end = content.find('class DriveInfo:', drive_manager_dup_end)

# Remove the duplicates
# Keep: content up to drive_info_dup_start, then skip to drive_manager_dup_end, etc.
# Actually, let's just keep the first occurrences and remove everything after the first SafeReader

# Find the end of the first SafeReader
first_safe_reader_end = content.find("\n\nclass DriveInfo:", content.find("class SafeReader:\n    \"\"\"Safe read-only reader for drive operations.\n"))

# Keep content only up to the first SafeReader end
clean_content = content[:first_safe_reader_end]

with open(filepath, "w", encoding="utf8") as f:
    f.write(clean_content)

print(f"Fixed {filepath}")
print(f"Original length: {len(content)}, Clean length: {len(clean_content)}")