"""Main work service - orchestrates capture, slice, compare, and OCR."""

from dataclasses import dataclass, field
from typing import Callable, List, Optional
from PIL import Image
import time

from core.screen_capture import MSSScreenCapture, Region
from core.image_processor import OCRPreprocessor
from core.image_comparator import PHashComparator
from core.slicer import ROISlicer, Slice
from core.ocr_engine import TesseractOCR


@dataclass
class OCRResult:
    """Result of OCR on a single line."""
    row_index: int
    text: str
    confidence: float
    image: Image.Image  # Original slice image
    timestamp: float


@dataclass
class WorkCycleResult:
    """Result of a single work cycle."""
    timestamp: float
    total_slices: int
    new_slices: int
    ocr_results: List[OCRResult]
    cycle_time_ms: float


class WorkService:
    """
    Orchestrates the capture-slice-compare-OCR pipeline.
    
    Uses fixed line slicing based on configured row count.
    Uses sliding window algorithm with 2-line verification to detect scrolling.
    Only truly new lines get OCR'd, preventing duplicate triggers.
    """
    
    def __init__(
        self,
        screen_capture: MSSScreenCapture,
        preprocessor: OCRPreprocessor,
        comparator: PHashComparator,
        slicer: ROISlicer,
        ocr_engine: TesseractOCR,
        on_result: Optional[Callable[[WorkCycleResult], None]] = None
    ) -> None:
        """
        Initialize work service with injected dependencies.
        
        Args:
            screen_capture: Screen capture implementation
            preprocessor: Image preprocessor for OCR
            comparator: Image comparator for deduplication
            slicer: ROI slicer
            ocr_engine: OCR engine
            on_result: Callback for results
        """
        self.screen_capture = screen_capture
        self.preprocessor = preprocessor
        self.comparator = comparator
        self.slicer = slicer
        self.ocr_engine = ocr_engine
        self.on_result = on_result
        
        # Sliding window tracking - stores previous capture for comparison
        self._previous_slices: Optional[List[Slice]] = None
        
        self._running = False
        self._target_fps = 20
        self._region: Optional[Region] = None
        self._line_height: float = 15.0
        self._shift_top: float = 0.0
        self._rows = 10
    
    def configure(
        self,
        region: Region,
        line_height: float,
        shift_top: float,
        rows: int,
        target_fps: int = 20,
        similarity_threshold: float = 0.98
    ) -> None:
        """
        Configure work service parameters.
        
        Args:
            region: Screen region to capture
            line_height: Height of each line (float for precision)
            shift_top: Top offset (float for precision)
            rows: Number of rows
            target_fps: Target frames per second
            similarity_threshold: Threshold for image matching
        """
        self._region = region
        self._line_height = line_height
        self._shift_top = shift_top
        self._rows = rows
        self._target_fps = target_fps
        self.comparator.similarity_threshold = similarity_threshold
    
    def _find_match_with_verification(self, current_slices: List[Slice]) -> Optional[int]:
        """
        Find where the last line from previous capture appears in current capture.
        Uses bottom-up search with 2-line verification.
        
        Returns:
            Index in current_slices where match was found, or None if no match
        """
        if not self._previous_slices or len(self._previous_slices) == 0:
            return None
        
        # Get the last line from previous capture (bottom line)
        last_prev_slice = self._previous_slices[-1]
        
        # Search from bottom to top in current capture (most likely to find near bottom)
        for i in range(len(current_slices) - 1, -1, -1):
            # Compare last previous line to current line
            similarity = self.comparator.compare(last_prev_slice.image, current_slices[i].image)
            
            if similarity >= self.comparator.similarity_threshold:
                # Found potential match - verify with 2 lines above
                if self._verify_match_two_lines(i, current_slices):
                    return i
        
        return None
    
    def _verify_match_two_lines(self, match_index: int, current_slices: List[Slice]) -> bool:
        """
        Verify match by checking that 2 lines above also match.
        This confirms we have the correct alignment (3 total lines match).
        
        Args:
            match_index: Index in current_slices where initial match was found
            current_slices: Current capture's slices
            
        Returns:
            True if verification passed (2 lines above also match)
        """
        # Need at least 3 previous slices and match must be at index 2+ to verify 2 above
        if len(self._previous_slices) < 3:
            # Not enough previous lines to verify - accept match without verification
            return True
        
        if match_index < 2:
            # Match is too close to top - can't verify 2 lines above
            return True
        
        # Verify line above (previous[-2] should match current[match_index - 1])
        second_last_prev = self._previous_slices[-2]
        one_above_match = current_slices[match_index - 1]
        similarity_1 = self.comparator.compare(second_last_prev.image, one_above_match.image)
        
        if similarity_1 < self.comparator.similarity_threshold:
            return False
        
        # Verify 2 lines above (previous[-3] should match current[match_index - 2])
        third_last_prev = self._previous_slices[-3]
        two_above_match = current_slices[match_index - 2]
        similarity_2 = self.comparator.compare(third_last_prev.image, two_above_match.image)
        
        return similarity_2 >= self.comparator.similarity_threshold
    
    def run_single_cycle(self) -> Optional[WorkCycleResult]:
        """
        Run a single capture-OCR cycle using sliding window algorithm.
        
        Flow:
        1. Capture ROI screenshot
        2. Slice into fixed number of lines
        3. Find where previous capture's last line appears in current capture (bottom-up)
        4. Verify match with 2 lines above (3 total lines must match)
        5. Only OCR lines that appear AFTER the verified match (new lines)
        6. Store current slices for next comparison
        
        Returns:
            WorkCycleResult or None if not configured
        """
        if self._region is None:
            return None
        
        start_time = time.time()
        
        # Capture ROI
        roi_image = self.screen_capture.capture_roi(self._region)
        
        # Slice into fixed number of lines
        slice_result = self.slicer.slice(
            roi_image,
            self._shift_top,
            self._line_height,
            self._rows
        )
        
        current_slices = slice_result.slices
        ocr_results = []
        new_slice_count = 0
        
        # Determine which lines need OCR
        slices_to_ocr: List[Slice] = []
        
        if self._previous_slices is None:
            # First capture - OCR all lines
            slices_to_ocr = current_slices
        else:
            # Find where previous capture's last line appears in current
            match_index = self._find_match_with_verification(current_slices)
            
            if match_index is None:
                # No match found - screen completely scrolled, OCR all lines
                slices_to_ocr = current_slices
            else:
                # Match found - only OCR lines AFTER the match (new lines at bottom)
                slices_to_ocr = current_slices[match_index + 1:]
        
        # OCR the new lines
        for slice_obj in slices_to_ocr:
            new_slice_count += 1
            
            # Preprocess for OCR
            processed = self.preprocessor.preprocess_for_ocr(slice_obj.image)
            
            # Perform OCR (expensive operation - only for new lines)
            text = self.ocr_engine.recognize(processed)
            
            # Only add to results if there's actual text
            if text and text.strip():
                ocr_results.append(OCRResult(
                    row_index=slice_obj.row_index,
                    text=text,
                    confidence=1.0,
                    image=slice_obj.image,
                    timestamp=time.time()
                ))
        
        # Store current slices for next cycle comparison
        self._previous_slices = current_slices
        
        cycle_time_ms = (time.time() - start_time) * 1000
        
        result = WorkCycleResult(
            timestamp=start_time,
            total_slices=len(slice_result.slices),
            new_slices=new_slice_count,
            ocr_results=ocr_results,
            cycle_time_ms=cycle_time_ms
        )
        
        if self.on_result:
            self.on_result(result)
        
        return result
    
    def reset_tracking(self) -> None:
        """Reset sliding window tracking (clear previous capture)."""
        self._previous_slices = None
    
    @property
    def target_interval_ms(self) -> float:
        """Get target interval between cycles in milliseconds."""
        return 1000.0 / self._target_fps if self._target_fps > 0 else 50.0
