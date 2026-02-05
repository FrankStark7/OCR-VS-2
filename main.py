"""
OCR Combat Log Tracker
======================

A PyQt6 application for live screen capture of ROI areas,
line detection, slicing, and OCR for combat log tracking.

Usage:
    python main.py

Requirements:
    - Python 3.10+
    - PyQt6
    - pytesseract
    - Tesseract OCR installed
    - See requirements.txt for full dependencies
"""

import sys
from PyQt6.QtWidgets import QApplication

from app.controller import ApplicationController


def main() -> int:
    """Main entry point."""
    # Create Qt application
    app = QApplication(sys.argv)
    app.setApplicationName("OCR Combat Log Tracker")
    app.setStyle("Fusion")  # Consistent cross-platform look
    
    # Apply dark theme
    app.setStyleSheet("""
        QToolTip {
            background-color: #2d2d2d;
            color: white;
            border: 1px solid #555;
        }
    """)
    
    # Create and run controller
    controller = ApplicationController()
    controller.run()
    
    # Run event loop
    exit_code = app.exec()
    
    # Cleanup
    controller.cleanup()
    
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
