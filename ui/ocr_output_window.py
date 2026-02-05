"""OCR output window - displays live OCR results during WORK mode."""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QTextEdit, QLabel, 
    QHBoxLayout, QPushButton, QSpinBox
)
from PyQt6.QtCore import Qt
from typing import List
from services.work_service import OCRResult


class OCROutputWindow(QWidget):
    """
    Window to display live OCR results during WORK mode.
    
    Shows rolling log of recognized text with timestamps.
    """
    
    def __init__(self) -> None:
        super().__init__()
        self._setup_ui()
        self._max_lines = 500
    
    def _setup_ui(self) -> None:
        """Set up the window UI."""
        self.setWindowTitle("OCR Output")
        self.setWindowFlags(self.windowFlags() | Qt.WindowType.WindowStaysOnTopHint)
        self.setMinimumSize(400, 300)
        self.resize(600, 500)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        
        # Stats bar
        stats_layout = QHBoxLayout()
        
        self._fps_label = QLabel("FPS: 0")
        stats_layout.addWidget(self._fps_label)
        
        self._cycle_time_label = QLabel("Cycle: 0ms")
        stats_layout.addWidget(self._cycle_time_label)
        
        self._new_lines_label = QLabel("New: 0")
        stats_layout.addWidget(self._new_lines_label)
        
        stats_layout.addStretch()
        
        # Clear button
        clear_btn = QPushButton("Clear")
        clear_btn.clicked.connect(self._clear_output)
        stats_layout.addWidget(clear_btn)
        
        layout.addLayout(stats_layout)
        
        # Output text area
        self._output = QTextEdit()
        self._output.setReadOnly(True)
        self._output.setStyleSheet("""
            QTextEdit {
                background-color: #1e1e1e;
                color: #00ff00;
                font-family: Consolas, monospace;
                font-size: 11pt;
            }
        """)
        layout.addWidget(self._output)
        
        # Line counter
        self._line_count = 0
        self._line_count_label = QLabel("Lines: 0")
        layout.addWidget(self._line_count_label)
    
    def add_results(self, results: List[OCRResult], cycle_time_ms: float) -> None:
        """
        Add OCR results to output.
        
        Args:
            results: List of OCR results
            cycle_time_ms: Time taken for the cycle
        """
        for result in results:
            if result.text.strip():
                self._output.append(f"[{result.row_index + 1}] {result.text}")
                self._line_count += 1
        
        # Update stats
        fps = 1000.0 / cycle_time_ms if cycle_time_ms > 0 else 0
        self._fps_label.setText(f"FPS: {fps:.1f}")
        self._cycle_time_label.setText(f"Cycle: {cycle_time_ms:.1f}ms")
        self._new_lines_label.setText(f"New: {len(results)}")
        self._line_count_label.setText(f"Lines: {self._line_count}")
        
        # Trim old lines if too many
        if self._line_count > self._max_lines:
            self._trim_output()
        
        # Auto-scroll to bottom
        scrollbar = self._output.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())
    
    def _trim_output(self) -> None:
        """Remove oldest lines to keep output manageable."""
        text = self._output.toPlainText()
        lines = text.split('\n')
        if len(lines) > self._max_lines:
            kept_lines = lines[-self._max_lines:]
            self._output.setPlainText('\n'.join(kept_lines))
            self._line_count = len(kept_lines)
    
    def _clear_output(self) -> None:
        """Clear the output."""
        self._output.clear()
        self._line_count = 0
        self._line_count_label.setText("Lines: 0")
