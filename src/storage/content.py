"""
Content-Addressed Storage

This module implements content-addressed storage where files are stored by their
SHA-256 hash, similar to IPFS or Git.
"""

import json
import logging
import time
from pathlib import Path
from typing import Optional, List, Dict, Any

from src.crypto.hashing import hash_data
from src.core.exceptions import StorageException

logger = logging.getLogger(__name__)


class ContentStore:
    """
    Content-addressed storage system.
    
    Files are stored by their SHA-256 hash in a directory structure:
    data/content/{first_2_chars}/{full_hash}
    data/content/{first_2_chars}/{full_hash}.meta
    
    Example:
        content_hash = "a3f5b2c4..."
        content_path = "data/content/a3/a3f5b2c4..."
        metadata_path = "data/content/a3/a3f5b2c4....meta"
    """
    
    def __init__(self, data_dir: Path):
        """
        Initialize content store.
        
        Args:
            data_dir: Base data directory (e.g., Path("data"))
        """
        self.content_dir = data_dir / "content"
        self.content_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"Content store initialized at: {self.content_dir}")
    
    def store(self, content: bytes, owner: str) -> str:
        """
        Store content and return its hash.
        
        Args:
            content: Content bytes to store
            owner: Address of content owner
        
        Returns:
            str: SHA-256 hash of content (64 hex characters)
        
        Raises:
            StorageException: If storage fails
        """
        try:
            # Compute content hash
            content_hash = hash_data(content)
            
            # Create subdirectory (first 2 chars of hash)
            subdir = self.content_dir / content_hash[:2]
            subdir.mkdir(parents=True, exist_ok=True)
            
            # Define paths
            content_path = subdir / content_hash
            metadata_path = subdir / f"{content_hash}.meta"
            
            # Check if content already exists
            if content_path.exists():
                logger.debug(f"Content already exists: {content_hash}")
                # Update metadata if different owner
                existing_meta = self._load_metadata(content_hash)
                if existing_meta and existing_meta.get("owner") != owner:
                    # Multiple owners - could track this in the future
                    pass
                return content_hash
            
            # Write content
            with open(content_path, 'wb') as f:
                f.write(content)
            
            # Write metadata
            metadata = {
                "hash": content_hash,
                "owner": owner,
                "size": len(content),
                "timestamp": time.time(),
                "created_at": time.strftime("%Y-%m-%d %H:%M:%S")
            }
            
            with open(metadata_path, 'w') as f:
                json.dump(metadata, f, indent=2)
            
            logger.info(f"Content stored: {content_hash} ({len(content)} bytes) by {owner[:8]}...")
            return content_hash
            
        except Exception as e:
            logger.error(f"Failed to store content: {e}")
            raise StorageException(f"Failed to store content: {e}")
    
    def retrieve(self, content_hash: str) -> bytes:
        """
        Retrieve content by hash.
        
        Args:
            content_hash: SHA-256 hash of content
        
        Returns:
            bytes: Content data
        
        Raises:
            StorageException: If content not found or retrieval fails
        """
        try:
            content_path = self._get_content_path(content_hash)
            
            if not content_path.exists():
                raise StorageException(f"Content not found: {content_hash}")
            
            with open(content_path, 'rb') as f:
                content = f.read()
            
            logger.debug(f"Content retrieved: {content_hash} ({len(content)} bytes)")
            return content
            
        except StorageException:
            raise
        except Exception as e:
            logger.error(f"Failed to retrieve content: {e}")
            raise StorageException(f"Failed to retrieve content: {e}")
    
    def exists(self, content_hash: str) -> bool:
        """
        Check if content exists.
        
        Args:
            content_hash: SHA-256 hash of content
        
        Returns:
            bool: True if content exists
        """
        content_path = self._get_content_path(content_hash)
        return content_path.exists()
    
    def get_metadata(self, content_hash: str) -> Optional[Dict[str, Any]]:
        """
        Get content metadata.
        
        Args:
            content_hash: SHA-256 hash of content
        
        Returns:
            dict: Metadata or None if not found
        """
        return self._load_metadata(content_hash)
    
    def list_content(self, owner: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        List all content or filter by owner.
        
        Args:
            owner: Optional owner address to filter by
        
        Returns:
            list: List of content metadata dictionaries
        """
        content_list = []
        
        try:
            # Iterate through all subdirectories
            for subdir in self.content_dir.iterdir():
                if not subdir.is_dir():
                    continue
                
                # Find all .meta files
                for meta_file in subdir.glob("*.meta"):
                    try:
                        with open(meta_file, 'r') as f:
                            metadata = json.load(f)
                        
                        # Filter by owner if specified
                        if owner is None or metadata.get("owner") == owner:
                            content_list.append(metadata)
                    except Exception as e:
                        logger.warning(f"Failed to load metadata: {meta_file}: {e}")
                        continue
            
            # Sort by timestamp (newest first)
            content_list.sort(key=lambda x: x.get("timestamp", 0), reverse=True)
            
            logger.debug(f"Listed {len(content_list)} content items")
            return content_list
            
        except Exception as e:
            logger.error(f"Failed to list content: {e}")
            return []
    
    def remove(self, content_hash: str, owner: str) -> bool:
        """
        Remove content (only if owner matches).
        
        Args:
            content_hash: SHA-256 hash of content
            owner: Address attempting to remove
        
        Returns:
            bool: True if removed, False if not authorized
        
        Raises:
            StorageException: If removal fails
        """
        try:
            # Check ownership
            metadata = self.get_metadata(content_hash)
            if metadata is None:
                raise StorageException(f"Content not found: {content_hash}")
            
            if metadata.get("owner") != owner:
                logger.warning(f"Unauthorized removal attempt: {content_hash} by {owner[:8]}...")
                return False
            
            # Remove files
            content_path = self._get_content_path(content_hash)
            metadata_path = self._get_metadata_path(content_hash)
            
            if content_path.exists():
                content_path.unlink()
            if metadata_path.exists():
                metadata_path.unlink()
            
            logger.info(f"Content removed: {content_hash}")
            return True
            
        except StorageException:
            raise
        except Exception as e:
            logger.error(f"Failed to remove content: {e}")
            raise StorageException(f"Failed to remove content: {e}")
    
    def _get_content_path(self, content_hash: str) -> Path:
        """Get path to content file"""
        return self.content_dir / content_hash[:2] / content_hash
    
    def _get_metadata_path(self, content_hash: str) -> Path:
        """Get path to metadata file"""
        return self.content_dir / content_hash[:2] / f"{content_hash}.meta"
    
    def _load_metadata(self, content_hash: str) -> Optional[Dict[str, Any]]:
        """Load metadata from disk"""
        metadata_path = self._get_metadata_path(content_hash)
        
        if not metadata_path.exists():
            return None
        
        try:
            with open(metadata_path, 'r') as f:
                return json.load(f)
        except Exception as e:
            logger.warning(f"Failed to load metadata for {content_hash}: {e}")
            return None
