"""Control buttons - standalone draggable Reset Spells and Mute Audio buttons."""

from PyQt6.QtWidgets import QWidget, QPushButton, QHBoxLayout
from PyQt6.QtCore import Qt, QPoint, pyqtSignal
from PyQt6.QtGui import QPainter, QColor

from typing import Optional


class DraggableButton(QWidget):
    """
    Base class for standalone draggable button widgets.
    
    Frameless, always on top, remembers position.
    """
    
    def __init__(
        self,
        text: str,
        initial_x: int = 10,
        initial_y: int = 10,
        on_position_changed: callable = None
    ) -> None:
        """
        Initialize the draggable button.
        
        Args:
            text: Button text
            initial_x: Initial X position
            initial_y: Initial Y position
            on_position_changed: Callback when position changes
        """
        super().__init__()
        self._text = text
        self._on_position_changed = on_position_changed
        self._drag_position: Optional[QPoint] = None
        
        self._setup_window()
        self._setup_ui()
        
        self.move(initial_x, initial_y)
    
    def _setup_window(self) -> None:
        """Configure window properties."""
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
    
    def _setup_ui(self) -> None:
        """Set up the UI - to be overridden."""
        pass
    
    def _save_position(self) -> None:
        """Save current position."""
        if self._on_position_changed:
            pos = self.pos()
            self._on_position_changed(self._text, pos.x(), pos.y())
    
    # Mouse events for dragging
    def mousePressEvent(self, event) -> None:
        """Start dragging."""
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_position = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
    
    def mouseMoveEvent(self, event) -> None:
        """Handle dragging."""
        if event.buttons() == Qt.MouseButton.LeftButton and self._drag_position:
            self.move(event.globalPosition().toPoint() - self._drag_position)
    
    def mouseReleaseEvent(self, event) -> None:
        """End dragging."""
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_position = None
            self._save_position()


class ResetSpellsButton(DraggableButton):
    """
    Standalone Reset Spells button.
    
    When clicked, clears all tracked spells from all windows.
    """
    
    clicked = pyqtSignal()
    
    def __init__(
        self,
        initial_x: int = 10,
        initial_y: int = 50,
        on_position_changed: callable = None
    ) -> None:
        super().__init__("Reset Spells", initial_x, initial_y, on_position_changed)
    
    def _setup_ui(self) -> None:
        """Set up the button."""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        self._button = QPushButton("Reset Spells")
        self._button.setStyleSheet("""
            QPushButton {
                background-color: #d32f2f;
                color: white;
                font-weight: bold;
                font-size: 10pt;
                padding: 8px 16px;
                border: none;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #f44336;
            }
            QPushButton:pressed {
                background-color: #b71c1c;
            }
        """)
        self._button.clicked.connect(self._on_click)
        layout.addWidget(self._button)
        
        self.adjustSize()
    
    def _on_click(self) -> None:
        """Handle button click."""
        self.clicked.emit()
    
    def paintEvent(self, event) -> None:
        """Paint transparent background."""
        pass  # Fully transparent background


class MuteAudioButton(DraggableButton):
    """
    Standalone Mute Audio toggle button.
    
    Toggles audio mute state on click.
    """
    
    toggled = pyqtSignal(bool)  # True = muted
    
    def __init__(
        self,
        initial_x: int = 10,
        initial_y: int = 10,
        on_position_changed: callable = None,
        initial_muted: bool = False
    ) -> None:
        self._muted = initial_muted
        super().__init__("Mute Audio", initial_x, initial_y, on_position_changed)
        self._update_button_style()
    
    def _setup_ui(self) -> None:
        """Set up the button."""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        self._button = QPushButton("🔊 Audio ON")
        self._button.clicked.connect(self._on_click)
        layout.addWidget(self._button)
        
        self.adjustSize()
    
    def _update_button_style(self) -> None:
        """Update button appearance based on mute state."""
        if self._muted:
            self._button.setText("🔇 Audio OFF")
            self._button.setStyleSheet("""
                QPushButton {
                    background-color: #757575;
                    color: white;
                    font-weight: bold;
                    font-size: 10pt;
                    padding: 8px 16px;
                    border: none;
                    border-radius: 4px;
                }
                QPushButton:hover {
                    background-color: #9e9e9e;
                }
                QPushButton:pressed {
                    background-color: #616161;
                }
            """)
        else:
            self._button.setText("🔊 Audio ON")
            self._button.setStyleSheet("""
                QPushButton {
                    background-color: #388e3c;
                    color: white;
                    font-weight: bold;
                    font-size: 10pt;
                    padding: 8px 16px;
                    border: none;
                    border-radius: 4px;
                }
                QPushButton:hover {
                    background-color: #4caf50;
                }
                QPushButton:pressed {
                    background-color: #2e7d32;
                }
            """)
        
        self.adjustSize()
    
    def _on_click(self) -> None:
        """Handle button click."""
        self._muted = not self._muted
        self._update_button_style()
        self.toggled.emit(self._muted)
    
    @property
    def muted(self) -> bool:
        """Get current mute state."""
        return self._muted
    
    @muted.setter
    def muted(self, value: bool) -> None:
        """Set mute state."""
        if self._muted != value:
            self._muted = value
            self._update_button_style()
    
    def paintEvent(self, event) -> None:
        """Paint transparent background."""
        pass  # Fully transparent background
