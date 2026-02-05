"""Screen capture functionality using mss for performance."""

from dataclasses import dataclass
from typing import Protocol
import numpy as np
import mss
import mss.tools
from PIL import Image


class ScreenCaptureProtocol(Protocol):
    """Protocol for screen capture implementations."""
    
    def capture_region(self, x: int, y: int, width: int, height: int) -> Image.Image:
        """Capture a region of the screen."""
        ...


@dataclass
class Region:
    """Represents a screen region."""
    x: int
    y: int
    width: int
    height: int
    
    @classmethod
    def from_corners(cls, top_left_x: int, top_left_y: int, 
                     bottom_right_x: int, bottom_right_y: int) -> "Region":
        """Create region from corner coordinates."""
        return cls(
            x=top_left_x,
            y=top_left_y,
            width=bottom_right_x - top_left_x,
            height=bottom_right_y - top_left_y
        )


class MSSScreenCapture:
    """Screen capture implementation using mss library."""
    
    def __init__(self, dpi_scale: float = 1.0) -> None:
        self._sct = mss.mss()
        self._dpi_scale = dpi_scale
    
    def set_dpi_scale(self, scale: float) -> None:
        """Set DPI scaling factor."""
        self._dpi_scale = scale
    
    def capture_region(self, x: int, y: int, width: int, height: int) -> Image.Image:
        """
        Capture a region of the screen.
        
        Args:
            x: Left coordinate (logical pixels)
            y: Top coordinate (logical pixels)
            width: Width of region (logical pixels)
            height: Height of region (logical pixels)
            
        Returns:
            PIL Image of the captured region
        """
        # Scale coordinates for DPI (logical -> physical pixels)
        monitor = {
            "left": int(x * self._dpi_scale),
            "top": int(y * self._dpi_scale),
            "width": int(width * self._dpi_scale),
            "height": int(height * self._dpi_scale)
        }
        
        screenshot = self._sct.grab(monitor)
        # Convert BGRA to RGB
        img = Image.frombytes("RGB", screenshot.size, screenshot.bgra, "raw", "BGRX")
        return img
    
    def capture_roi(self, region: Region) -> Image.Image:
        """Capture a Region object."""
        return self.capture_region(region.x, region.y, region.width, region.height)
    
    def close(self) -> None:
        """Clean up resources."""
        self._sct.close()
    
    def __enter__(self) -> "MSSScreenCapture":
        return self
    
    def __exit__(self, *args) -> None:
        self.close()
