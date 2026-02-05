"""Main input ROI window - control panel for the application."""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
    QLabel, QFrame, QGridLayout, QGroupBox, QApplication
)
from PyQt6.QtCore import Qt, QPoint, pyqtSignal, QTimer
from PyQt6.QtGui import QKeySequence, QShortcut

from config.profiles import ProfileManager, Profile
from ui.profile_button import ProfileButton
from ui.input_widgets import LabeledIntInput, LabeledFloatInput, LabeledTextInput


class InputROIWindow(QWidget):
    """
    Main control window for ROI configuration.
    
    Features:
    - Always on top toggle
    - ROI coordinate inputs
    - Line slicing parameters
    - Profile management
    - Test/AutoDetect/Work buttons
    """
    
    # Signals
    roi_changed = pyqtSignal(int, int, int, int)  # top_left_x, y, bottom_right_x, y
    params_changed = pyqtSignal(float, float, int)  # line_height, shift_top, rows (floats for precision)
    profile_changed = pyqtSignal(int)
    test_clicked = pyqtSignal()
    autodetect_clicked = pyqtSignal()
    work_clicked = pyqtSignal(bool)  # True = start, False = stop
    settings_changed = pyqtSignal()  # General settings update
    party_names_changed = pyqtSignal(list)  # List of party member names
    
    def __init__(self, profile_manager: ProfileManager) -> None:
        super().__init__()
        self._profile_manager = profile_manager
        self._is_working = False
        self._drag_position: QPoint = None
        self._profile_buttons: dict[int, ProfileButton] = {}
        
        self._setup_window()
        self._setup_ui()
        self._setup_shortcuts()
        self._load_from_profile()
    
    def _setup_window(self) -> None:
        """Configure window properties."""
        self.setWindowTitle("InputROI")
        
        # Set window flags
        flags = Qt.WindowType.WindowStaysOnTopHint if self._profile_manager.always_on_top else Qt.WindowType.Widget
        self.setWindowFlags(flags | Qt.WindowType.FramelessWindowHint)
        
        # Dark theme
        self.setStyleSheet("""
            QWidget {
                background-color: #1e1e1e;
                color: #ffffff;
                font-size: 10pt;
            }
            QLineEdit, QSpinBox {
                background-color: #333;
                border: 1px solid #555;
                padding: 3px;
                color: white;
            }
            QPushButton {
                background-color: #444;
                border: 1px solid #666;
                padding: 5px 10px;
                color: white;
            }
            QPushButton:hover {
                background-color: #555;
            }
            QPushButton:pressed {
                background-color: #333;
            }
            QGroupBox {
                border: 1px solid #555;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
        """)
        
        # Restore geometry
        self.move(self._profile_manager.window_x, self._profile_manager.window_y)
        self.resize(self._profile_manager.window_width, self._profile_manager.window_height)
    
    def _setup_ui(self) -> None:
        """Set up the window UI."""
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)
        
        # Title bar with on-top toggle
        title_bar = self._create_title_bar()
        main_layout.addLayout(title_bar)
        
        # Profile buttons
        profiles_group = self._create_profiles_group()
        main_layout.addWidget(profiles_group)
        
        # ROI coordinates
        coords_group = self._create_coords_group()
        main_layout.addWidget(coords_group)
        
        # Line parameters
        params_group = self._create_params_group()
        main_layout.addWidget(params_group)
        
        # Settings
        settings_group = self._create_settings_group()
        main_layout.addWidget(settings_group)
        
        # Party Names
        party_group = self._create_party_names_group()
        main_layout.addWidget(party_group)
        
        # Action buttons
        actions_layout = self._create_action_buttons()
        main_layout.addLayout(actions_layout)
        
        # Spacer
        main_layout.addStretch()
    
    def _create_title_bar(self) -> QHBoxLayout:
        """Create the title bar with controls."""
        layout = QHBoxLayout()
        
        # Title
        title = QLabel("InputROI")
        title.setStyleSheet("font-weight: bold; font-size: 12pt;")
        layout.addWidget(title)
        
        layout.addStretch()
        
        # Always on top toggle
        self._ontop_btn = QPushButton("OnTop: ON" if self._profile_manager.always_on_top else "OnTop: OFF")
        self._ontop_btn.setCheckable(True)
        self._ontop_btn.setChecked(self._profile_manager.always_on_top)
        self._ontop_btn.clicked.connect(self._toggle_always_on_top)
        layout.addWidget(self._ontop_btn)
        
        # Close button
        close_btn = QPushButton("✕")
        close_btn.setFixedSize(25, 25)
        close_btn.clicked.connect(self.close)
        layout.addWidget(close_btn)
        
        return layout
    
    def _create_profiles_group(self) -> QGroupBox:
        """Create profile selection buttons."""
        group = QGroupBox("Profiles")
        layout = QGridLayout(group)
        
        for i in range(1, 7):
            profile = self._profile_manager.profiles.get(i, Profile(name=str(i)))
            btn = ProfileButton(i, profile.name)
            btn.clicked.connect(self._on_profile_selected)
            btn.name_changed.connect(self._on_profile_name_changed)
            
            # Layout in 2 rows of 3
            row = (i - 1) // 3
            col = (i - 1) % 3
            layout.addWidget(btn, row, col)
            
            self._profile_buttons[i] = btn
        
        # Set active profile
        self._update_profile_buttons()
        
        return group
    
    def _create_coords_group(self) -> QGroupBox:
        """Create ROI coordinate inputs."""
        group = QGroupBox("ROI Coordinates")
        layout = QVBoxLayout(group)
        
        # Top-left
        tl_layout = QHBoxLayout()
        tl_label = QLabel("TopLeft:")
        tl_label.setFixedWidth(70)
        tl_layout.addWidget(tl_label)
        
        self._tl_x = LabeledIntInput("X:", 0, 10000)
        self._tl_x.enter_pressed.connect(self._save_and_emit)
        tl_layout.addWidget(self._tl_x)
        
        self._tl_y = LabeledIntInput("Y:", 0, 10000)
        self._tl_y.enter_pressed.connect(self._save_and_emit)
        tl_layout.addWidget(self._tl_y)
        
        layout.addLayout(tl_layout)
        
        # Bottom-right
        br_layout = QHBoxLayout()
        br_label = QLabel("BottomRight:")
        br_label.setFixedWidth(70)
        br_layout.addWidget(br_label)
        
        self._br_x = LabeledIntInput("X:", 0, 10000)
        self._br_x.enter_pressed.connect(self._save_and_emit)
        br_layout.addWidget(self._br_x)
        
        self._br_y = LabeledIntInput("Y:", 0, 10000)
        self._br_y.enter_pressed.connect(self._save_and_emit)
        br_layout.addWidget(self._br_y)
        
        layout.addLayout(br_layout)
        
        return group
    
    def _create_params_group(self) -> QGroupBox:
        """Create line parameter inputs."""
        group = QGroupBox("Line Parameters")
        layout = QVBoxLayout(group)
        
        # Float inputs for precision (avoids cumulative drift)
        self._line_height = LabeledFloatInput("LineHeight:", default=15.0, decimals=2, min_width=70)
        self._line_height.enter_pressed.connect(self._save_and_emit)
        layout.addWidget(self._line_height)
        
        self._shift_top = LabeledFloatInput("ShiftTop:", default=0.0, decimals=1, min_width=70)
        self._shift_top.enter_pressed.connect(self._save_and_emit)
        layout.addWidget(self._shift_top)
        
        self._rows = LabeledIntInput("Rows:", 1, 100, 10)
        self._rows.enter_pressed.connect(self._save_and_emit)
        layout.addWidget(self._rows)
        
        return group
    
    def _create_settings_group(self) -> QGroupBox:
        """Create settings inputs."""
        group = QGroupBox("Settings")
        layout = QVBoxLayout(group)
        
        self._fps_input = LabeledIntInput("Target FPS:", 1, 60, 
                                          self._profile_manager.target_fps)
        self._fps_input.enter_pressed.connect(self._save_and_emit)
        layout.addWidget(self._fps_input)
        
        self._similarity = LabeledFloatInput("Similarity:", 
                                              self._profile_manager.similarity_threshold)
        self._similarity.enter_pressed.connect(self._save_and_emit)
        layout.addWidget(self._similarity)
        
        return group
    
    def _create_party_names_group(self) -> QGroupBox:
        """Create party names inputs for PartyCD detection."""
        group = QGroupBox("Party Names")
        layout = QGridLayout(group)
        
        self._party_inputs: list[LabeledTextInput] = []
        
        # 6 party member name inputs in 2 rows of 3
        for i in range(6):
            row = i // 3
            col = i % 3
            
            # Get saved party name if available
            saved_names = getattr(self._profile_manager, 'party_names', [])
            default_name = saved_names[i] if i < len(saved_names) else ""
            
            input_widget = LabeledTextInput(
                f"P{i+1}:", 
                default=default_name,
                min_width=25,
                placeholder=f"Name {i+1}"
            )
            input_widget.enter_pressed.connect(self._on_party_names_changed)
            input_widget.text_changed.connect(lambda _: self._on_party_names_changed())
            
            layout.addWidget(input_widget, row, col)
            self._party_inputs.append(input_widget)
        
        return group
    
    def _on_party_names_changed(self) -> None:
        """Handle party name changes."""
        names = self.get_party_names()
        self._save_party_names()
        self.party_names_changed.emit(names)
    
    def get_party_names(self) -> list[str]:
        """Get list of party member names."""
        return [inp.text().strip() for inp in self._party_inputs]
    
    def _save_party_names(self) -> None:
        """Save party names to profile manager."""
        names = self.get_party_names()
        self._profile_manager.party_names = names
        self._profile_manager.save()
    
    def _create_action_buttons(self) -> QHBoxLayout:
        """Create action buttons."""
        layout = QHBoxLayout()
        
        self._test_btn = QPushButton("TEST")
        self._test_btn.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #1976D2;
            }
        """)
        self._test_btn.clicked.connect(self._on_test_clicked)
        layout.addWidget(self._test_btn)
        
        self._autodetect_btn = QPushButton("AutoDetect")
        self._autodetect_btn.setStyleSheet("""
            QPushButton {
                background-color: #FF9800;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #F57C00;
            }
        """)
        self._autodetect_btn.clicked.connect(self._on_autodetect_clicked)
        layout.addWidget(self._autodetect_btn)
        
        self._work_btn = QPushButton("WORK")
        self._work_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
        """)
        self._work_btn.clicked.connect(self._on_work_clicked)
        layout.addWidget(self._work_btn)
        
        return layout
    
    def _setup_shortcuts(self) -> None:
        """Set up keyboard shortcuts."""
        # Ctrl+R to reset position
        reset_shortcut = QShortcut(QKeySequence("Ctrl+R"), self)
        reset_shortcut.activated.connect(self._reset_position)
    
    def _reset_position(self) -> None:
        """Reset window to center of screen."""
        screen = QApplication.primaryScreen()
        if screen:
            geometry = screen.geometry()
            x = (geometry.width() - self.width()) // 2
            y = (geometry.height() - self.height()) // 2
            self.move(x, y)
            self._save_geometry()
    
    def _toggle_always_on_top(self) -> None:
        """Toggle always on top."""
        self._profile_manager.always_on_top = self._ontop_btn.isChecked()
        self._ontop_btn.setText("OnTop: ON" if self._profile_manager.always_on_top else "OnTop: OFF")
        
        # Update window flags
        flags = Qt.WindowType.FramelessWindowHint
        if self._profile_manager.always_on_top:
            flags |= Qt.WindowType.WindowStaysOnTopHint
        
        self.setWindowFlags(flags)
        self.show()
        
        self._profile_manager.save()
    
    def _on_profile_selected(self, profile_id: int) -> None:
        """Handle profile selection."""
        self._save_current_to_profile()
        self._profile_manager.set_active_profile(profile_id)
        self._load_from_profile()
        self._update_profile_buttons()
        self._profile_manager.save()
        self.profile_changed.emit(profile_id)
        self._emit_changes()
    
    def _on_profile_name_changed(self, profile_id: int, name: str) -> None:
        """Handle profile name change."""
        self._profile_manager.update_profile(profile_id, name=name)
        self._profile_manager.save()
    
    def _update_profile_buttons(self) -> None:
        """Update profile button states."""
        active_id = self._profile_manager.active_profile_id
        for pid, btn in self._profile_buttons.items():
            btn.set_active(pid == active_id)
    
    def _load_from_profile(self) -> None:
        """Load values from active profile."""
        profile = self._profile_manager.get_active_profile()
        
        self._tl_x.set_value(profile.top_left_x)
        self._tl_y.set_value(profile.top_left_y)
        self._br_x.set_value(profile.bottom_right_x)
        self._br_y.set_value(profile.bottom_right_y)
        self._line_height.set_value(profile.line_height)
        self._shift_top.set_value(profile.shift_top)
        self._rows.set_value(profile.rows)
    
    def _save_current_to_profile(self) -> None:
        """Save current values to active profile."""
        profile_id = self._profile_manager.active_profile_id
        self._profile_manager.update_profile(
            profile_id,
            top_left_x=self._tl_x.value(),
            top_left_y=self._tl_y.value(),
            bottom_right_x=self._br_x.value(),
            bottom_right_y=self._br_y.value(),
            line_height=self._line_height.value(),
            shift_top=self._shift_top.value(),
            rows=self._rows.value()
        )
        
        # Save general settings
        self._profile_manager.target_fps = self._fps_input.value()
        self._profile_manager.similarity_threshold = self._similarity.value()
    
    def _save_and_emit(self) -> None:
        """Save current values and emit changes."""
        self._save_current_to_profile()
        self._profile_manager.save()
        self._emit_changes()
    
    def _emit_changes(self) -> None:
        """Emit change signals."""
        self.roi_changed.emit(
            self._tl_x.value(),
            self._tl_y.value(),
            self._br_x.value(),
            self._br_y.value()
        )
        self.params_changed.emit(
            self._line_height.value(),
            self._shift_top.value(),
            self._rows.value()
        )
        self.settings_changed.emit()
    
    def _on_test_clicked(self) -> None:
        """Handle TEST button click."""
        self._save_and_emit()
        self.test_clicked.emit()
    
    def _on_autodetect_clicked(self) -> None:
        """Handle AutoDetect button click."""
        self._save_and_emit()
        self.autodetect_clicked.emit()
    
    def _on_work_clicked(self) -> None:
        """Handle WORK button click."""
        self._is_working = not self._is_working
        
        if self._is_working:
            self._work_btn.setText("STOP")
            self._work_btn.setStyleSheet("""
                QPushButton {
                    background-color: #f44336;
                    font-weight: bold;
                }
                QPushButton:hover {
                    background-color: #d32f2f;
                }
            """)
            self._save_and_emit()
        else:
            self._work_btn.setText("WORK")
            self._work_btn.setStyleSheet("""
                QPushButton {
                    background-color: #4CAF50;
                    font-weight: bold;
                }
                QPushButton:hover {
                    background-color: #45a049;
                }
            """)
        
        self.work_clicked.emit(self._is_working)
    
    def stop_work(self) -> None:
        """Stop work mode externally."""
        if self._is_working:
            self._on_work_clicked()
    
    def set_line_params(self, line_height: float, shift_top: float, rows: int) -> None:
        """Set line parameters from autodetect."""
        self._line_height.set_value(line_height)
        self._shift_top.set_value(shift_top)
        self._rows.set_value(rows)
        self._save_and_emit()
    
    def _save_geometry(self) -> None:
        """Save window geometry."""
        pos = self.pos()
        size = self.size()
        self._profile_manager.window_x = pos.x()
        self._profile_manager.window_y = pos.y()
        self._profile_manager.window_width = size.width()
        self._profile_manager.window_height = size.height()
        self._profile_manager.save()
    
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
            self._save_geometry()
    
    def closeEvent(self, event) -> None:
        """Handle window close."""
        self._save_current_to_profile()
        self._save_geometry()
        self._profile_manager.save()
        super().closeEvent(event)
