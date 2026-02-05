"""Tesseract OCR engine wrapper."""

import subprocess
import shutil
from dataclasses import dataclass
from typing import Optional, Protocol
from PIL import Image

try:
    import pytesseract
except ImportError:
    pytesseract = None


class OCREngineProtocol(Protocol):
    """Protocol for OCR engine implementations."""
    
    def recognize(self, image: Image.Image) -> str:
        """Perform OCR on an image."""
        ...


@dataclass
class TesseractConfig:
    """Configuration for Tesseract OCR."""
    language: str = "eng"
    psm_mode: int = 7  # Single line mode
    oem_mode: int = 3  # Default OCR Engine Mode
    
    def to_config_string(self) -> str:
        """Convert to Tesseract config string."""
        return f"--psm {self.psm_mode} --oem {self.oem_mode}"


class TesseractOCR:
    """Tesseract OCR engine wrapper."""
    
    def __init__(self, config: Optional[TesseractConfig] = None,
                 tesseract_path: Optional[str] = None) -> None:
        """
        Initialize Tesseract OCR.
        
        Args:
            config: Tesseract configuration
            tesseract_path: Path to tesseract executable (optional)
        """
        self.config = config or TesseractConfig()
        
        if tesseract_path and pytesseract:
            pytesseract.pytesseract.tesseract_cmd = tesseract_path
        
        self._available = self._check_availability()
    
    def _check_availability(self) -> bool:
        """Check if Tesseract is available."""
        if pytesseract is None:
            return False
        
        # Check common Windows installation paths
        common_paths = [
            r"C:\Program Files\Tesseract-OCR\tesseract.exe",
            r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        ]
        
        # First check if tesseract is in PATH
        if shutil.which("tesseract"):
            return True
        
        # Check common paths
        for path in common_paths:
            if shutil.which(path):
                pytesseract.pytesseract.tesseract_cmd = path
                return True
        
        return False
    
    @property
    def is_available(self) -> bool:
        """Check if OCR engine is available."""
        return self._available
    
    def get_installation_instructions(self) -> str:
        """Get instructions for installing Tesseract."""
        return """
Tesseract OCR is not installed. Please install it:

1. Download from: https://github.com/UB-Mannheim/tesseract/wiki
   (Get the latest tesseract-ocr-w64-setup-xxx.exe)

2. Run the installer and note the installation path
   (Default: C:\\Program Files\\Tesseract-OCR)

3. Restart this application after installation

Alternative: Install via Chocolatey:
   choco install tesseract
"""
    
    def recognize(self, image: Image.Image) -> str:
        """
        Perform OCR on an image.
        
        Args:
            image: PIL Image to recognize
            
        Returns:
            Recognized text string
        """
        if not self._available:
            return "[Tesseract not available]"
        
        try:
            text = pytesseract.image_to_string(
                image,
                lang=self.config.language,
                config=self.config.to_config_string()
            )
            return text.strip()
        except Exception as e:
            return f"[OCR Error: {e}]"
    
    def recognize_with_confidence(self, image: Image.Image) -> tuple[str, float]:
        """
        Perform OCR and return text with confidence.
        
        Args:
            image: PIL Image to recognize
            
        Returns:
            Tuple of (text, average_confidence)
        """
        if not self._available:
            return "[Tesseract not available]", 0.0
        
        try:
            data = pytesseract.image_to_data(
                image,
                lang=self.config.language,
                config=self.config.to_config_string(),
                output_type=pytesseract.Output.DICT
            )
            
            # Extract text and calculate average confidence
            words = []
            confidences = []
            
            for i, conf in enumerate(data["conf"]):
                if int(conf) > 0:
                    words.append(data["text"][i])
                    confidences.append(int(conf))
            
            text = " ".join(w for w in words if w.strip())
            avg_conf = sum(confidences) / len(confidences) if confidences else 0.0
            
            return text, avg_conf / 100.0
        except Exception as e:
            return f"[OCR Error: {e}]", 0.0


def create_ocr_engine(config: Optional[TesseractConfig] = None) -> TesseractOCR:
    """Factory function to create OCR engine."""
    return TesseractOCR(config=config)
