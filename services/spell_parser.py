"""Spell list parser - reads and parses the spell configuration file."""

from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass
class SpellData:
    """
    Data class representing a single spell configuration.
    
    Attributes:
        name: The spell name to match against OCR output
        cooldown: Cooldown duration in seconds
        trigger_audio: Audio file to play when spell is triggered
        expire_audio: Audio file to play when cooldown expires (optional)
        retrigger_audio: Audio file to play on subsequent triggers (optional, 5-field format only)
        is_interrupt: Whether this spell is an interrupt
        icon_path: Path to the spell icon image
    """
    name: str
    cooldown: int
    trigger_audio: Optional[str]
    expire_audio: Optional[str]
    is_interrupt: bool
    retrigger_audio: Optional[str] = None
    icon_path: Optional[Path] = None


class SpellParser:
    """
    Parses the spell list configuration file.
    
    Single Responsibility: Parse spell list file into SpellData objects.
    
    File format:
        # Comment lines start with #
        spell_name, cooldown, trigger_audio, expire_audio
        spell_name, cooldown, trigger_audio, expire_audio, retrigger_audio (5-field format for exception spells)
    
    Lines below #Interrupts are marked as interrupts.
    5-field spells bypass suppression window and can play retrigger audio.
    """
    
    def __init__(self, spells_file: Path, icons_folder: Path) -> None:
        """
        Initialize the spell parser.
        
        Args:
            spells_file: Path to the Spells list.txt file
            icons_folder: Path to the Icons folder containing images
        """
        self._spells_file = spells_file
        self._icons_folder = icons_folder
        self._spells: list[SpellData] = []
        self._interrupts: list[SpellData] = []
    
    def parse(self) -> list[SpellData]:
        """
        Parse the spell list file.
        
        Returns:
            List of SpellData objects
        """
        if not self._spells_file.exists():
            print(f"Spell list file not found: {self._spells_file}")
            return []
        
        self._spells = []
        self._interrupts = []
        is_interrupt_section = False
        
        with open(self._spells_file, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                
                # Skip empty lines
                if not line:
                    continue
                
                # Check for interrupt section marker
                if line.lower() == '#interrupts':
                    is_interrupt_section = True
                    continue
                
                # Skip comment lines (but not the marker)
                if line.startswith('#'):
                    continue
                
                # Parse spell line
                spell = self._parse_line(line, is_interrupt_section)
                if spell:
                    self._spells.append(spell)
                    if spell.is_interrupt:
                        self._interrupts.append(spell)
        
        return self._spells
    
    def _parse_line(self, line: str, is_interrupt: bool) -> Optional[SpellData]:
        """
        Parse a single spell line.
        
        Args:
            line: The line to parse
            is_interrupt: Whether this spell is in the interrupt section
            
        Returns:
            SpellData or None if parsing fails
        """
        parts = [p.strip() for p in line.split(',')]
        
        if len(parts) < 2:
            return None
        
        name = parts[0]
        
        # Parse cooldown (handle typos like "90O" -> "90")
        try:
            cooldown_str = ''.join(c for c in parts[1] if c.isdigit())
            cooldown = int(cooldown_str) if cooldown_str else 0
        except ValueError:
            cooldown = 0
        
        # Trigger audio (part 3)
        trigger_audio = parts[2].strip() if len(parts) > 2 and parts[2].strip() else None
        
        # Expire audio (part 4) - optional
        expire_audio = parts[3].strip() if len(parts) > 3 and parts[3].strip() else None
        
        # Retrigger audio (part 5) - optional, only for 5-field format
        retrigger_audio = parts[4].strip() if len(parts) > 4 and parts[4].strip() else None
        
        # Debug output for 5-field spells
        if len(parts) >= 5:
            print(f"[DEBUG] Parsed 5-field spell: {name}, trigger={trigger_audio}, expire={expire_audio}, retrigger={retrigger_audio}")
        
        # Find icon file
        icon_path = self._find_icon(name)
        
        return SpellData(
            name=name,
            cooldown=cooldown,
            trigger_audio=trigger_audio,
            expire_audio=expire_audio,
            is_interrupt=is_interrupt,
            retrigger_audio=retrigger_audio,
            icon_path=icon_path
        )
    
    def _find_icon(self, spell_name: str) -> Optional[Path]:
        """
        Find the icon file for a spell.
        
        Args:
            spell_name: Name of the spell
            
        Returns:
            Path to icon file or None
        """
        # Try exact match first
        for ext in ['.png', '.jpg', '.jpeg']:
            icon_path = self._icons_folder / f"{spell_name}{ext}"
            if icon_path.exists():
                print(f"[DEBUG] Icon found (exact): {spell_name} -> {icon_path.name}")
                return icon_path
        
        # Try case-insensitive match
        spell_lower = spell_name.lower()
        for file in self._icons_folder.iterdir():
            if file.suffix.lower() in ['.png', '.jpg', '.jpeg']:
                if file.stem.lower() == spell_lower:
                    print(f"[DEBUG] Icon found (case-insensitive): {spell_name} -> {file.name}")
                    return file
        
        print(f"[DEBUG] Icon NOT found for: {spell_name}")
        return None
    
    @property
    def spells(self) -> list[SpellData]:
        """Get all parsed spells."""
        return self._spells
    
    @property
    def interrupts(self) -> list[SpellData]:
        """Get only interrupt spells."""
        return self._interrupts
    
    def get_spell_by_name(self, name: str) -> Optional[SpellData]:
        """
        Get a spell by exact name (case-insensitive).
        
        Args:
            name: Spell name to find
            
        Returns:
            SpellData or None
        """
        name_lower = name.lower()
        for spell in self._spells:
            if spell.name.lower() == name_lower:
                return spell
        return None
