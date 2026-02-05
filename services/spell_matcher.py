"""Spell matcher service - matches OCR text to spell names with fuzzy matching."""

from dataclasses import dataclass
from typing import Optional
from difflib import SequenceMatcher

from services.spell_parser import SpellData


@dataclass
class MatchResult:
    """
    Result of a spell match attempt.
    
    Attributes:
        spell: The matched spell data
        ocr_text: The original OCR text that was matched
        confidence: Match confidence (0.0 to 1.0)
        contains_party_name: Whether the OCR text contained a party member name
        party_name: The party member name found (if any)
    """
    spell: SpellData
    ocr_text: str
    confidence: float
    contains_party_name: bool = False
    party_name: Optional[str] = None


class SpellMatcher:
    """
    Matches OCR output text to spell names.
    
    Single Responsibility: Match OCR text to spells using fuzzy matching.
    
    Uses SequenceMatcher for similarity comparison with configurable threshold.
    Case-insensitive matching.
    """
    
    def __init__(
        self,
        spells: list[SpellData],
        match_threshold: float = 0.80,
        party_names: list[str] = None
    ) -> None:
        """
        Initialize the spell matcher.
        
        Args:
            spells: List of spell data to match against
            match_threshold: Minimum similarity ratio for a match (0.0 to 1.0)
            party_names: List of party member names to check for
        """
        self._spells = spells
        self._match_threshold = match_threshold
        self._party_names = [n.lower().strip() for n in (party_names or []) if n.strip()]
        print(f"[DEBUG] SpellMatcher initialized with party names: {self._party_names}")
        
        # Pre-compute lowercase spell names for faster matching
        self._spell_names_lower = [(s, s.name.lower()) for s in spells]
    
    def update_party_names(self, party_names: list[str]) -> None:
        """
        Update the party member names list.
        
        Args:
            party_names: New list of party member names
        """
        self._party_names = [n.lower().strip() for n in party_names if n.strip()]
        print(f"[DEBUG] Party names updated: {self._party_names}")
    
    def match(self, ocr_text: str) -> Optional[MatchResult]:
        """
        Match OCR text to a spell.
        
        Args:
            ocr_text: The text from OCR to match
            
        Returns:
            MatchResult if a match is found, None otherwise
        """
        if not ocr_text or not ocr_text.strip():
            return None
        
        text_lower = ocr_text.lower().strip()
        
        # Skip "You*" patterns (for future audio-only actions)
        if text_lower.startswith("you"):
            return None
        
        # Check for party member names in the text (with aggressive fuzzy matching for OCR errors)
        party_name_found = None
        best_party_match_score = 0.0
        
        for party_name in self._party_names:
            if not party_name:
                continue
            
            # Exact substring match first - highest priority
            if party_name in text_lower:
                party_name_found = party_name
                print(f"[DEBUG] Found party name '{party_name}' (exact) in '{text_lower}'")
                break
            
            # Fuzzy match - try to find party name even with heavy OCR errors
            # Check each word and word fragment
            words = text_lower.split()
            for word in words:
                # Remove common suffixes/prefixes
                clean_word = word.split('-')[0].rstrip("'s").strip('!.,;:')
                
                # Try different similarity thresholds with different strategies
                if len(clean_word) >= 3 and len(party_name) >= 3:
                    # Standard fuzzy match - lowered threshold for party names
                    similarity = SequenceMatcher(None, party_name, clean_word).ratio()
                    
                    # Very aggressive: 60% match is enough for party names
                    if similarity >= 0.60 and similarity > best_party_match_score:
                        best_party_match_score = similarity
                        party_name_found = party_name
                        print(f"[DEBUG] Fuzzy matched party name '{party_name}' to '{clean_word}' ({similarity:.0%})")
                    
                    # Also try matching against longer substrings in the word
                    # (handles cases where OCR completely mangles the name)
                    if len(clean_word) > len(party_name):
                        for i in range(len(clean_word) - len(party_name) + 1):
                            substring = clean_word[i:i+len(party_name)]
                            sub_similarity = SequenceMatcher(None, party_name, substring).ratio()
                            if sub_similarity >= 0.65 and sub_similarity > best_party_match_score:
                                best_party_match_score = sub_similarity
                                party_name_found = party_name
                                print(f"[DEBUG] Substring matched party name '{party_name}' in '{clean_word}' ({sub_similarity:.0%})")
            
            if party_name_found:
                break
        
        if not party_name_found and self._party_names:
            print(f"[DEBUG] No party match. Names: {self._party_names}, Text: '{text_lower}'")
        
        # Find best matching spell
        best_match: Optional[SpellData] = None
        best_confidence = 0.0
        best_spell_length = 0
        
        for spell, spell_name_lower in self._spell_names_lower:
            # Check if spell name appears in OCR text
            if spell_name_lower in text_lower:
                # Direct substring match - high confidence
                confidence = 0.95
                # Prefer longer spell names (more specific matches)
                if confidence > best_confidence or (confidence == best_confidence and len(spell_name_lower) > best_spell_length):
                    best_confidence = confidence
                    best_match = spell
                    best_spell_length = len(spell_name_lower)
            else:
                # Word-based check: all significant words in spell name must be in OCR text
                spell_words = [w for w in spell_name_lower.split() if len(w) > 2]
                
                if spell_words and len(spell_words) > 1:
                    # For multi-word spells, require ALL words to be present (exact match or substring)
                    # This prevents "Psychic Scream" from matching "Psychic Shroud"
                    words_found = 0
                    for spell_word in spell_words:
                        # Require exact word match (word in text, not fuzzy)
                        if spell_word in text_lower:
                            words_found += 1
                    
                    word_match_ratio = words_found / len(spell_words)
                    
                    print(f"[DEBUG] Word check for '{spell.name}' in '{ocr_text}': {words_found}/{len(spell_words)} words ({word_match_ratio:.0%})")
                    
                    # For multi-word spells, require ALL words (no fuzzy)
                    if word_match_ratio < 1.0:
                        continue
                
                # Fuzzy match using SequenceMatcher
                # Extract a portion of text that might contain the spell name
                confidence = self._fuzzy_match(spell_name_lower, text_lower)
                if confidence >= self._match_threshold:
                    # Prefer higher confidence, or longer spell names as tiebreaker
                    if confidence > best_confidence or (confidence == best_confidence and len(spell_name_lower) > best_spell_length):
                        best_confidence = confidence
                        best_match = spell
                        best_spell_length = len(spell_name_lower)
        
        if best_match and best_confidence >= self._match_threshold:
            print(f"[DEBUG] Spell matched: OCR='{ocr_text}' -> Spell='{best_match.name}' ({best_confidence:.0%})")
            return MatchResult(
                spell=best_match,
                ocr_text=ocr_text,
                confidence=best_confidence,
                contains_party_name=party_name_found is not None,
                party_name=party_name_found
            )
        
        print(f"[DEBUG] No spell match: OCR='{ocr_text}' (best: {best_confidence:.0%})")
        return None
    
    def _fuzzy_match(self, spell_name: str, ocr_text: str) -> float:
        """
        Calculate fuzzy match confidence between spell name and OCR text.
        
        Uses a sliding window approach to find the best match within the text.
        
        Args:
            spell_name: The spell name (lowercase)
            ocr_text: The OCR text to search in (lowercase)
            
        Returns:
            Best match confidence (0.0 to 1.0)
        """
        # If text is shorter than spell name, compare directly
        if len(ocr_text) <= len(spell_name) + 5:
            return SequenceMatcher(None, spell_name, ocr_text).ratio()
        
        # Sliding window to find best match
        window_size = len(spell_name) + 10  # Allow some extra characters
        best_ratio = 0.0
        
        for i in range(max(1, len(ocr_text) - window_size + 1)):
            window = ocr_text[i:i + window_size]
            ratio = SequenceMatcher(None, spell_name, window).ratio()
            best_ratio = max(best_ratio, ratio)
            
            # Early exit if we found a very good match
            if best_ratio > 0.95:
                break
        
        return best_ratio
    
    def match_all(self, ocr_texts: list[str]) -> list[MatchResult]:
        """
        Match multiple OCR texts to spells.
        
        Args:
            ocr_texts: List of OCR text strings
            
        Returns:
            List of MatchResults for successful matches
        """
        results = []
        for text in ocr_texts:
            match = self.match(text)
            if match:
                results.append(match)
        return results
    
    @property
    def match_threshold(self) -> float:
        """Get the current match threshold."""
        return self._match_threshold
    
    @match_threshold.setter
    def match_threshold(self, value: float) -> None:
        """Set the match threshold."""
        self._match_threshold = max(0.0, min(1.0, value))
