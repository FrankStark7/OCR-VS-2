"""Auto-detection of line parameters in ROI."""

from dataclasses import dataclass
from typing import Optional
from PIL import Image
import numpy as np


@dataclass
class LineDetectionResult:
    """Result of line detection algorithm."""
    success: bool
    line_height: int = 0
    shift_top: int = 0
    rows: int = 0
    uniform_lines: list[int] = None  # Indices of uniform (non-text) lines
    message: str = ""
    
    def __post_init__(self):
        if self.uniform_lines is None:
            self.uniform_lines = []


@dataclass
class LineDetector:
    """
    Detects line parameters in a combat log ROI.
    
    Algorithm:
    1. Analyze each pixel row to find uniform (single-color) lines
    2. Try jumping with different heights to find consistent gaps
    3. Validate by finding multiple consecutive jumps
    """
    
    min_line_height: int = 10
    max_line_height: int = 100  # Increased for high DPI (250% = 2.5x)
    min_consecutive_jumps: int = 15
    color_tolerance: int = 8  # Strict: allow small color variation per channel
    uniformity_threshold: float = 0.98  # 98% of pixels must be similar
    
    def detect(self, image: Image.Image) -> LineDetectionResult:
        """
        Detect line parameters from ROI image.
        
        Args:
            image: PIL Image of the ROI
            
        Returns:
            LineDetectionResult with detected parameters
        """
        # Convert to numpy array for fast processing
        img_array = np.array(image.convert("RGB"))
        height = img_array.shape[0]
        
        # Step 1: Find all uniform lines
        uniform_lines = self._find_uniform_lines(img_array)
        
        if len(uniform_lines) < self.min_consecutive_jumps:
            return LineDetectionResult(
                success=False,
                uniform_lines=uniform_lines,
                message=f"Not enough uniform lines found ({len(uniform_lines)})"
            )
        
        # Step 2: Try different line heights
        for line_height in range(self.min_line_height, self.max_line_height + 1):
            result = self._try_line_height(uniform_lines, line_height, height)
            if result is not None:
                shift_top, rows = result
                return LineDetectionResult(
                    success=True,
                    line_height=line_height,
                    shift_top=shift_top,
                    rows=rows,
                    uniform_lines=uniform_lines,
                    message=f"Found: height={line_height}, shift={shift_top}, rows={rows}"
                )
        
        return LineDetectionResult(
            success=False,
            uniform_lines=uniform_lines,
            message="Could not find consistent line height pattern"
        )
    
    def _find_uniform_lines(self, img_array: np.ndarray) -> list[int]:
        """
        Find all pixel rows that are mostly uniform (similar color).
        
        A row is considered uniform if a high percentage of pixels
        are similar to the most common color in that row.
        
        Args:
            img_array: Numpy array of image (H, W, 3)
            
        Returns:
            List of row indices that are uniform
        """
        uniform = []
        height = img_array.shape[0]
        width = img_array.shape[1]
        
        for y in range(height):
            row = img_array[y]
            
            # Use the median color as reference (more robust than first pixel)
            median_color = np.median(row, axis=0)
            
            # Count pixels within tolerance of median
            diff = np.abs(row.astype(float) - median_color)
            max_diff_per_pixel = diff.max(axis=1)  # Max diff across RGB for each pixel
            similar_count = np.sum(max_diff_per_pixel <= self.color_tolerance)
            
            # Check if enough pixels are similar
            uniformity_ratio = similar_count / width
            if uniformity_ratio >= self.uniformity_threshold:
                uniform.append(y)
        
        return uniform
    
    def _try_line_height(self, uniform_lines: list[int], 
                         line_height: int, 
                         total_height: int) -> Optional[tuple[int, int]]:
        """
        Try a specific line height and find starting position.
        
        Args:
            uniform_lines: List of uniform line indices
            line_height: Height to try
            total_height: Total image height
            
        Returns:
            Tuple of (shift_top, rows) if successful, None otherwise
        """
        uniform_set = set(uniform_lines)
        
        # Try starting from each uniform line
        for start_line in uniform_lines:
            consecutive = 0
            current = start_line
            
            # Count consecutive successful jumps
            while current < total_height and current in uniform_set:
                consecutive += 1
                current += line_height
            
            if consecutive >= self.min_consecutive_jumps:
                # Calculate usable rows
                rows = consecutive
                shift_top = start_line
                return (shift_top, rows)
        
        return None
    
    def get_cut_positions(self, shift_top: int, line_height: int, 
                          rows: int) -> list[int]:
        """
        Get the Y positions where cuts should be made.
        
        Args:
            shift_top: Top offset
            line_height: Height of each line
            rows: Number of rows
            
        Returns:
            List of Y positions for cut lines
        """
        positions = []
        for i in range(rows + 1):
            positions.append(shift_top + i * line_height)
        return positions
