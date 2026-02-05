"""Labeled input field widget."""

from PyQt6.QtWidgets import QWidget, QHBoxLayout, QLabel, QLineEdit, QSpinBox
from PyQt6.QtCore import pyqtSignal, Qt


class LabeledIntInput(QWidget):
    """
    Labeled integer input field.
    
    Combines a label with a spinbox for integer input.
    """
    
    value_changed = pyqtSignal(int)
    enter_pressed = pyqtSignal()
    
    def __init__(self, label: str, min_val: int = 0, 
                 max_val: int = 10000, default: int = 0) -> None:
        super().__init__()
        self._setup_ui(label, min_val, max_val, default)
    
    def _setup_ui(self, label: str, min_val: int, 
                  max_val: int, default: int) -> None:
        """Set up the widget UI."""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)
        
        # Label
        self._label = QLabel(label)
        self._label.setMinimumWidth(80)
        layout.addWidget(self._label)
        
        # Spinbox
        self._spinbox = QSpinBox()
        self._spinbox.setRange(min_val, max_val)
        self._spinbox.setValue(default)
        self._spinbox.setMinimumWidth(80)
        self._spinbox.valueChanged.connect(self._on_value_changed)
        layout.addWidget(self._spinbox)
    
    def _on_value_changed(self, value: int) -> None:
        """Handle value change."""
        self.value_changed.emit(value)
    
    def keyPressEvent(self, event) -> None:
        """Handle key press for enter."""
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.enter_pressed.emit()
        super().keyPressEvent(event)
    
    def value(self) -> int:
        """Get current value."""
        return self._spinbox.value()
    
    def set_value(self, value: int) -> None:
        """Set the value."""
        self._spinbox.setValue(value)
    
    def set_label(self, text: str) -> None:
        """Set the label text."""
        self._label.setText(text)


class LabeledFloatInput(QWidget):
    """
    Labeled float input field.
    
    Uses a line edit for decimal values.
    """
    
    value_changed = pyqtSignal(float)
    enter_pressed = pyqtSignal()
    
    def __init__(self, label: str, default: float = 0.0,
                 decimals: int = 2, min_width: int = 80) -> None:
        super().__init__()
        self._decimals = decimals
        self._setup_ui(label, default, min_width)
    
    def _setup_ui(self, label: str, default: float, min_width: int) -> None:
        """Set up the widget UI."""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)
        
        # Label
        self._label = QLabel(label)
        self._label.setMinimumWidth(min_width)
        layout.addWidget(self._label)
        
        # Line edit
        self._input = QLineEdit(f"{default:.{self._decimals}f}")
        self._input.setMinimumWidth(80)
        self._input.editingFinished.connect(self._on_editing_finished)
        self._input.returnPressed.connect(self._on_enter_pressed)
        layout.addWidget(self._input)
    
    def _on_editing_finished(self) -> None:
        """Handle editing finished."""
        try:
            value = float(self._input.text())
            self.value_changed.emit(value)
        except ValueError:
            pass
    
    def _on_enter_pressed(self) -> None:
        """Handle enter key press."""
        self.enter_pressed.emit()
    
    def keyPressEvent(self, event) -> None:
        """Handle key press for enter."""
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.enter_pressed.emit()
        super().keyPressEvent(event)
    
    def value(self) -> float:
        """Get current value."""
        try:
            return float(self._input.text())
        except ValueError:
            return 0.0
    
    def set_value(self, value: float) -> None:
        """Set the value."""
        self._input.setText(f"{value:.{self._decimals}f}")


class LabeledTextInput(QWidget):
    """
    Labeled text input field.
    
    Simple text input with label.
    """
    
    text_changed = pyqtSignal(str)
    enter_pressed = pyqtSignal()
    
    def __init__(self, label: str, default: str = "",
                 min_width: int = 80, placeholder: str = "") -> None:
        super().__init__()
        self._setup_ui(label, default, min_width, placeholder)
    
    def _setup_ui(self, label: str, default: str, min_width: int, placeholder: str) -> None:
        """Set up the widget UI."""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)
        
        # Label
        self._label = QLabel(label)
        self._label.setMinimumWidth(min_width)
        layout.addWidget(self._label)
        
        # Line edit
        self._input = QLineEdit(default)
        self._input.setPlaceholderText(placeholder)
        self._input.setMinimumWidth(80)
        self._input.textChanged.connect(self._on_text_changed)
        self._input.returnPressed.connect(self._on_enter_pressed)
        layout.addWidget(self._input)
    
    def _on_text_changed(self, text: str) -> None:
        """Handle text changed."""
        self.text_changed.emit(text)
    
    def _on_enter_pressed(self) -> None:
        """Handle enter key press."""
        self.enter_pressed.emit()
    
    def text(self) -> str:
        """Get current text."""
        return self._input.text()
    
    def set_text(self, text: str) -> None:
        """Set the text."""
        self._input.setText(text)
