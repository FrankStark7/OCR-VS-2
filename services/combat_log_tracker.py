"""Combat log tracker - tracks line movement and identifies new lines."""

from dataclasses import dataclass, field
from typing import List, Optional
from PIL import Image
import imagehash

from core.image_comparator import PHashComparator, HashedSlice
from core.slicer import Slice


@dataclass
class TrackingResult:
    """Result of comparing current snapshot to previous."""
    new_slices: List[Slice]  # Slices that need OCR
    matched_slice_index: int  # Index in new slices where match was found (-1 if no match)
    lines_moved: int  # How many lines the log moved
    all_new: bool  # True if all lines are new (no match found)


@dataclass 
class CombatLogTracker:
    """
    Tracks combat log movement between snapshots.
    
    Compares sliced images to determine which lines are new
    and need to be OCRed.
    """
    
    comparator: PHashComparator
    previous_slices: List[HashedSlice] = field(default_factory=list)
    
    def process_snapshot(self, slices: List[Slice]) -> TrackingResult:
        """
        Process a new snapshot and determine which lines are new.
        
        Args:
            slices: List of Slice objects from current snapshot
            
        Returns:
            TrackingResult indicating which slices need OCR
        """
        # Create hashed slices for current snapshot
        current_hashed = [
            HashedSlice.create(s.image, s.row_index, self.comparator)
            for s in slices
        ]
        
        # First snapshot - all lines are new
        if not self.previous_slices:
            self.previous_slices = current_hashed
            return TrackingResult(
                new_slices=slices,
                matched_slice_index=-1,
                lines_moved=len(slices),
                all_new=True
            )
        
        # Find matching line (compare last previous to current slices)
        last_previous = self.previous_slices[-1]
        match_result = self._find_match(last_previous, current_hashed)
        
        if match_result is None:
            # No match found - all lines are new
            self.previous_slices = current_hashed
            return TrackingResult(
                new_slices=slices,
                matched_slice_index=-1,
                lines_moved=len(slices),
                all_new=True
            )
        
        match_index, verified = match_result
        
        if verified:
            # Match verified - only OCR lines after match
            lines_moved = len(slices) - match_index - 1
            new_slices = slices[match_index + 1:] if match_index < len(slices) - 1 else []
            
            self.previous_slices = current_hashed
            return TrackingResult(
                new_slices=new_slices,
                matched_slice_index=match_index,
                lines_moved=lines_moved,
                all_new=False
            )
        else:
            # Match found but not verified - OCR all for safety
            self.previous_slices = current_hashed
            return TrackingResult(
                new_slices=slices,
                matched_slice_index=match_index,
                lines_moved=len(slices),
                all_new=True
            )
    
    def _find_match(self, target: HashedSlice, 
                    candidates: List[HashedSlice]) -> Optional[tuple[int, bool]]:
        """
        Find matching slice in candidates.
        
        Args:
            target: The slice to find
            candidates: List of candidates to search
            
        Returns:
            Tuple of (index, verified) or None if no match
        """
        # Search from bottom up (most likely to find match near bottom)
        for i in range(len(candidates) - 1, -1, -1):
            similarity = self.comparator.compare_hashes(target.hash, candidates[i].hash)
            
            if similarity >= self.comparator.similarity_threshold:
                # Found potential match - verify with previous line if possible
                verified = self._verify_match(i, candidates)
                return (i, verified)
        
        return None
    
    def _verify_match(self, match_index: int, 
                      candidates: List[HashedSlice]) -> bool:
        """
        Verify match by checking previous line also matches.
        
        Args:
            match_index: Index of matched slice
            candidates: Current snapshot slices
            
        Returns:
            True if verified, False otherwise
        """
        # If match is at top, can't verify
        if match_index == 0:
            return True  # Accept without verification
        
        # If we don't have enough previous slices
        if len(self.previous_slices) < 2:
            return True
        
        # Compare second-to-last previous with slice before match
        second_last = self.previous_slices[-2]
        candidate = candidates[match_index - 1]
        
        similarity = self.comparator.compare_hashes(second_last.hash, candidate.hash)
        return similarity >= self.comparator.similarity_threshold
    
    def reset(self) -> None:
        """Reset tracker state."""
        self.previous_slices.clear()
