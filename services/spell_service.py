"""Spell service - coordinates spell detection, tracking, and display."""

from pathlib import Path
from typing import Optional, Callable

from PyQt6.QtCore import QObject, pyqtSignal

from services.spell_parser import SpellParser, SpellData
from services.spell_matcher import SpellMatcher, MatchResult
from services.spell_tracker import SpellTracker, SpellCategory, ActiveSpell
from services.audio_service import AudioService


class SpellService(QObject):
    """
    Coordinates spell detection, tracking, audio, and UI updates.
    
    Single Responsibility: Orchestrate spell detection workflow.
    Dependency Injection: Receives all dependencies through constructor.
    
    Workflow:
    1. OCR text received -> SpellMatcher finds matching spell
    2. Match found -> SpellTracker creates ActiveSpell with cooldown
    3. SpellTracker signals -> AudioService plays sounds, UI updates
    """
    
    # Signals for UI updates
    spell_triggered = pyqtSignal(object)  # ActiveSpell
    spell_updated = pyqtSignal(object)    # ActiveSpell
    spell_expired = pyqtSignal(object)    # ActiveSpell
    spell_removed = pyqtSignal(object)    # ActiveSpell
    all_reset = pyqtSignal()
    
    def __init__(
        self,
        icons_folder: Path,
        party_audio_folder: Path,
        spells_file: Path,
        party_names: list[str] = None,
        match_threshold: float = 0.80
    ) -> None:
        """
        Initialize the spell service.
        
        Args:
            icons_folder: Path to Icons folder
            party_audio_folder: Path to PartyAudio folder
            spells_file: Path to Spells list.txt
            party_names: Initial list of party member names
            match_threshold: Minimum match confidence (0.0 to 1.0)
        """
        super().__init__()
        
        self._icons_folder = icons_folder
        self._party_audio_folder = party_audio_folder
        
        # Parse spell list
        self._parser = SpellParser(spells_file, icons_folder)
        self._spells = self._parser.parse()
        print(f"Loaded {len(self._spells)} spells ({len(self._parser.interrupts)} interrupts)")
        
        # Initialize matcher
        self._matcher = SpellMatcher(
            spells=self._spells,
            match_threshold=match_threshold,
            party_names=party_names or []
        )
        
        # Initialize tracker
        self._tracker = SpellTracker()
        self._connect_tracker_signals()
        
        # Initialize audio service
        self._audio = AudioService(icons_folder, party_audio_folder)
    
    def _connect_tracker_signals(self) -> None:
        """Connect tracker signals to service signals."""
        self._tracker.spell_triggered.connect(self._on_spell_triggered)
        self._tracker.spell_updated.connect(self._on_spell_updated)
        self._tracker.spell_expired.connect(self._on_spell_expired)
        self._tracker.spell_removed.connect(self._on_spell_removed)
        self._tracker.all_reset.connect(self._on_all_reset)
    
    def process_ocr_text(self, text: str) -> Optional[MatchResult]:
        """
        Process OCR text and trigger spell if matched.
        
        Args:
            text: OCR output text
            
        Returns:
            MatchResult if a spell was matched, None otherwise
        """
        if not text or not text.strip():
            return None
        
        # Try to match spell
        match = self._matcher.match(text)
        
        if match:
            # Trigger the spell
            self._tracker.trigger_spell(match)
            return match
        
        return None
    
    def process_ocr_results(self, texts: list[str]) -> list[MatchResult]:
        """
        Process multiple OCR texts.
        
        Args:
            texts: List of OCR output texts
            
        Returns:
            List of matched MatchResults
        """
        results = []
        for text in texts:
            match = self.process_ocr_text(text)
            if match:
                results.append(match)
        return results
    
    def _on_spell_triggered(self, active: ActiveSpell) -> None:
        """Handle spell triggered event."""
        # Play appropriate audio based on trigger count
        is_party = active.category == SpellCategory.PARTY_CD
        
        print(f"[DEBUG] Spell triggered: {active.spell.name}, count={active.trigger_count}, trigger={active.spell.trigger_audio}, retrigger={active.spell.retrigger_audio}")
        
        if active.trigger_count == 1:
            # First trigger: play trigger_audio
            if active.spell.trigger_audio:
                print(f"[DEBUG] Playing trigger audio: {active.spell.trigger_audio}")
                self._audio.play(active.spell.trigger_audio, is_party=is_party)
        else:
            # Subsequent trigger: play retrigger_audio if available, otherwise trigger_audio
            audio_to_play = active.spell.retrigger_audio or active.spell.trigger_audio
            if audio_to_play:
                print(f"[DEBUG] Playing retrigger audio: {audio_to_play}")
                self._audio.play(audio_to_play, is_party=is_party)
        
        # Emit signal for UI
        self.spell_triggered.emit(active)
    
    def _on_spell_updated(self, active: ActiveSpell) -> None:
        """Handle spell updated event."""
        self.spell_updated.emit(active)
    
    def _on_spell_expired(self, active: ActiveSpell) -> None:
        """Handle spell expired event."""
        # Play expire audio if available (skip if None or empty)
        is_party = active.category == SpellCategory.PARTY_CD
        if active.spell.expire_audio:
            self._audio.play(active.spell.expire_audio, is_party=is_party)
        
        # Emit signal for UI
        self.spell_expired.emit(active)
    
    def _on_spell_removed(self, active: ActiveSpell) -> None:
        """Handle spell removed event."""
        self.spell_removed.emit(active)
    
    def _on_all_reset(self) -> None:
        """Handle all reset event."""
        self.all_reset.emit()
    
    def reset_all(self) -> None:
        """Reset all tracked spells."""
        self._tracker.reset_all()
    
    def update_party_names(self, names: list[str]) -> None:
        """
        Update party member names.
        
        Args:
            names: List of party member names
        """
        self._matcher.update_party_names(names)
    
    @property
    def muted(self) -> bool:
        """Get audio mute state."""
        return self._audio.muted
    
    @muted.setter
    def muted(self, value: bool) -> None:
        """Set audio mute state."""
        self._audio.muted = value
    
    def toggle_mute(self) -> bool:
        """Toggle audio mute and return new state."""
        return self._audio.toggle_mute()
    
    def get_active_spells(self, category: Optional[SpellCategory] = None) -> list[ActiveSpell]:
        """Get active spells, optionally filtered by category."""
        return self._tracker.get_active_spells(category)
    
    def cleanup(self) -> None:
        """Clean up resources."""
        self._tracker.cleanup()
        self._audio.cleanup()
