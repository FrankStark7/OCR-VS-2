"""Profile button widget for profile selection."""

from PyQt6.QtWidgets import QPushButton, QLineEdit, QHBoxLayout, QWidget
from PyQt6.QtCore import pyqtSignal


class ProfileButton(QWidget):
    """
    Combined button and name input for a profile slot.
    
    Shows button for selection and editable name field.
    """
    
    clicked = pyqtSignal(int)  # Emits profile ID when clicked
    name_changed = pyqtSignal(int, str)  # Emits (profile_id, new_name)
    
    def __init__(self, profile_id: int, name: str = "") -> None:
        super().__init__()
        self._profile_id = profile_id
        self._is_active = False
        self._setup_ui(name)
    
    def _setup_ui(self, name: str) -> None:
        """Set up the widget UI."""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)
        
        # Selection button
        self._button = QPushButton(str(self._profile_id))
        self._button.setFixedWidth(30)
        self._button.setCheckable(True)
        self._button.clicked.connect(self._on_clicked)
        layout.addWidget(self._button)
        
        # Name input
        self._name_input = QLineEdit(name)
        self._name_input.setPlaceholderText(f"Profile {self._profile_id}")
        self._name_input.editingFinished.connect(self._on_name_changed)
        layout.addWidget(self._name_input)
        
        self._update_style()
    
    def _on_clicked(self) -> None:
        """Handle button click."""
        self.clicked.emit(self._profile_id)
    
    def _on_name_changed(self) -> None:
        """Handle name edit finished."""
        self.name_changed.emit(self._profile_id, self._name_input.text())
    
    def set_active(self, active: bool) -> None:
        """Set whether this profile is active."""
        self._is_active = active
        self._button.setChecked(active)
        self._update_style()
    
    def set_name(self, name: str) -> None:
        """Set the profile name."""
        self._name_input.setText(name)
    
    def get_name(self) -> str:
        """Get the current profile name."""
        return self._name_input.text()
    
    def _update_style(self) -> None:
        """Update button style based on active state."""
        if self._is_active:
            self._button.setStyleSheet("""
                QPushButton {
                    background-color: #4CAF50;
                    color: white;
                    font-weight: bold;
                    border: 2px solid #45a049;
                }
            """)
        else:
            self._button.setStyleSheet("""
                QPushButton {
                    background-color: #555;
                    color: white;
                }
                QPushButton:hover {
                    background-color: #666;
                }
            """)
