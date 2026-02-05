"""Main application controller - orchestrates all components."""

from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtCore import QTimer
from pathlib import Path
from typing import Optional

from config.settings import DEFAULT_SETTINGS
from config.profiles import ProfileManager

from core.screen_capture import MSSScreenCapture, Region
from core.image_processor import OCRPreprocessor
from core.image_comparator import PHashComparator
from core.slicer import ROISlicer
from core.ocr_engine import TesseractOCR, TesseractConfig
from core.windows_ocr import WindowsOCR
from core.line_detector import LineDetector

from services.work_service import WorkService, WorkCycleResult
from services.spell_service import SpellService
from services.spell_tracker import SpellCategory, ActiveSpell

from ui.main_window import InputROIWindow
from ui.roi_overlay import ROIOverlay
from ui.test_result_window import TestResultWindow
from ui.ocr_output_window import OCROutputWindow
from ui.spell_display_window import SpellDisplayWindow
from ui.control_buttons import ResetSpellsButton, MuteAudioButton


class ApplicationController:
    """
    Main application controller.
    
    Coordinates between UI components and services.
    Uses dependency injection for all major components.
    """
    
    def __init__(self) -> None:
        # Ensure config directory exists
        DEFAULT_SETTINGS.ensure_config_dir()
        
        # Load profiles
        self._profile_manager = ProfileManager.load(DEFAULT_SETTINGS.profiles_file)
        
        # Detect DPI scale from primary screen
        from PyQt6.QtWidgets import QApplication
        app = QApplication.instance()
        if app:
            screen = app.primaryScreen()
            self._dpi_scale = screen.devicePixelRatio() if screen else 1.0
        else:
            self._dpi_scale = 1.0
        print(f"DPI Scale detected: {self._dpi_scale}")
        
        # Initialize core components (dependency injection)
        self._screen_capture = MSSScreenCapture(dpi_scale=self._dpi_scale)
        
        # Downscale to counter high DPI (250% = 2.5x means image is 6.25x larger)
        # Downscale to ~1.0 logical scale for fast OCR
        downscale = 1.0 / self._dpi_scale if self._dpi_scale > 1.0 else 1.0
        self._preprocessor = OCRPreprocessor(
            invert_colors=True,  # Black text on white = faster for Tesseract
            downscale_factor=downscale,
            apply_threshold=False,  # Faster without thresholding
            denoise=False
        )
        print(f"OCR downscale factor: {downscale:.2f} (DPI: {self._dpi_scale})")
        self._comparator = PHashComparator(
            similarity_threshold=self._profile_manager.similarity_threshold
        )
        self._slicer = ROISlicer()
        
        # Try Windows OCR first (faster), fallback to Tesseract
        self._windows_ocr = WindowsOCR(language="en")
        self._use_windows_ocr = self._windows_ocr.is_available
        
        if self._use_windows_ocr:
            self._ocr_engine = self._windows_ocr
            # Windows OCR: balanced preprocessing
            self._preprocessor = OCRPreprocessor(
                invert_colors=True,  # Invert light text on dark bg
                downscale_factor=1.0,  # No downscale
                upscale_factor=2.0,  # 2x upscale
                apply_threshold=True,  # Clean black & white
                denoise=False,
                convert_grayscale=False,
                sharpen=False,  # Skip - causes artifacts
                add_border=True,  # White border helps OCR
                enhance_contrast=False  # Skip - causes artifacts with threshold
            )
            print(f"Using Windows OCR (2x upscale, threshold, border)")
        else:
            self._ocr_engine = TesseractOCR(
                config=TesseractConfig(
                    language=DEFAULT_SETTINGS.ocr.language,
                    psm_mode=DEFAULT_SETTINGS.ocr.psm_mode
                )
            )
            print("Windows OCR not available, using Tesseract (slower)")
            print(self._windows_ocr.get_installation_instructions())
        
        self._line_detector = LineDetector(
            min_line_height=DEFAULT_SETTINGS.line_detection.min_line_height,
            max_line_height=DEFAULT_SETTINGS.line_detection.max_line_height,
            min_consecutive_jumps=DEFAULT_SETTINGS.line_detection.min_consecutive_jumps
        )
        
        # Initialize work service
        self._work_service = WorkService(
            screen_capture=self._screen_capture,
            preprocessor=self._preprocessor,
            comparator=self._comparator,
            slicer=self._slicer,
            ocr_engine=self._ocr_engine,
            on_result=self._on_work_result
        )
        
        # Work timer
        self._work_timer: Optional[QTimer] = None
        
        # Current ROI and params (cached for immediate use)
        self._current_roi: tuple[int, int, int, int] = (0, 0, 100, 100)
        self._current_params: tuple[float, float, int] = (15.0, 0.0, 10)  # line_height, shift_top, rows
        
        # Initialize spell service
        icons_folder = Path(__file__).parent.parent / "Icons"
        party_audio_folder = Path(__file__).parent.parent / "PartyAudio"
        # Prefer project-root Spells list.txt if present, otherwise fallback to Icons folder
        project_root = Path(__file__).parent.parent
        spells_file = project_root / "Spells list.txt"
        if not spells_file.exists():
            spells_file = icons_folder / "Spells list.txt"
        print(f"[DEBUG] Using spells file: {spells_file}")
        
        self._spell_service = SpellService(
            icons_folder=icons_folder,
            party_audio_folder=party_audio_folder,
            spells_file=spells_file,
            party_names=self._profile_manager.party_names,
            match_threshold=0.80
        )
        self._spell_service.muted = self._profile_manager.audio_muted
        
        # Initialize UI components
        self._main_window: Optional[InputROIWindow] = None
        self._roi_overlay: Optional[ROIOverlay] = None
        self._test_window: Optional[TestResultWindow] = None
        self._output_window: Optional[OCROutputWindow] = None
        
        # Spell display windows
        self._enemy_cd_window: Optional[SpellDisplayWindow] = None
        self._interrupts_window: Optional[SpellDisplayWindow] = None
        self._party_cd_window: Optional[SpellDisplayWindow] = None
        
        # Control buttons
        self._reset_button: Optional[ResetSpellsButton] = None
        self._mute_button: Optional[MuteAudioButton] = None
    
    def run(self) -> int:
        """
        Start the application.
        
        Returns:
            Application exit code
        """
        # Check Tesseract availability
        if not self._ocr_engine.is_available:
            self._show_tesseract_warning()
        
        # Create UI
        self._create_ui()
        
        # Connect signals
        self._connect_signals()
        
        # Initialize cached values from profile
        self._sync_from_profile()
        
        # Initial ROI update
        self._update_roi_overlay()
        
        # Show main window
        self._main_window.show()
        self._roi_overlay.show()
        
        # Show spell windows and control buttons
        self._enemy_cd_window.show()
        self._interrupts_window.show()
        self._party_cd_window.show()
        self._reset_button.show()
        self._mute_button.show()
        
        return 0
    
    def _sync_from_profile(self) -> None:
        """Sync cached values from current profile."""
        profile = self._profile_manager.get_active_profile()
        self._current_roi = (
            profile.top_left_x,
            profile.top_left_y,
            profile.bottom_right_x,
            profile.bottom_right_y
        )
        self._current_params = (
            profile.line_height,
            profile.shift_top,
            profile.rows
        )
    
    def _create_ui(self) -> None:
        """Create all UI components."""
        self._main_window = InputROIWindow(self._profile_manager)
        self._roi_overlay = ROIOverlay()
        self._test_window = TestResultWindow()
        self._output_window = OCROutputWindow()
        
        # Create spell display windows
        self._enemy_cd_window = SpellDisplayWindow(
            category=SpellCategory.ENEMY_CD,
            initial_x=self._profile_manager.enemy_cd_x,
            initial_y=self._profile_manager.enemy_cd_y,
            on_position_changed=self._on_spell_window_moved
        )
        
        self._interrupts_window = SpellDisplayWindow(
            category=SpellCategory.INTERRUPT,
            initial_x=self._profile_manager.interrupts_x,
            initial_y=self._profile_manager.interrupts_y,
            on_position_changed=self._on_spell_window_moved
        )
        
        self._party_cd_window = SpellDisplayWindow(
            category=SpellCategory.PARTY_CD,
            initial_x=self._profile_manager.party_cd_x,
            initial_y=self._profile_manager.party_cd_y,
            on_position_changed=self._on_spell_window_moved
        )
        
        # Create control buttons
        self._reset_button = ResetSpellsButton(
            initial_x=self._profile_manager.reset_button_x,
            initial_y=self._profile_manager.reset_button_y,
            on_position_changed=self._on_button_moved
        )
        
        self._mute_button = MuteAudioButton(
            initial_x=self._profile_manager.mute_button_x,
            initial_y=self._profile_manager.mute_button_y,
            on_position_changed=self._on_button_moved,
            initial_muted=self._profile_manager.audio_muted
        )
    
    def _connect_signals(self) -> None:
        """Connect UI signals to handlers."""
        self._main_window.roi_changed.connect(self._on_roi_changed)
        self._main_window.params_changed.connect(self._on_params_changed)
        self._main_window.test_clicked.connect(self._on_test)
        self._main_window.autodetect_clicked.connect(self._on_autodetect)
        self._main_window.work_clicked.connect(self._on_work_toggle)
        self._main_window.settings_changed.connect(self._on_settings_changed)
        self._main_window.party_names_changed.connect(self._on_party_names_changed)
        
        # Control buttons
        self._reset_button.clicked.connect(self._on_reset_spells)
        self._mute_button.toggled.connect(self._on_mute_toggled)
        
        # Spell service signals
        self._spell_service.spell_triggered.connect(self._on_spell_triggered)
        self._spell_service.spell_updated.connect(self._on_spell_updated)
        self._spell_service.spell_expired.connect(self._on_spell_expired)
        self._spell_service.spell_removed.connect(self._on_spell_removed)
        self._spell_service.all_reset.connect(self._on_all_spells_reset)
    
    def _show_tesseract_warning(self) -> None:
        """Show warning about Tesseract not being installed."""
        msg = QMessageBox()
        msg.setIcon(QMessageBox.Icon.Warning)
        msg.setWindowTitle("Tesseract Not Found")
        msg.setText("Tesseract OCR is not installed.")
        msg.setDetailedText(self._ocr_engine.get_installation_instructions())
        msg.exec()
    
    def _update_roi_overlay(self) -> None:
        """Update ROI overlay with current profile values."""
        profile = self._profile_manager.get_active_profile()
        self._roi_overlay.set_roi(
            profile.top_left_x,
            profile.top_left_y,
            profile.bottom_right_x,
            profile.bottom_right_y
        )
        
        # Update cut lines
        cut_lines = self._slicer.get_visual_cut_lines(
            profile.bottom_right_y - profile.top_left_y,
            profile.shift_top,
            profile.line_height,
            profile.rows
        )
        self._roi_overlay.set_cut_lines(cut_lines)
    
    def _on_roi_changed(self, tl_x: int, tl_y: int, br_x: int, br_y: int) -> None:
        """Handle ROI coordinate changes."""
        self._current_roi = (tl_x, tl_y, br_x, br_y)
        self._roi_overlay.set_roi(tl_x, tl_y, br_x, br_y)
        self._update_roi_overlay()
    
    def _on_params_changed(self, line_height: float, shift_top: float, rows: int) -> None:
        """Handle line parameter changes."""
        self._current_params = (line_height, shift_top, rows)
        self._update_roi_overlay()
    
    def _on_settings_changed(self) -> None:
        """Handle settings changes."""
        self._comparator.similarity_threshold = self._profile_manager.similarity_threshold
    
    def _on_test(self) -> None:
        """Handle TEST button - capture, slice, and OCR."""
        # Use cached current values (already updated by signal)
        tl_x, tl_y, br_x, br_y = self._current_roi
        line_height, shift_top, rows = self._current_params
        
        # Scale parameters for DPI (captured image is scaled)
        # Keep as float for precision, slicer will round per-row
        scaled_line_height = line_height * self._dpi_scale
        scaled_shift_top = shift_top * self._dpi_scale
        
        # Debug print
        print(f"TEST: ROI=({tl_x}, {tl_y}) to ({br_x}, {br_y}), "
              f"LineHeight={line_height} (scaled: {scaled_line_height}), "
              f"ShiftTop={shift_top} (scaled: {scaled_shift_top}), Rows={rows}")
        print(f"DPI Scale: {self._dpi_scale}")
        
        # Capture ROI
        region = Region.from_corners(tl_x, tl_y, br_x, br_y)
        
        roi_image = self._screen_capture.capture_roi(region)
        print(f"Captured image size: {roi_image.width}x{roi_image.height}")
        
        # Slice (using scaled parameters)
        slice_result = self._slicer.slice(
            roi_image,
            scaled_shift_top,
            scaled_line_height,
            rows
        )
        
        # OCR each slice
        results = []
        for slice_obj in slice_result.slices:
            # Preprocess
            processed = self._preprocessor.preprocess_for_ocr(slice_obj.image)
            
            # Debug: print image info
            print(f"Row {slice_obj.row_index}: image mode={processed.mode}, size={processed.size}")
            
            # OCR
            text = self._ocr_engine.recognize(processed)
            print(f"Row {slice_obj.row_index} OCR result: '{text}'")
            
            results.append((processed, text, slice_obj.row_index))
        
        # Display results
        self._test_window.display_results(results)
        self._test_window.show()
        self._test_window.raise_()
    
    def _on_autodetect(self) -> None:
        """Handle AutoDetect button - detect line parameters."""
        # Use cached current values
        tl_x, tl_y, br_x, br_y = self._current_roi
        
        # Debug print
        print(f"AutoDetect: ROI=({tl_x}, {tl_y}) to ({br_x}, {br_y}), DPI scale: {self._dpi_scale}")
        
        # Capture ROI
        region = Region.from_corners(tl_x, tl_y, br_x, br_y)
        
        roi_image = self._screen_capture.capture_roi(region)
        print(f"Captured image size: {roi_image.width}x{roi_image.height}")
        
        # Detect lines (operates on scaled image)
        result = self._line_detector.detect(roi_image)
        
        if result.success:
            # Scale detected values back to logical pixels for UI (keep as float for precision)
            logical_line_height = result.line_height / self._dpi_scale
            logical_shift_top = result.shift_top / self._dpi_scale
            
            # Ensure minimum values
            logical_line_height = max(1.0, logical_line_height)
            
            print(f"Detected (physical): height={result.line_height}, shift={result.shift_top}")
            print(f"Converted (logical): height={logical_line_height}, shift={logical_shift_top}")
            
            # Update parameters in UI (logical pixels)
            self._main_window.set_line_params(
                logical_line_height,
                logical_shift_top,
                result.rows
            )
            
            # Show success message
            msg = QMessageBox()
            msg.setIcon(QMessageBox.Icon.Information)
            msg.setWindowTitle("AutoDetect Success")
            msg.setText(f"Detected parameters:\n"
                       f"Line Height: {logical_line_height:.2f}\n"
                       f"Shift Top: {logical_shift_top:.1f}\n"
                       f"Rows: {result.rows}")
            msg.exec()
        else:
            # Show failure message
            msg = QMessageBox()
            msg.setIcon(QMessageBox.Icon.Warning)
            msg.setWindowTitle("AutoDetect Failed")
            msg.setText(result.message)
            msg.setDetailedText(f"Found {len(result.uniform_lines)} uniform lines")
            msg.exec()
    
    def _on_work_toggle(self, start: bool) -> None:
        """Handle WORK button toggle."""
        if start:
            self._start_work()
        else:
            self._stop_work()
    
    def _start_work(self) -> None:
        """Start continuous work mode."""
        profile = self._profile_manager.get_active_profile()
        
        # Configure work service
        region = Region.from_corners(
            profile.top_left_x,
            profile.top_left_y,
            profile.bottom_right_x,
            profile.bottom_right_y
        )
        
        # Scale line parameters for DPI (captured image is scaled)
        scaled_line_height = profile.line_height * self._dpi_scale
        scaled_shift_top = profile.shift_top * self._dpi_scale
        
        self._work_service.configure(
            region=region,
            line_height=scaled_line_height,
            shift_top=scaled_shift_top,
            rows=profile.rows,
            target_fps=self._profile_manager.target_fps,
            similarity_threshold=self._profile_manager.similarity_threshold
        )
        
        # Reset tracker for fresh start
        self._work_service.reset_tracking()
        
        # Show output window
        self._output_window.show()
        self._output_window.raise_()
        
        # Hide cut lines during WORK mode
        self._roi_overlay.set_lines_visible(False)
        
        # Start timer
        interval_ms = int(self._work_service.target_interval_ms)
        self._work_timer = QTimer()
        self._work_timer.timeout.connect(self._work_cycle)
        self._work_timer.start(interval_ms)
    
    def _stop_work(self) -> None:
        """Stop continuous work mode."""
        if self._work_timer:
            self._work_timer.stop()
            self._work_timer = None
        
        # Restore cut lines visibility
        self._roi_overlay.set_lines_visible(True)
    
    def _work_cycle(self) -> None:
        """Execute a single work cycle."""
        self._work_service.run_single_cycle()
    
    def _on_work_result(self, result: WorkCycleResult) -> None:
        """Handle work cycle result."""
        if result.ocr_results:
            self._output_window.add_results(result.ocr_results, result.cycle_time_ms)
            
            # Process OCR results for spell matching
            for ocr_result in result.ocr_results:
                if ocr_result.text.strip():
                    self._spell_service.process_ocr_text(ocr_result.text)
    
    def _on_spell_triggered(self, active: ActiveSpell) -> None:
        """Handle spell triggered - add to appropriate window."""
        window = self._get_spell_window(active.category)
        if window:
            window.add_spell(active)
    
    def _on_spell_updated(self, active: ActiveSpell) -> None:
        """Handle spell updated - update display."""
        window = self._get_spell_window(active.category)
        if window:
            window.update_spell(active)
    
    def _on_spell_expired(self, active: ActiveSpell) -> None:
        """Handle spell expired - update to semi-transparent."""
        window = self._get_spell_window(active.category)
        if window:
            window.update_spell(active)
    
    def _on_spell_removed(self, active: ActiveSpell) -> None:
        """Handle spell removed - remove from window."""
        window = self._get_spell_window(active.category)
        if window:
            window.remove_spell(active)
    
    def _on_all_spells_reset(self) -> None:
        """Handle all spells reset - clear all windows."""
        self._enemy_cd_window.clear_all()
        self._interrupts_window.clear_all()
        self._party_cd_window.clear_all()
    
    def _get_spell_window(self, category: SpellCategory) -> Optional[SpellDisplayWindow]:
        """Get the spell window for a category."""
        if category == SpellCategory.ENEMY_CD:
            return self._enemy_cd_window
        elif category == SpellCategory.INTERRUPT:
            return self._interrupts_window
        elif category == SpellCategory.PARTY_CD:
            return self._party_cd_window
        return None
    
    def _on_reset_spells(self) -> None:
        """Handle reset spells button click."""
        self._spell_service.reset_all()
    
    def _on_mute_toggled(self, muted: bool) -> None:
        """Handle mute toggle."""
        self._spell_service.muted = muted
        self._profile_manager.audio_muted = muted
        self._profile_manager.save()
    
    def _on_party_names_changed(self, names: list) -> None:
        """Handle party names changed."""
        self._spell_service.update_party_names(names)
    
    def _on_spell_window_moved(self, category: SpellCategory, x: int, y: int) -> None:
        """Handle spell window moved - save position."""
        if category == SpellCategory.ENEMY_CD:
            self._profile_manager.enemy_cd_x = x
            self._profile_manager.enemy_cd_y = y
        elif category == SpellCategory.INTERRUPT:
            self._profile_manager.interrupts_x = x
            self._profile_manager.interrupts_y = y
        elif category == SpellCategory.PARTY_CD:
            self._profile_manager.party_cd_x = x
            self._profile_manager.party_cd_y = y
        self._profile_manager.save()
    
    def _on_button_moved(self, button_name: str, x: int, y: int) -> None:
        """Handle control button moved - save position."""
        if button_name == "Reset Spells":
            self._profile_manager.reset_button_x = x
            self._profile_manager.reset_button_y = y
        elif button_name == "Mute Audio":
            self._profile_manager.mute_button_x = x
            self._profile_manager.mute_button_y = y
        self._profile_manager.save()
    
    def cleanup(self) -> None:
        """Clean up resources."""
        self._stop_work()
        self._screen_capture.close()
        self._spell_service.cleanup()
        self._profile_manager.save()
