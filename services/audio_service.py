"""Audio service - plays MP3 audio files with mute support."""

from pathlib import Path
from typing import Optional
import threading


class AudioService:
    """
    Service for playing audio files.
    
    Single Responsibility: Play audio files from specified folders.
    
    Supports mute toggle and plays audio in separate threads to avoid blocking.
    Uses pygame for MP3 playback.
    """
    
    def __init__(
        self,
        icons_folder: Path,
        party_audio_folder: Path
    ) -> None:
        """
        Initialize the audio service.
        
        Args:
            icons_folder: Path to the Icons folder (enemy/interrupt audio)
            party_audio_folder: Path to the PartyAudio folder
        """
        self._icons_folder = icons_folder
        self._party_audio_folder = party_audio_folder
        self._muted = False
        self._pygame_initialized = False
        self._init_lock = threading.Lock()
        
        # Try to initialize pygame mixer
        self._init_pygame()
    
    def _init_pygame(self) -> bool:
        """
        Initialize pygame mixer for audio playback.
        
        Returns:
            True if initialization successful
        """
        with self._init_lock:
            if self._pygame_initialized:
                return True
            
            try:
                import pygame
                pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
                self._pygame_initialized = True
                return True
            except Exception as e:
                print(f"Failed to initialize pygame mixer: {e}")
                return False
    
    def play(self, audio_name: str, is_party: bool = False) -> None:
        """
        Play an audio file.
        
        Args:
            audio_name: Name of the audio file (without .mp3 extension)
            is_party: If True, play from PartyAudio folder
        """
        if self._muted:
            return
        
        if not audio_name:
            return
        
        # Determine folder
        folder = self._party_audio_folder if is_party else self._icons_folder
        
        # Try to find the audio file
        audio_path = self._find_audio_file(audio_name, folder)
        
        if audio_path:
            # Play in separate thread to avoid blocking
            thread = threading.Thread(target=self._play_file, args=(audio_path,))
            thread.daemon = True
            thread.start()
    
    def _find_audio_file(self, audio_name: str, folder: Path) -> Optional[Path]:
        """
        Find an audio file by name.
        
        Args:
            audio_name: Name of the audio (with or without extension)
            folder: Folder to search in
            
        Returns:
            Path to audio file or None
        """
        if not folder.exists():
            return None
        
        # Try exact name with .mp3
        audio_path = folder / f"{audio_name}.mp3"
        if audio_path.exists():
            return audio_path
        
        # Try exact name as-is (might already have extension)
        audio_path = folder / audio_name
        if audio_path.exists():
            return audio_path
        
        # Case-insensitive search
        audio_lower = audio_name.lower()
        for file in folder.iterdir():
            if file.suffix.lower() == '.mp3':
                if file.stem.lower() == audio_lower:
                    return file
        
        return None
    
    def _play_file(self, audio_path: Path) -> None:
        """
        Play an audio file (runs in thread).
        
        Args:
            audio_path: Path to the audio file
        """
        if not self._pygame_initialized:
            if not self._init_pygame():
                return
        
        try:
            import pygame
            
            # Load and play the sound
            sound = pygame.mixer.Sound(str(audio_path))
            sound.play()
            
        except Exception as e:
            print(f"Failed to play audio {audio_path}: {e}")
    
    @property
    def muted(self) -> bool:
        """Get mute state."""
        return self._muted
    
    @muted.setter
    def muted(self, value: bool) -> None:
        """Set mute state."""
        self._muted = value
        
        # Stop all currently playing sounds when muting
        if value and self._pygame_initialized:
            try:
                import pygame
                pygame.mixer.stop()
            except Exception:
                pass
    
    def toggle_mute(self) -> bool:
        """
        Toggle mute state.
        
        Returns:
            New mute state
        """
        self.muted = not self._muted
        return self._muted
    
    def cleanup(self) -> None:
        """Clean up audio resources."""
        if self._pygame_initialized:
            try:
                import pygame
                pygame.mixer.quit()
                self._pygame_initialized = False
            except Exception:
                pass
