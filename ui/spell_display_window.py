"""Spell display windows - shows tracked spell cooldowns with icons."""

from PyQt6.QtWidgets import (
    QWidget, QGridLayout, QLabel, QApplication
)
from PyQt6.QtCore import Qt, QPoint, QSize
from PyQt6.QtGui import QPixmap, QFont, QPainter, QColor

from typing import Optional
from pathlib import Path

from services.spell_tracker import ActiveSpell, SpellCategory


class SpellIconWidget(QWidget):
    """
    Widget displaying a single spell icon with countdown timer.
    
    Shows the spell icon with the remaining cooldown time overlaid
    in the center. Becomes semi-transparent when cooldown expires.
    """
    
    ICON_SIZE = 48
    
    def __init__(self, active_spell: ActiveSpell, parent: QWidget = None) -> None:
        super().__init__(parent)
        self._active_spell = active_spell
        self._pixmap: Optional[QPixmap] = None
        
        self.setFixedSize(self.ICON_SIZE, self.ICON_SIZE)
        self._load_icon()
    
    def _load_icon(self) -> None:
        """Load the spell icon."""
        if self._active_spell.spell.icon_path and self._active_spell.spell.icon_path.exists():
            print(f"[DEBUG] Loading icon: {self._active_spell.spell.name} -> {self._active_spell.spell.icon_path}")
            self._pixmap = QPixmap(str(self._active_spell.spell.icon_path))
            self._pixmap = self._pixmap.scaled(
                self.ICON_SIZE, self.ICON_SIZE,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
        else:
            # Create placeholder icon
            print(f"[DEBUG] No icon found for: {self._active_spell.spell.name}, icon_path={self._active_spell.spell.icon_path}")
            self._pixmap = QPixmap(self.ICON_SIZE, self.ICON_SIZE)
            self._pixmap.fill(QColor(80, 80, 80))
    
    def update_spell(self, active_spell: ActiveSpell) -> None:
        """Update the active spell data."""
        self._active_spell = active_spell
        self.update()
    
    def paintEvent(self, event) -> None:
        """Paint the icon with countdown overlay."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        if self._pixmap:
            # Draw icon (semi-transparent if expired)
            if self._active_spell.is_expired:
                painter.setOpacity(0.5)
            
            painter.drawPixmap(0, 0, self._pixmap)
            painter.setOpacity(1.0)
        
        # Draw countdown text (only if not expired)
        if not self._active_spell.is_expired:
            remaining = self._active_spell.remaining_seconds
            
            # Format time
            if remaining >= 60:
                text = f"{remaining // 60}:{remaining % 60:02d}"
            else:
                text = str(remaining)
            
            # Draw text with shadow for visibility
            font = QFont("Arial", 14, QFont.Weight.Bold)
            painter.setFont(font)
            
            # Shadow
            painter.setPen(QColor(0, 0, 0))
            painter.drawText(
                self.rect().adjusted(1, 1, 1, 1),
                Qt.AlignmentFlag.AlignCenter,
                text
            )
            
            # Main text
            painter.setPen(QColor(255, 255, 255))
            painter.drawText(
                self.rect(),
                Qt.AlignmentFlag.AlignCenter,
                text
            )


class SpellDisplayWindow(QWidget):
    """
    Window displaying spell cooldowns for a specific category.
    
    Frameless, always on top, draggable, remembers position.
    Auto-populates with spell icons that have countdown timers.
    Max 10 icons per row, then wraps to new row.
    """
    
    ICONS_PER_ROW = 10
    ICON_SIZE = SpellIconWidget.ICON_SIZE
    SPACING = 4
    PADDING = 10
    
    def __init__(
        self,
        category: SpellCategory,
        initial_x: int = 100,
        initial_y: int = 100,
        on_position_changed: callable = None
    ) -> None:
        """
        Initialize the spell display window.
        
        Args:
            category: The category of spells to display
            initial_x: Initial X position
            initial_y: Initial Y position
            on_position_changed: Callback when window is moved
        """
        super().__init__()
        self._category = category
        self._on_position_changed = on_position_changed
        self._drag_position: Optional[QPoint] = None
        self._spell_widgets: dict[str, SpellIconWidget] = {}
        
        self._setup_window()
        self._setup_ui()
        
        self.move(initial_x, initial_y)
    
    def _setup_window(self) -> None:
        """Configure window properties."""
        # Frameless, always on top, no taskbar icon
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        # Style
        self.setStyleSheet("""
            SpellDisplayWindow {
                background-color: rgba(30, 30, 30, 200);
                border: 1px solid #555;
                border-radius: 5px;
            }
        """)
    
    def _setup_ui(self) -> None:
        """Set up the UI."""
        self._layout = QGridLayout(self)
        self._layout.setContentsMargins(self.PADDING, self.PADDING, self.PADDING, self.PADDING)
        self._layout.setSpacing(self.SPACING)
        
        # Title label (shown when no icons)
        self._title_label = QLabel(self._category.value)
        self._title_label.setStyleSheet("""
            color: rgba(255, 255, 255, 150);
            font-size: 14pt;
            font-weight: bold;
        """)
        self._title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._layout.addWidget(self._title_label, 0, 0, 1, self.ICONS_PER_ROW)
        
        self._update_size()
    
    def _update_size(self) -> None:
        """Update window size based on content."""
        icon_count = len(self._spell_widgets)
        
        if icon_count == 0:
            # Show just the title
            width = 150
            height = 40
        else:
            cols = min(icon_count, self.ICONS_PER_ROW)
            rows = (icon_count + self.ICONS_PER_ROW - 1) // self.ICONS_PER_ROW
            
            width = cols * (self.ICON_SIZE + self.SPACING) - self.SPACING + 2 * self.PADDING
            height = rows * (self.ICON_SIZE + self.SPACING) - self.SPACING + 2 * self.PADDING
        
        self.setFixedSize(max(width, 100), max(height, 40))
    
    def add_spell(self, active_spell: ActiveSpell) -> None:
        """
        Add a spell to the display.
        
        Args:
            active_spell: The active spell to display
        """
        key = active_spell.unique_key
        
        if key in self._spell_widgets:
            # Update existing widget
            self._spell_widgets[key].update_spell(active_spell)
            return
        
        # Hide title when we have icons
        if len(self._spell_widgets) == 0:
            self._title_label.hide()
        
        # Create new icon widget
        widget = SpellIconWidget(active_spell, self)
        self._spell_widgets[key] = widget
        
        # Add to layout
        self._relayout_icons()
        
        widget.show()
        self._update_size()
    
    def update_spell(self, active_spell: ActiveSpell) -> None:
        """
        Update a spell's display.
        
        Args:
            active_spell: The active spell with updated data
        """
        key = active_spell.unique_key
        if key in self._spell_widgets:
            self._spell_widgets[key].update_spell(active_spell)
    
    def remove_spell(self, active_spell: ActiveSpell) -> None:
        """
        Remove a spell from the display.
        
        Args:
            active_spell: The spell to remove
        """
        key = active_spell.unique_key
        if key in self._spell_widgets:
            widget = self._spell_widgets.pop(key)
            self._layout.removeWidget(widget)
            widget.deleteLater()
            
            self._relayout_icons()
            self._update_size()
        
        # Show title if no icons
        if len(self._spell_widgets) == 0:
            self._title_label.show()
    
    def clear_all(self) -> None:
        """Remove all spell icons."""
        for widget in list(self._spell_widgets.values()):
            self._layout.removeWidget(widget)
            widget.deleteLater()
        
        self._spell_widgets.clear()
        self._title_label.show()
        self._update_size()
    
    def _relayout_icons(self) -> None:
        """Relayout all icons in grid."""
        for i, (key, widget) in enumerate(self._spell_widgets.items()):
            row = i // self.ICONS_PER_ROW
            col = i % self.ICONS_PER_ROW
            
            # Remove from old position
            self._layout.removeWidget(widget)
            
            # Add to new position
            self._layout.addWidget(widget, row, col)
    
    def paintEvent(self, event) -> None:
        """Paint the background."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Draw rounded rectangle background
        painter.setBrush(QColor(30, 30, 30, 200))
        painter.setPen(QColor(85, 85, 85))
        painter.drawRoundedRect(self.rect().adjusted(0, 0, -1, -1), 5, 5)
    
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
        """End dragging and save position."""
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_position = None
            if self._on_position_changed:
                pos = self.pos()
                self._on_position_changed(self._category, pos.x(), pos.y())
    
    @property
    def category(self) -> SpellCategory:
        """Get the category."""
        return self._category
