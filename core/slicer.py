"""ROI slicing into individual line images."""

from dataclasses import dataclass
from typing import List
from PIL import Image


@dataclass
class Slice:
    """A single sliced line from the ROI."""
    image: Image.Image
    row_index: int
    y_start: int
    y_end: int


@dataclass
class SliceResult:
    """Result of slicing operation."""
    slices: List[Slice]
    cut_positions: List[int]


class ROISlicer:
    """Slices ROI image into individual line images."""
    
    def slice(self, image: Image.Image, shift_top: float, 
              line_height: float, rows: int) -> SliceResult:
        """
        Slice ROI into individual lines.
        
        Args:
            image: Full ROI image
            shift_top: Pixels to skip from top (float for precision)
            line_height: Height of each line (float for precision)
            rows: Number of rows to extract
            
        Returns:
            SliceResult containing all slices and cut positions
        """
        slices = []
        cut_positions = []
        
        img_height = image.height
        
        for i in range(rows):
            # Calculate exact positions using float, then round per-row
            y_start_exact = shift_top + i * line_height
            y_end_exact = shift_top + (i + 1) * line_height
            
            y_start = int(round(y_start_exact))
            y_end = int(round(y_end_exact))
            
            # Don't exceed image bounds
            if y_end > img_height:
                break
            
            cut_positions.append(y_start)
            
            # Crop the slice
            slice_img = image.crop((0, y_start, image.width, y_end))
            
            slices.append(Slice(
                image=slice_img,
                row_index=i,
                y_start=y_start,
                y_end=y_end
            ))
        
        # Add final cut position
        if slices:
            cut_positions.append(slices[-1].y_end)
        
        return SliceResult(slices=slices, cut_positions=cut_positions)
    
    def get_visual_cut_lines(self, image_height: int, shift_top: float,
                              line_height: float, rows: int) -> List[int]:
        """
        Get Y positions for visual cut line display.
        
        Args:
            image_height: Height of ROI image
            shift_top: Top offset (float for precision)
            line_height: Height of each line (float for precision)
            rows: Number of rows
            
        Returns:
            List of Y positions (rounded to int for display)
        """
        positions = []
        for i in range(rows + 1):
            y_exact = shift_top + i * line_height
            y = int(round(y_exact))
            if y <= image_height:
                positions.append(y)
        return positions
