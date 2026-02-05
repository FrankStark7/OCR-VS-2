"""Spell tracker - tracks active spell cooldowns with real-time timers."""

from dataclasses import dataclass, field
from typing import Optional, Callable
from enum import Enum
import time

from PyQt6.QtCore import QTimer, QObject, pyqtSignal

from services.spell_parser import SpellData
from services.spell_matcher import MatchResult


class SpellCategory(Enum):
    """Categories for spell display windows."""
    ENEMY_CD = "EnemyCD"
    INTERRUPT = "Interrupts"
    PARTY_CD = "PartyCD"


@dataclass
class ActiveSpell:
    """
    Represents an active spell with cooldown timer.
    
    Attributes:
        spell: The spell data
        category: Which window to display in
        start_time: When the spell was triggered (unix timestamp)
        remaining_seconds: Seconds remaining on cooldown
        is_expired: True when cooldown has finished
        party_name: Party member name if this is a party spell
        trigger_count: Number of times spell has been triggered (for retrigger audio)
    """
    spell: SpellData
    category: SpellCategory
    start_time: float
    remaining_seconds: int
    is_expired: bool = False
    party_name: Optional[str] = None
    trigger_count: int = 0
    
    @property
    def unique_key(self) -> str:
        """Get a unique key for this active spell."""
        if self.party_name:
            return f"{self.spell.name}_{self.party_name}"
        return self.spell.name


class SpellTracker(QObject):
    """
    Tracks active spell cooldowns and emits signals for UI updates.
    
    Single Responsibility: Track spell cooldowns and notify observers.
    
    Signals:
        spell_triggered: Emitted when a new spell is triggered
        spell_updated: Emitted every second with updated remaining time
        spell_expired: Emitted when a spell cooldown finishes
        spell_removed: Emitted when a spell is removed (reset)
    """
    
    spell_triggered = pyqtSignal(object)  # ActiveSpell
    spell_updated = pyqtSignal(object)    # ActiveSpell
    spell_expired = pyqtSignal(object)    # ActiveSpell
    spell_removed = pyqtSignal(object)    # ActiveSpell
    all_reset = pyqtSignal()              # All spells cleared
    
    def __init__(self) -> None:
        super().__init__()
        
        # Active spells by unique key
        self._active_spells: dict[str, ActiveSpell] = {}
        
        # Timer for countdown updates (every second)
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._update_cooldowns)
        self._timer.start(1000)  # 1 second interval
    
    def trigger_spell(self, match_result: MatchResult) -> Optional[ActiveSpell]:
        """
        Trigger a spell from a match result.
        
        Determines the category (EnemyCD, Interrupt, or PartyCD) and
        creates an active spell entry.
        
        Args:
            match_result: The spell match result
            
        Returns:
            The created ActiveSpell or None if already active
        """
        spell = match_result.spell
        
        # Determine category
        if match_result.contains_party_name:
            category = SpellCategory.PARTY_CD
        elif spell.is_interrupt:
            category = SpellCategory.INTERRUPT
        else:
            category = SpellCategory.ENEMY_CD
        
        # Create active spell
        active = ActiveSpell(
            spell=spell,
            category=category,
            start_time=time.time(),
            remaining_seconds=spell.cooldown,
            is_expired=False,
            party_name=match_result.party_name,
            trigger_count=1
        )
        
        key = active.unique_key
        
        # Check if already tracking this spell (refresh it)
        if key in self._active_spells:
            existing = self._active_spells[key]
            
            # Calculate if enough time has elapsed to allow retrigger
            elapsed = time.time() - existing.start_time
            block_duration = min(existing.spell.cooldown * 0.5, 20.0)
            
            # 5-field spells (with retrigger_audio) bypass suppression window
            if spell.retrigger_audio is not None:
                # Bypass suppression: increment trigger count, don't reset cooldown
                existing.trigger_count += 1
                print(f"[DEBUG] Retrigger bypass: {spell.name}, count={existing.trigger_count}, retrigger_audio={spell.retrigger_audio}")
                self.spell_triggered.emit(existing)
                return existing
            elif elapsed < block_duration:
                # Normal spell: suppress retrigger - not enough time has passed
                return None
            
            # Normal spell: allow retrigger - refresh the cooldown
            existing.start_time = time.time()
            existing.remaining_seconds = spell.cooldown
            existing.is_expired = False
            existing.trigger_count = 1  # Reset count on refresh
            self.spell_triggered.emit(existing)
            return existing
        
        # Add new active spell
        self._active_spells[key] = active
        self.spell_triggered.emit(active)
        
        return active
    
    def _update_cooldowns(self) -> None:
        """Update all cooldown timers (called every second)."""
        now = time.time()
        
        for key, active in list(self._active_spells.items()):
            if active.is_expired:
                continue
            
            # Calculate remaining time
            elapsed = now - active.start_time
            remaining = max(0, active.spell.cooldown - int(elapsed))
            
            if remaining != active.remaining_seconds:
                active.remaining_seconds = remaining
                
                if remaining <= 0:
                    active.is_expired = True
                    active.trigger_count = 0  # Reset trigger count on expiration
                    self.spell_expired.emit(active)
                else:
                    self.spell_updated.emit(active)
    
    def reset_all(self) -> None:
        """Reset all tracked spells."""
        for active in list(self._active_spells.values()):
            self.spell_removed.emit(active)
        
        self._active_spells.clear()
        self.all_reset.emit()
    
    def reset_category(self, category: SpellCategory) -> None:
        """
        Reset spells in a specific category.
        
        Args:
            category: The category to reset
        """
        to_remove = [
            key for key, active in self._active_spells.items()
            if active.category == category
        ]
        
        for key in to_remove:
            active = self._active_spells.pop(key)
            self.spell_removed.emit(active)
    
    def get_active_spells(self, category: Optional[SpellCategory] = None) -> list[ActiveSpell]:
        """
        Get all active spells, optionally filtered by category.
        
        Args:
            category: Optional category to filter by
            
        Returns:
            List of active spells
        """
        if category is None:
            return list(self._active_spells.values())
        
        return [
            active for active in self._active_spells.values()
            if active.category == category
        ]
    
    def cleanup(self) -> None:
        """Clean up timer resources."""
        self._timer.stop()
