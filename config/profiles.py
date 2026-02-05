"""Profile management for storing/loading ROI configurations."""

import json
from dataclasses import dataclass, asdict, field
from pathlib import Path
from typing import Optional


@dataclass
class Profile:
    """Single profile containing all ROI parameters."""
    name: str = ""
    top_left_x: int = 100
    top_left_y: int = 100
    bottom_right_x: int = 400
    bottom_right_y: int = 300
    line_height: float = 15.0  # Float for precision (avoids drift over many rows)
    shift_top: float = 0.0     # Float for precision
    rows: int = 10
    
    def to_dict(self) -> dict:
        """Convert profile to dictionary."""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: dict) -> "Profile":
        """Create profile from dictionary."""
        return cls(**data)


@dataclass
class ProfileManager:
    """Manages loading, saving, and switching profiles."""
    profiles_path: Path
    profiles: dict[int, Profile] = field(default_factory=dict)
    active_profile_id: int = 1
    
    # Window state
    window_x: int = 100
    window_y: int = 100
    window_width: int = 350
    window_height: int = 400
    always_on_top: bool = True
    
    # Capture settings
    target_fps: int = 20
    similarity_threshold: float = 0.98
    
    # Party names for PartyCD detection
    party_names: list = field(default_factory=list)
    
    # Audio mute state
    audio_muted: bool = False
    
    # Spell window positions
    enemy_cd_x: int = 200
    enemy_cd_y: int = 100
    interrupts_x: int = 200
    interrupts_y: int = 200
    party_cd_x: int = 200
    party_cd_y: int = 300
    
    # Control button positions
    reset_button_x: int = 10
    reset_button_y: int = 50
    mute_button_x: int = 10
    mute_button_y: int = 10
    
    def __post_init__(self) -> None:
        """Initialize default profiles if none exist."""
        if not self.profiles:
            for i in range(1, 7):
                self.profiles[i] = Profile(name=str(i))
    
    def get_active_profile(self) -> Profile:
        """Get the currently active profile."""
        return self.profiles.get(self.active_profile_id, Profile())
    
    def set_active_profile(self, profile_id: int) -> None:
        """Set the active profile by ID."""
        if 1 <= profile_id <= 6:
            self.active_profile_id = profile_id
    
    def update_profile(self, profile_id: int, **kwargs) -> None:
        """Update a profile with new values."""
        if profile_id in self.profiles:
            profile = self.profiles[profile_id]
            for key, value in kwargs.items():
                if hasattr(profile, key):
                    setattr(profile, key, value)
    
    def save(self) -> None:
        """Save all profiles to JSON file."""
        self.profiles_path.parent.mkdir(parents=True, exist_ok=True)
        
        data = {
            "active_profile_id": self.active_profile_id,
            "window_x": self.window_x,
            "window_y": self.window_y,
            "window_width": self.window_width,
            "window_height": self.window_height,
            "always_on_top": self.always_on_top,
            "target_fps": self.target_fps,
            "similarity_threshold": self.similarity_threshold,
            "party_names": self.party_names,
            "audio_muted": self.audio_muted,
            "enemy_cd_x": self.enemy_cd_x,
            "enemy_cd_y": self.enemy_cd_y,
            "interrupts_x": self.interrupts_x,
            "interrupts_y": self.interrupts_y,
            "party_cd_x": self.party_cd_x,
            "party_cd_y": self.party_cd_y,
            "reset_button_x": self.reset_button_x,
            "reset_button_y": self.reset_button_y,
            "mute_button_x": self.mute_button_x,
            "mute_button_y": self.mute_button_y,
            "profiles": {
                str(k): v.to_dict() for k, v in self.profiles.items()
            }
        }
        
        with open(self.profiles_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    
    @classmethod
    def load(cls, profiles_path: Path) -> "ProfileManager":
        """Load profiles from JSON file, or create defaults."""
        if not profiles_path.exists():
            return cls(profiles_path=profiles_path)
        
        try:
            with open(profiles_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            
            profiles = {
                int(k): Profile.from_dict(v) 
                for k, v in data.get("profiles", {}).items()
            }
            
            return cls(
                profiles_path=profiles_path,
                profiles=profiles,
                active_profile_id=data.get("active_profile_id", 1),
                window_x=data.get("window_x", 100),
                window_y=data.get("window_y", 100),
                window_width=data.get("window_width", 350),
                window_height=data.get("window_height", 400),
                always_on_top=data.get("always_on_top", True),
                target_fps=data.get("target_fps", 20),
                similarity_threshold=data.get("similarity_threshold", 0.98),
                party_names=data.get("party_names", []),
                audio_muted=data.get("audio_muted", False),
                enemy_cd_x=data.get("enemy_cd_x", 200),
                enemy_cd_y=data.get("enemy_cd_y", 100),
                interrupts_x=data.get("interrupts_x", 200),
                interrupts_y=data.get("interrupts_y", 200),
                party_cd_x=data.get("party_cd_x", 200),
                party_cd_y=data.get("party_cd_y", 300),
                reset_button_x=data.get("reset_button_x", 10),
                reset_button_y=data.get("reset_button_y", 50),
                mute_button_x=data.get("mute_button_x", 10),
                mute_button_y=data.get("mute_button_y", 10),
            )
        except (json.JSONDecodeError, KeyError):
            return cls(profiles_path=profiles_path)
