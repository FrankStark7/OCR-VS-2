"""Windows OCR engine using WinRT (Windows 10/11 built-in OCR)."""

import asyncio
from typing import Optional
from PIL import Image

# Windows OCR requires winocr package
try:
    import winocr
    WINOCR_AVAILABLE = True
except ImportError:
    WINOCR_AVAILABLE = False


class WindowsOCR:
    """
    Windows OCR engine using WinRT.
    
    This uses the built-in Windows 10/11 OCR which is GPU-accelerated
    and significantly faster than Tesseract for screen text.
    """
    
    def __init__(self, language: str = "en") -> None:
        """
        Initialize Windows OCR.
        
        Args:
            language: Language code (e.g., 'en', 'de', 'fr', 'ja')
        """
        self.language = language
        self._available = WINOCR_AVAILABLE
        # Create a dedicated event loop for OCR
        self._loop: Optional[asyncio.AbstractEventLoop] = None
    
    def _get_loop(self) -> asyncio.AbstractEventLoop:
        """Get or create the event loop."""
        if self._loop is None or self._loop.is_closed():
            self._loop = asyncio.new_event_loop()
        return self._loop
    
    @property
    def is_available(self) -> bool:
        """Check if Windows OCR is available."""
        return self._available
    
    def get_installation_instructions(self) -> str:
        """Get instructions for installing winocr."""
        return """
Windows OCR requires the 'winocr' package:

    pip install winocr

This package provides Python bindings to Windows 10/11 built-in OCR.
No additional installation needed - it uses the OS OCR engine.

Supported languages depend on your Windows language packs.
"""
    
    def recognize(self, image: Image.Image) -> str:
        """
        Perform OCR on an image using Windows OCR.
        
        Args:
            image: PIL Image to recognize
            
        Returns:
            Recognized text string
        """
        if not self._available:
            return "[Windows OCR not available - pip install winocr]"
        
        try:
            # Windows OCR works best with RGB (not RGBA or L)
            if image.mode != "RGB":
                image = image.convert("RGB")
            
            # Run async OCR using dedicated loop (avoids asyncio.run issues)
            loop = self._get_loop()
            result = loop.run_until_complete(
                winocr.recognize_pil(image, lang=self.language)
            )
            
            # Extract text from result
            if result and result.text:
                text = result.text.strip()
                return text
            return ""
            
        except Exception as e:
            return f"[OCR Error: {e}]"
    
    def recognize_fast(self, image: Image.Image) -> str:
        """
        Perform fast OCR - alias for recognize since Windows OCR is already fast.
        
        Args:
            image: PIL Image to recognize
            
        Returns:
            Recognized text string
        """
        return self.recognize(image)
