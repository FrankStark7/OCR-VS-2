"""Image comparison using perceptual hashing (pHash)."""

from dataclasses import dataclass
from typing import Protocol
from PIL import Image
import imagehash


class ImageComparatorProtocol(Protocol):
    """Protocol for image comparison implementations."""
    
    def compute_hash(self, image: Image.Image) -> str:
        """Compute hash of an image."""
        ...
    
    def compare(self, image1: Image.Image, image2: Image.Image) -> float:
        """Compare two images and return similarity (0.0 to 1.0)."""
        ...


@dataclass
class PHashComparator:
    """Image comparator using perceptual hashing."""
    
    hash_size: int = 16  # Larger = more precision
    similarity_threshold: float = 0.98
    
    def compute_hash(self, image: Image.Image) -> imagehash.ImageHash:
        """
        Compute perceptual hash of an image.
        
        Args:
            image: PIL Image to hash
            
        Returns:
            ImageHash object
        """
        return imagehash.phash(image, hash_size=self.hash_size)
    
    def compute_hash_string(self, image: Image.Image) -> str:
        """Compute hash and return as string."""
        return str(self.compute_hash(image))
    
    def compare(self, image1: Image.Image, image2: Image.Image) -> float:
        """
        Compare two images using pHash.
        
        Args:
            image1: First image
            image2: Second image
            
        Returns:
            Similarity score from 0.0 to 1.0
        """
        hash1 = self.compute_hash(image1)
        hash2 = self.compute_hash(image2)
        
        # Hamming distance between hashes
        distance = hash1 - hash2
        
        # Convert to similarity (0 distance = 1.0 similarity)
        max_distance = self.hash_size * self.hash_size
        similarity = 1.0 - (distance / max_distance)
        
        return similarity
    
    def compare_hashes(self, hash1: imagehash.ImageHash, 
                       hash2: imagehash.ImageHash) -> float:
        """Compare two pre-computed hashes."""
        distance = hash1 - hash2
        max_distance = self.hash_size * self.hash_size
        return 1.0 - (distance / max_distance)
    
    def is_match(self, image1: Image.Image, image2: Image.Image) -> bool:
        """Check if two images match within threshold."""
        return self.compare(image1, image2) >= self.similarity_threshold


@dataclass
class HashedSlice:
    """Container for a sliced image with its computed hash."""
    image: Image.Image
    hash: imagehash.ImageHash
    row_index: int
    
    @classmethod
    def create(cls, image: Image.Image, row_index: int, 
               comparator: PHashComparator) -> "HashedSlice":
        """Create a hashed slice from an image."""
        return cls(
            image=image,
            hash=comparator.compute_hash(image),
            row_index=row_index
        )
