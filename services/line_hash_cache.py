"""Line hash cache - tracks seen line images to prevent duplicate OCR."""

from collections import OrderedDict
from dataclasses import dataclass
from typing import Optional
from PIL import Image
import imagehash

from core.image_comparator import PHashComparator


@dataclass
class CachedLine:
    """A cached line with its hash and OCR result."""
    hash: imagehash.ImageHash
    ocr_text: str
    row_index: int


class LineHashCache:
    """
    Cache of seen line image hashes to prevent duplicate OCR.
    
    When a line is sliced, we compute its hash and check if we've
    seen it before. Only truly new lines get OCR'd.
    
    This prevents the same visible line from triggering OCR
    multiple times while it remains on screen.
    """
    
    # Maximum number of line hashes to remember
    MAX_CACHE_SIZE = 200
    
    def __init__(self, comparator: PHashComparator) -> None:
        """
        Initialize the line hash cache.
        
        Args:
            comparator: Image comparator for hash computation
        """
        self._comparator = comparator
        # Maps: hash_string -> CachedLine
        self._cache: OrderedDict[str, CachedLine] = OrderedDict()
    
    def check_and_cache(self, image: Image.Image, row_index: int) -> Optional[str]:
        """
        Check if line image was seen before. If new, cache it.
        
        Args:
            image: The sliced line image
            row_index: Which row this came from
            
        Returns:
            None if this is a NEW line (needs OCR)
            Previously cached OCR text if this line was seen before (skip OCR)
        """
        if image is None:
            return ""  # Empty, skip
        
        # Compute hash
        line_hash = self._comparator.compute_hash(image)
        hash_str = str(line_hash)
        
        # Check if we've seen this exact hash
        if hash_str in self._cache:
            # Move to end (most recently seen)
            self._cache.move_to_end(hash_str)
            # Return the cached OCR text
            return self._cache[hash_str].ocr_text
        
        # Check for similar hashes (handles slight rendering differences)
        for cached_hash_str, cached_line in self._cache.items():
            similarity = self._comparator.compare_hashes(line_hash, cached_line.hash)
            if similarity >= self._comparator.similarity_threshold:
                # Similar enough - treat as same line
                self._cache.move_to_end(cached_hash_str)
                return cached_line.ocr_text
        
        # New line - will be cached after OCR
        return None
    
    def store_result(self, image: Image.Image, row_index: int, ocr_text: str) -> None:
        """
        Store OCR result for a line image.
        
        Args:
            image: The sliced line image
            row_index: Which row this came from
            ocr_text: The OCR result for this line
        """
        line_hash = self._comparator.compute_hash(image)
        hash_str = str(line_hash)
        
        # Store in cache
        self._cache[hash_str] = CachedLine(
            hash=line_hash,
            ocr_text=ocr_text,
            row_index=row_index
        )
        
        # Limit cache size
        while len(self._cache) > self.MAX_CACHE_SIZE:
            self._cache.popitem(last=False)
    
    def is_empty_image(self, image: Image.Image, dark_threshold: int = 30, 
                       dark_ratio: float = 0.98) -> bool:
        """
        Check if image is mostly empty (dark background, no text).
        
        Args:
            image: PIL Image to check
            dark_threshold: Pixel value below which is considered dark
            dark_ratio: Ratio of dark pixels to consider image empty
            
        Returns:
            True if image appears to be empty/blank
        """
        if image is None:
            return True
        
        # Convert to grayscale
        gray = image.convert('L')
        pixels = list(gray.getdata())
        
        if not pixels:
            return True
        
        # Count dark pixels
        dark_count = sum(1 for p in pixels if p < dark_threshold)
        ratio = dark_count / len(pixels)
        
        return ratio >= dark_ratio
    
    def clear(self) -> None:
        """Clear all cached line hashes."""
        self._cache.clear()
    
    @property
    def size(self) -> int:
        """Get current cache size."""
        return len(self._cache)
