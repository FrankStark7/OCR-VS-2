"""Image preprocessing for OCR optimization."""

from dataclasses import dataclass
from typing import Protocol
from PIL import Image, ImageOps, ImageFilter, ImageEnhance
import numpy as np
import cv2


class ImageProcessorProtocol(Protocol):
    """Protocol for image processing implementations."""
    
    def preprocess_for_ocr(self, image: Image.Image) -> Image.Image:
        """Preprocess image for better OCR results."""
        ...


@dataclass
class OCRPreprocessor:
    """Preprocesses images for optimal OCR recognition."""
    
    invert_colors: bool = True
    downscale_factor: float = 1.0  # Downscale to counter DPI scaling
    upscale_factor: float = 1.0  # Upscale for small images
    apply_threshold: bool = False
    denoise: bool = False
    convert_grayscale: bool = True  # Set False for Windows OCR (needs RGB)
    sharpen: bool = False  # Sharpen text edges
    add_border: bool = False  # Add white border (helps OCR at edges)
    enhance_contrast: bool = False  # Boost contrast before threshold
    
    def preprocess_for_ocr(self, image: Image.Image) -> Image.Image:
        """
        Apply preprocessing steps to optimize OCR accuracy.
        
        Args:
            image: Input PIL Image
            
        Returns:
            Preprocessed PIL Image
        """
        processed = image
        
        # Downscale to counter high DPI (reduces processing time significantly)
        if self.downscale_factor < 1.0:
            new_size = (
                int(processed.width * self.downscale_factor),
                int(processed.height * self.downscale_factor)
            )
            # Use BILINEAR for good balance of speed/quality
            processed = processed.resize(new_size, Image.Resampling.BILINEAR)
        
        # Upscale for small images (improves OCR accuracy)
        if self.upscale_factor > 1.0:
            new_size = (
                int(processed.width * self.upscale_factor),
                int(processed.height * self.upscale_factor)
            )
            processed = processed.resize(new_size, Image.Resampling.LANCZOS)
        
        # Convert to grayscale (only for Tesseract, not Windows OCR)
        if self.convert_grayscale and processed.mode != "L":
            processed = processed.convert("L")
        
        # Enhance contrast before thresholding
        if self.enhance_contrast:
            processed = self._enhance_contrast(processed)
        
        # Invert colors (black text on white background is better for Tesseract)
        if self.invert_colors:
            processed = ImageOps.invert(processed)
        
        # Sharpen text edges
        if self.sharpen:
            processed = self._sharpen(processed)
        
        # Apply threshold for clean binary image (skip for speed)
        if self.apply_threshold:
            processed = self._apply_threshold(processed)
        
        # Denoise if enabled (skip for speed)
        if self.denoise:
            processed = self._denoise(processed)
        
        # Add white border around image
        if self.add_border:
            processed = self._add_border(processed)
        
        return processed
    
    def _enhance_contrast(self, image: Image.Image) -> Image.Image:
        """Enhance contrast to make text stand out."""
        enhancer = ImageEnhance.Contrast(image)
        return enhancer.enhance(2.0)  # 2x contrast
    
    def _sharpen(self, image: Image.Image) -> Image.Image:
        """Sharpen text edges using unsharp mask."""
        return image.filter(ImageFilter.UnsharpMask(radius=2, percent=150, threshold=3))
    
    def _add_border(self, image: Image.Image, border_size: int = 10) -> Image.Image:
        """Add white border around image."""
        return ImageOps.expand(image, border=border_size, fill='white')
    
    def _apply_threshold(self, image: Image.Image) -> Image.Image:
        """Apply adaptive thresholding to get pure black text on white background."""
        # Convert to grayscale first
        if image.mode != "L":
            gray = image.convert("L")
        else:
            gray = image
        
        img_array = np.array(gray)
        
        # Use adaptive thresholding - handles varying lighting better
        thresholded = cv2.adaptiveThreshold(
            img_array,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            11,  # Block size
            2    # C constant
        )
        
        # Convert to RGB for Windows OCR
        bw_image = Image.fromarray(thresholded)
        return bw_image.convert("RGB")
    
    def _denoise(self, image: Image.Image) -> Image.Image:
        """Apply denoising."""
        img_array = np.array(image)
        if len(img_array.shape) == 2:  # Grayscale
            denoised = cv2.fastNlMeansDenoising(img_array, None, 10, 7, 21)
        else:  # Color
            denoised = cv2.fastNlMeansDenoisingColored(img_array, None, 10, 10, 7, 21)
        return Image.fromarray(denoised)


def create_default_preprocessor() -> OCRPreprocessor:
    """Factory function to create default preprocessor."""
    return OCRPreprocessor(
        invert_colors=True,
        upscale_factor=2,
        apply_threshold=True,
        denoise=False
    )
