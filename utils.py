"""
Utility functions for InsightOCR application.
"""

import os
import hashlib
import json
from typing import Dict, Any, Optional, List, Tuple
from datetime import datetime, timedelta
from pathlib import Path
import logging
from PIL import Image
import io
import base64

logger = logging.getLogger(__name__)

class ImageUtils:
    """Utilities for image processing and validation."""
    
    @staticmethod
    def get_image_info(image: Image.Image) -> Dict[str, Any]:
        """Get detailed information about an image."""
        info = {
            "format": image.format,
            "mode": image.mode,
            "size": image.size,
            "width": image.width,
            "height": image.height,
            "megapixels": (image.width * image.height) / 1_000_000,
        }
        
        # Get file size if available
        if hasattr(image, 'fp') and hasattr(image.fp, 'tell'):
            try:
                current_pos = image.fp.tell()
                image.fp.seek(0, 2)
                info["file_size_bytes"] = image.fp.tell()
                info["file_size_mb"] = info["file_size_bytes"] / (1024 * 1024)
                image.fp.seek(current_pos)
            except:
                pass
        
        return info
    
    @staticmethod
    def optimize_image(image: Image.Image, max_size: Tuple[int, int] = (2000, 2000)) -> Image.Image:
        """Optimize image for processing while maintaining quality."""
        # Convert to RGB if necessary
        if image.mode not in ('RGB', 'L'):
            image = image.convert('RGB')
        
        # Resize if too large
        if image.width > max_size[0] or image.height > max_size[1]:
            image.thumbnail(max_size, Image.Resampling.LANCZOS)
            logger.info(f"Resized image from {image.size} to fit within {max_size}")
        
        return image
    
    @staticmethod
    def image_to_base64(image: Image.Image, format: str = "JPEG", quality: int = 95) -> str:
        """Convert PIL Image to base64 string."""
        buffer = io.BytesIO()
        image.save(buffer, format=format, quality=quality)
        buffer.seek(0)
        return base64.b64encode(buffer.read()).decode('utf-8')
    
    @staticmethod
    def base64_to_image(base64_string: str) -> Image.Image:
        """Convert base64 string to PIL Image."""
        image_data = base64.b64decode(base64_string)
        return Image.open(io.BytesIO(image_data))

class TextUtils:
    """Utilities for text processing and analysis."""
    
    @staticmethod
    def detect_language(text: str) -> str:
        """Simple language detection based on character analysis."""
        # This is a simplified version - in production, use langdetect or similar
        arabic_chars = sum(1 for char in text if '\u0600' <= char <= '\u06FF')
        chinese_chars = sum(1 for char in text if '\u4E00' <= char <= '\u9FFF')
        cyrillic_chars = sum(1 for char in text if '\u0400' <= char <= '\u04FF')
        
        total_chars = len(text)
        if total_chars == 0:
            return "unknown"
        
        if arabic_chars / total_chars > 0.3:
            return "arabic"
        elif chinese_chars / total_chars > 0.3:
            return "chinese"
        elif cyrillic_chars / total_chars > 0.3:
            return "russian"
        else:
            return "english"  # Default
    
    @staticmethod
    def clean_text(text: str) -> str:
        """Clean and normalize text."""
        # Remove excessive whitespace
        lines = text.split('\n')
        cleaned_lines = [' '.join(line.split()) for line in lines]
        cleaned_text = '\n'.join(line for line in cleaned_lines if line)
        
        return cleaned_text.strip()
    
    @staticmethod
    def truncate_text(text: str, max_length: int = 1000, suffix: str = "...") -> str:
        """Truncate text to specified length."""
        if len(text) <= max_length:
            return text
        return text[:max_length - len(suffix)] + suffix
    
    @staticmethod
    def extract_summary(text: str, max_sentences: int = 3) -> str:
        """Extract first few sentences as summary."""
        sentences = text.split('.')
        summary_sentences = sentences[:max_sentences]
        return '. '.join(sentence.strip() for sentence in summary_sentences if sentence.strip()) + '.'

class FileUtils:
    """Utilities for file operations."""
    
    @staticmethod
    def generate_filename(prefix: str = "output", extension: str = "json") -> str:
        """Generate unique filename with timestamp."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return f"{prefix}_{timestamp}.{extension}"
    
    @staticmethod
    def save_json(data: Dict[str, Any], filepath: Path, pretty: bool = True) -> bool:
        """Save dictionary as JSON file."""
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                if pretty:
                    json.dump(data, f, ensure_ascii=False, indent=2)
                else:
                    json.dump(data, f, ensure_ascii=False)
            return True
        except Exception as e:
            logger.error(f"Failed to save JSON: {e}")
            return False
    
    @staticmethod
    def load_json(filepath: Path) -> Optional[Dict[str, Any]]:
        """Load JSON file as dictionary."""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Failed to load JSON: {e}")
            return None
    
    @staticmethod
    def cleanup_old_files(directory: Path, days: int = 7, pattern: str = "*") -> int:
        """Remove files older than specified days."""
        count = 0
        cutoff_date = datetime.now() - timedelta(days=days)
        
        for filepath in directory.glob(pattern):
            if filepath.is_file():
                file_time = datetime.fromtimestamp(filepath.stat().st_mtime)
                if file_time < cutoff_date:
                    try:
                        filepath.unlink()
                        count += 1
                    except Exception as e:
                        logger.error(f"Failed to delete {filepath}: {e}")
        
        return count

class CacheManager:
    """Simple caching mechanism for processed results."""
    
    def __init__(self, cache_dir: Path = Path("cache"), ttl_hours: int = 24):
        self.cache_dir = cache_dir
        self.ttl_hours = ttl_hours
        self.cache_dir.mkdir(exist_ok=True)
    
    def _get_cache_key(self, image: Image.Image) -> str:
        """Generate cache key from image content."""
        buffer = io.BytesIO()
        image.save(buffer, format='PNG')
        image_bytes = buffer.getvalue()
        return hashlib.md5(image_bytes).hexdigest()
    
    def get(self, image: Image.Image) -> Optional[Dict[str, Any]]:
        """Retrieve cached result if available and not expired."""
        cache_key = self._get_cache_key(image)
        cache_file = self.cache_dir / f"{cache_key}.json"
        
        if not cache_file.exists():
            return None
        
        # Check if cache is expired
        file_time = datetime.fromtimestamp(cache_file.stat().st_mtime)
        if datetime.now() - file_time > timedelta(hours=self.ttl_hours):
            cache_file.unlink()
            return None
        
        return FileUtils.load_json(cache_file)
    
    def set(self, image: Image.Image, result: Dict[str, Any]) -> bool:
        """Cache processing result."""
        cache_key = self._get_cache_key(image)
        cache_file = self.cache_dir / f"{cache_key}.json"
        return FileUtils.save_json(result, cache_file)
    
    def clear(self) -> int:
        """Clear all cache files."""
        count = 0
        for cache_file in self.cache_dir.glob("*.json"):
            try:
                cache_file.unlink()
                count += 1
            except Exception as e:
                logger.error(f"Failed to delete cache file {cache_file}: {e}")
        return count

class RateLimiter:
    """Simple rate limiter for API calls."""
    
    def __init__(self, max_calls: int = 30, time_window: int = 60):
        self.max_calls = max_calls
        self.time_window = time_window  # seconds
        self.calls = []
    
    def is_allowed(self) -> bool:
        """Check if a new call is allowed."""
        now = datetime.now()
        
        # Remove old calls outside the time window
        self.calls = [
            call_time for call_time in self.calls
            if now - call_time < timedelta(seconds=self.time_window)
        ]
        
        # Check if we can make a new call
        if len(self.calls) < self.max_calls:
            self.calls.append(now)
            return True
        
        return False
    
    def wait_time(self) -> float:
        """Get seconds to wait before next allowed call."""
        if len(self.calls) < self.max_calls:
            return 0
        
        oldest_call = min(self.calls)
        wait_time = (oldest_call + timedelta(seconds=self.time_window) - datetime.now()).total_seconds()
        return max(0, wait_time)

def format_file_size(size_bytes: int) -> str:
    """Format file size in human-readable format."""
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_bytes < 1024:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.2f} TB"

def format_duration(seconds: float) -> str:
    """Format duration in human-readable format."""
    if seconds < 1:
        return f"{seconds*1000:.0f}ms"
    elif seconds < 60:
        return f"{seconds:.1f}s"
    elif seconds < 3600:
        minutes = int(seconds // 60)
        secs = int(seconds % 60)
        return f"{minutes}m {secs}s"
    else:
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        return f"{hours}h {minutes}m"
