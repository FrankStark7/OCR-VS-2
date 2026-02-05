"""Test result window - displays slices and OCR results."""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QScrollArea, QLabel, 
    QHBoxLayout, QFrame, QSizePolicy
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap, QImage
from PIL import Image
from typing import List, Tuple


def pil_to_qpixmap(pil_image: Image.Image) -> QPixmap:
    """Convert PIL Image to QPixmap."""
    if pil_image.mode != "RGB":
        pil_image = pil_image.convert("RGB")
    
    data = pil_image.tobytes("raw", "RGB")
    qimage = QImage(
        data, 
        pil_image.width, 
        pil_image.height, 
        pil_image.width * 3,
        QImage.Format.Format_RGB888
    )
    return QPixmap.fromImage(qimage)


class TestResultWindow(QWidget):
    """
    Window to display test slicing and OCR results.
    
    Shows each slice image with OCR text beside it,
    separated by blue lines.
    """
    
    def __init__(self) -> None:
        super().__init__()
        self._setup_ui()
    
    def _setup_ui(self) -> None:
        """Set up the window UI."""
        self.setWindowTitle("Test Results - Slices & OCR")
        self.setMinimumSize(600, 400)
        self.resize(800, 600)
        
        # Main layout
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        
        # Scroll area for results
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        
        # Container for slices
        self._container = QWidget()
        self._container_layout = QVBoxLayout(self._container)
        self._container_layout.setSpacing(0)
        self._container_layout.setContentsMargins(5, 5, 5, 5)
        
        scroll.setWidget(self._container)
        layout.addWidget(scroll)
        
        # Status label
        self._status_label = QLabel("No test run yet")
        layout.addWidget(self._status_label)
    
    def display_results(self, slices: List[Tuple[Image.Image, str, int]]) -> None:
        """
        Display slice images with OCR text.
        
        Args:
            slices: List of (image, ocr_text, row_index) tuples
        """
        # Clear previous results
        self._clear_results()
        
        for image, ocr_text, row_index in slices:
            self._add_slice_row(image, ocr_text, row_index)
        
        self._status_label.setText(f"Displayed {len(slices)} slices")
    
    def _clear_results(self) -> None:
        """Clear all displayed results."""
        while self._container_layout.count():
            item = self._container_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
    
    def _add_slice_row(self, image: Image.Image, ocr_text: str, 
                       row_index: int) -> None:
        """Add a single slice row to display."""
        # Row container
        row_widget = QFrame()
        row_widget.setFrameShape(QFrame.Shape.NoFrame)
        row_layout = QHBoxLayout(row_widget)
        row_layout.setContentsMargins(0, 0, 0, 0)
        row_layout.setSpacing(10)
        
        # Row number
        row_label = QLabel(f"{row_index + 1}:")
        row_label.setFixedWidth(30)
        row_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        row_layout.addWidget(row_label)
        
        # Image
        img_label = QLabel()
        pixmap = pil_to_qpixmap(image)
        img_label.setPixmap(pixmap)
        img_label.setFixedHeight(pixmap.height())
        row_layout.addWidget(img_label)
        
        # OCR text
        text_label = QLabel(ocr_text)
        text_label.setWordWrap(True)
        text_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        text_label.setStyleSheet("color: #00ff00; font-family: Consolas, monospace;")
        row_layout.addWidget(text_label)
        
        self._container_layout.addWidget(row_widget)
        
        # Blue separator line
        separator = QFrame()
        separator.setFrameShape(QFrame.Shape.HLine)
        separator.setFixedHeight(3)
        separator.setStyleSheet("background-color: #0000ff;")
        self._container_layout.addWidget(separator)
