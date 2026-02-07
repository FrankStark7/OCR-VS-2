# OCR Combat Log Tracker

A PyQt6 application for live screen capture, line slicing, and OCR for combat log tracking.

## Installation

### 1. Install Tesseract OCR

**Download and install Tesseract:**
- Download from: https://github.com/UB-Mannheim/tesseract/wiki
- Get the latest `tesseract-ocr-w64-setup-xxx.exe`
- Run the installer (default path: `C:\Program Files\Tesseract-OCR`)

**Or via Chocolatey:**
```powershell
choco install tesseract
```

### 2. Install Python Dependencies

```powershell
# Create virtual environment (recommended)
python -m venv venv
.\venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt
```

### 3. Run the Application

```powershell
python main.py
```

## Usage

### Main Window (InputROI)

- **OnTop Button**: Toggle always-on-top mode
- **Ctrl+R**: Reset window position to screen center
- **Profile Buttons (1-6)**: Switch between saved configurations
- **Drag**: Click and drag any non-interactive area to move window

### ROI Configuration

1. Set **TopLeft** (X, Y) coordinates for the top-left corner of your capture area
2. Set **BottomRight** (X, Y) coordinates for the bottom-right corner
3. A red rectangle will appear on screen showing the capture area

### Line Parameters

- **LineHeight**: Height of each text line in pixels (10-30 typical)
- **ShiftTop**: Offset from top before first cut line
- **Rows**: Number of lines to capture

### Settings

- **Target FPS**: Capture rate (1-60, default 20)
- **Similarity**: Threshold for image matching (0.0-1.0, default 0.98)

### Buttons

- **TEST**: Capture once, slice, OCR each line, and display results
- **AutoDetect**: Automatically detect line parameters from current ROI
- **WORK**: Start/stop continuous capture and OCR mode

## Project Structure

```
OCR VS 2/
├── main.py                 # Application entry point
├── requirements.txt        # Python dependencies
├── README.md              # This file
│
├── config/                # Configuration module
│   ├── __init__.py
│   ├── settings.py        # Application settings
│   └── profiles.py        # Profile management
│
├── core/                  # Core processing module
│   ├── __init__.py
│   ├── screen_capture.py  # Screen capture (mss)
│   ├── image_processor.py # Image preprocessing
│   ├── image_comparator.py # pHash comparison
│   ├── line_detector.py   # Auto-detect algorithm
│   ├── slicer.py          # ROI slicing
│   └── ocr_engine.py      # Tesseract wrapper
│
├── services/              # Business logic services
│   ├── __init__.py
│   ├── combat_log_tracker.py # Line movement tracking
│   └── work_service.py    # Main work orchestration
│
├── ui/                    # UI components
│   ├── __init__.py
│   ├── main_window.py     # Main control window
│   ├── roi_overlay.py     # Screen overlay
│   ├── test_result_window.py # Test results display
│   ├── ocr_output_window.py  # Live OCR output
│   ├── profile_button.py  # Profile selection widget
│   └── input_widgets.py   # Custom input widgets
│
└── app/                   # Application controller
    ├── __init__.py
    └── controller.py      # Main orchestration
```

## Architecture

This application follows SOLID principles:

- **Single Responsibility**: Each class has one job
- **Open/Closed**: Extended via dependency injection
- **Liskov Substitution**: Protocols define contracts
- **Interface Segregation**: Small, focused protocols
- **Dependency Inversion**: High-level modules depend on abstractions

### Key Components

1. **Screen Capture** (`MSSScreenCapture`): Fast screen capture using mss
2. **Image Processor** (`OCRPreprocessor`): Prepares images for OCR
3. **Image Comparator** (`PHashComparator`): Detects duplicate lines using perceptual hashing
4. **Slicer** (`ROISlicer`): Cuts ROI into individual line images
5. **OCR Engine** (`TesseractOCR`): Performs text recognition
6. **Combat Log Tracker** (`CombatLogTracker`): Tracks line movement, identifies new lines
7. **Work Service** (`WorkService`): Orchestrates the capture-slice-compare-OCR pipeline

## Configuration

Profiles are stored in: `~/.ocr_vs2/profiles.json`

Each profile saves:
- ROI coordinates (TopLeft, BottomRight)
- Line parameters (LineHeight, ShiftTop, Rows)
- Profile name

## WoW Test Addon

A simple World of Warcraft retail test addon is available under `wow-addon/AuraSpellTest` for checking target auras and spell casts. See the addon README for installation and usage.

## License

MIT License
