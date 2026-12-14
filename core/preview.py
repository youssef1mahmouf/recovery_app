"""Preview system for file type-specific preview generation."""

import logging
import os
from typing import Dict, List, Optional, Any

try:
    from PIL import Image
    HAS_PILLOW = True
except ImportError:
    HAS_PILLOW = False

try:
    import cv2
    HAS_OPENCV = True
except ImportError:
    HAS_OPENCV = False

logger = logging.getLogger(__name__)


class FilePreview:
    """Generates previews for different file types."""
    
    @staticmethod
    def can_generate_preview(file_path: str) -> bool:
        """Check if a preview can be generated for the file."""
        try:
            extension = file_path.lower().rsplit(".", 1)[-1] if "." in file_path else ""
            
            if extension in ("jpg", "jpeg", "png", "gif", "bmp", "webp"):
                return HAS_PILLOW
            elif extension in ("mp4", "avi", "mov", "mkv"):
                return HAS_OPENCV
            
            return False
        except Exception:
            return False
    
    @staticmethod
    def generate_image_preview(file_path: str, size: tuple = (200, 200)) -> Optional[dict]:
        """Generate an image preview/thumbnail."""
        if not HAS_PILLOW:
            logger.warning("Pillow not available for image preview")
            return None
        
        try:
            img = Image.open(file_path)
            img.thumbnail(size)
            
            from io import BytesIO
            output = BytesIO()
            img_format = img.format or "PNG"
            img.save(output, format=img_format)
            
            return {
                "type": "image",
                "data": output.getvalue(),
                "format": img_format,
                "size": img.size,
            }
        except Exception as e:
            logger.error(f"Failed to generate image preview for {file_path}: {e}")
            return None
    
    @staticmethod
    def generate_video_thumbnail(file_path: str, time_position: float = 0.0, 
                                  size: tuple = (200, 200)) -> Optional[dict]:
        """Generate a video thumbnail at the specified time position."""
        if HAS_OPENCV:
            return FilePreview._generate_opencv_thumbnail(file_path, time_position, size)
        elif HAS_PILLOW:
            return FilePreview._generate_pil_thumbnail(file_path, time_position, size)
        else:
            logger.warning("No video processing library available")
            return None
    
    @staticmethod
    def _generate_opencv_thumbnail(file_path: str, time_position: float, 
                                    size: tuple) -> Optional[dict]:
        """Generate thumbnail using OpenCV."""
        try:
            import cv2
            
            vid = cv2.VideoCapture(file_path)
            
            fps = vid.get(cv2.CAP_PROP_FPS)
            frame_position = int(time_position * fps) if fps > 0 else 0
            vid.set(cv2.CAP_PROP_POS_FRAMES, max(0, frame_position))
            
            success, frame = vid.read()
            vid.release()
            
            if not success or frame is None:
                return None
            
            frame = cv2.resize(frame, size)
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            from PIL import Image
            from io import BytesIO
            
            img = Image.fromarray(frame_rgb)
            output = BytesIO()
            img.save(output, format="PNG")
            
            return {
                "type": "video_thumbnail",
                "data": output.getvalue(),
                "format": "PNG",
                "size": size,
            }
        except Exception as e:
            logger.error(f"OpenCV thumbnail generation failed: {e}")
            return None
    
    @staticmethod
    def _generate_pil_thumbnail(file_path: str, time_position: float, 
                                  size: tuple) -> Optional[dict]:
        """Generate thumbnail using Pillow (limited video support)."""
        logger.info("Using PIL for video thumbnail - limited functionality")
        return None
    
    @staticmethod
    def generate_pdf_preview(file_path: str, page_number: int = 0) -> Optional[dict]:
        """Generate a preview for a PDF file."""
        try:
            import subprocess
            
            try:
                result = subprocess.run(
                    ["pdftotext", "-n", str(page_number), file_path, "-"],
                    capture_output=True, text=True, timeout=10
                )
                
                return {
                    "type": "pdf",
                    "text": result.stdout[:500] if result.stdout else "",
                    "page_number": page_number,
                }
            except (FileNotFoundError, subprocess.TimeoutExpired):
                file_size = os.path.getsize(file_path) if os.path.exists(file_path) else 0
                return {
                    "type": "pdf",
                    "text": "",
                    "page_number": page_number,
                    "file_size": file_size,
                }
        except Exception as e:
            logger.error(f"PDF preview generation failed for {file_path}: {e}")
            return None
    
    @staticmethod
    def generate_audio_info(file_path: str) -> Optional[dict]:
        """Generate audio file information."""
        import json

        try:
            import subprocess
            
            try:
                result = subprocess.run(
                    ["ffprobe", "-v", "quiet", "-print_format", "json",
                     "-show_format", "-show_streams", file_path],
                    capture_output=True, text=True, timeout=10
                )
                
                info = json.loads(result.stdout) if result.stdout else {}
                
                return {
                    "type": "audio",
                    "duration": float(info.get("format", {}).get("duration", 0)),
                    "bitrate": info.get("format", {}).get("bit_rate", "unknown"),
                    "sample_rate": info.get("streams", [{}][0].get("sample_rate", "unknown")),
                }
            except (FileNotFoundError, json.JSONDecodeError):
                file_size = os.path.getsize(file_path) if os.path.exists(file_path) else 0
                return {
                    "type": "audio",
                    "duration": 0,
                    "bitrate": "unknown",
                    "file_size": file_size,
                }
        except Exception as e:
            logger.error(f"Audio info generation failed for {file_path}: {e}")
            return None
    
    @staticmethod
    def generate_preview(file_path: str, preview_type: str = "auto") -> Optional[dict]:
        """Generate appropriate preview for a file."""
        try:
            if not os.path.exists(file_path):
                return None
            
            extension = file_path.lower().rsplit(".", 1)[-1] if "." in file_path else ""
            
            previewers = {
                "image": FilePreview.generate_image_preview,
                "video": FilePreview.generate_video_thumbnail,
                "pdf": FilePreview.generate_pdf_preview,
                "audio": FilePreview.generate_audio_info,
            }
            
            if preview_type == "auto":
                if extension in ("jpg", "jpeg", "png", "gif", "bmp", "webp"):
                    preview_type = "image"
                elif extension in ("mp4", "avi", "mov", "mkv"):
                    preview_type = "video"
                elif extension == "pdf":
                    preview_type = "pdf"
                elif extension in ("mp3", "wav", "flac"):
                    preview_type = "audio"
            
            if preview_type in previewers:
                return previewers[preview_type](file_path)
            
            return None
        except Exception as e:
            logger.error(f"Preview generation failed for {file_path}: {e}")
            return None
