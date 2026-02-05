"""Application-wide settings and constants."""

from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class OCRSettings:
    """Settings for OCR processing."""
    language: str = "eng"
    psm_mode: int = 7  # Single line mode
    invert_colors: bool = True
    upscale_factor: int = 1  # Disabled - high DPI already provides large images


@dataclass
class CaptureSettings:
    """Settings for screen capture."""
    target_fps: int = 20
    similarity_threshold: float = 0.98


@dataclass
class LineDetectionSettings:
    """Settings for auto-detect algorithm."""
    min_line_height: int = 10
    max_line_height: int = 30
    min_consecutive_jumps: int = 15


@dataclass
class AppSettings:
    """Main application settings container."""
    ocr: OCRSettings = field(default_factory=OCRSettings)
    capture: CaptureSettings = field(default_factory=CaptureSettings)
    line_detection: LineDetectionSettings = field(default_factory=LineDetectionSettings)
    
    # Paths
    config_dir: Path = field(default_factory=lambda: Path.home() / ".ocr_vs2")
    profiles_file: Path = field(default_factory=lambda: Path.home() / ".ocr_vs2" / "profiles.json")
    
    def ensure_config_dir(self) -> None:
        """Create config directory if it doesn't exist."""
        self.config_dir.mkdir(parents=True, exist_ok=True)


# Global default settings instance
DEFAULT_SETTINGS = AppSettings()
