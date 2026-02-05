"""ROI overlay window - displays red rectangle on screen."""

from PyQt6.QtWidgets import QWidget
from PyQt6.QtCore import Qt, QRect
from PyQt6.QtGui import QPainter, QPen, QColor


class ROIOverlay(QWidget):
    """
    Transparent overlay window that displays the ROI rectangle.
    
    Shows a red-bordered, transparent rectangle over the screen
    to indicate the capture area. Cut lines are shown in green.
    """
    
    def __init__(self) -> None:
        super().__init__()
        self._setup_window()
        
        # ROI coordinates
        self._top_left_x = 0
        self._top_left_y = 0
        self._bottom_right_x = 100
        self._bottom_right_y = 100
        
        # Cut line positions (Y coordinates relative to ROI)
        self._cut_lines: list[int] = []
        self._row_labels: bool = True
        self._lines_visible: bool = True  # Toggle for hiding lines during WORK

    def _setup_window(self) -> None:
        """Configure window properties for overlay."""
        # Frameless, always on top, transparent, click-through
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool |
            Qt.WindowType.WindowTransparentForInput
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        
        # Cover entire screen
        from PyQt6.QtWidgets import QApplication
        screen = QApplication.primaryScreen()
        if screen:
            geometry = screen.geometry()
            self.setGeometry(geometry)
    
    def set_roi(self, top_left_x: int, top_left_y: int,
                bottom_right_x: int, bottom_right_y: int) -> None:
        """
        Set ROI coordinates.
        
        Args:
            top_left_x: Left X coordinate
            top_left_y: Top Y coordinate
            bottom_right_x: Right X coordinate
            bottom_right_y: Bottom Y coordinate
        """
        self._top_left_x = top_left_x
        self._top_left_y = top_left_y
        self._bottom_right_x = bottom_right_x
        self._bottom_right_y = bottom_right_y
        self.update()
    
    def set_cut_lines(self, positions: list[int]) -> None:
        """
        Set cut line positions.
        
        Args:
            positions: List of Y positions relative to ROI top
        """
        self._cut_lines = positions
        self.update()
    
    def clear_cut_lines(self) -> None:
        """Clear all cut lines."""
        self._cut_lines = []
        self.update()

    def set_lines_visible(self, visible: bool) -> None:
        """Show or hide cut lines without clearing them."""
        self._lines_visible = visible
        self.update()

    def paintEvent(self, event) -> None:
        """Draw the ROI rectangle and cut lines."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Draw ROI rectangle (red border) - only if lines are visible (not in work mode)
        if self._lines_visible:
            roi_rect = QRect(
                self._top_left_x,
                self._top_left_y,
                self._bottom_right_x - self._top_left_x,
                self._bottom_right_y - self._top_left_y
            )
            
            # Red border
            pen = QPen(QColor(255, 0, 0))
            pen.setWidth(2)
            painter.setPen(pen)
            painter.drawRect(roi_rect)
        
        # Draw cut lines (green) - only if visible
        if self._cut_lines and self._lines_visible:
            pen = QPen(QColor(0, 255, 0))
            pen.setWidth(1)
            painter.setPen(pen)
            
            for i, y_pos in enumerate(self._cut_lines):
                y = self._top_left_y + y_pos
                painter.drawLine(
                    self._top_left_x, y,
                    self._bottom_right_x, y
                )
                
                # Draw row number on right side
                if self._row_labels and i < len(self._cut_lines) - 1:
                    painter.drawText(
                        self._bottom_right_x + 5,
                        y + 12,
                        str(i + 1)
                    )
