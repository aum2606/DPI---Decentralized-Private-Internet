"""
Content Storage Tests
"""

import pytest
import tempfile
from pathlib import Path
from src.storage.content import ContentStore
from src.core.exceptions import StorageException


def test_store_and_retrieve():
    """Test storing and retrieving content"""
    with tempfile.TemporaryDirectory() as tmpdir:
        store = ContentStore(Path(tmpdir))
        
        # Store content
        content = b"Hello, DPI Content Storage!"
        owner = "a" * 40
        
        content_hash = store.store(content, owner)
        
        # Verify hash is 64 hex characters (SHA-256)
        assert len(content_hash) == 64
        assert all(c in '0123456789abcdef' for c in content_hash)
        
        # Retrieve content
        retrieved = store.retrieve(content_hash)
        assert retrieved == content


def test_content_hashing():
    """Test that same content produces same hash"""
    with tempfile.TemporaryDirectory() as tmpdir:
        store = ContentStore(Path(tmpdir))
        
        content = b"Same content"
        owner = "b" * 40
        
        hash1 = store.store(content, owner)
        hash2 = store.store(content, owner)
        
        # Same content should produce same hash
        assert hash1 == hash2


def test_list_content():
    """Test listing stored content"""
    with tempfile.TemporaryDirectory() as tmpdir:
        store = ContentStore(Path(tmpdir))
        
        owner1 = "a" * 40
        owner2 = "b" * 40
        
        # Store multiple pieces of content
        hash1 = store.store(b"Content 1", owner1)
        hash2 = store.store(b"Content 2", owner1)
        hash3 = store.store(b"Content 3", owner2)
        
        # List all content
        all_content = store.list_content()
        assert len(all_content) == 3
        
        # List by owner
        owner1_content = store.list_content(owner=owner1)
        assert len(owner1_content) == 2
        
        owner2_content = store.list_content(owner=owner2)
        assert len(owner2_content) == 1


def test_content_metadata():
    """Test content metadata storage"""
    with tempfile.TemporaryDirectory() as tmpdir:
        store = ContentStore(Path(tmpdir))
        
        content = b"Test metadata"
        owner = "c" * 40
        
        content_hash = store.store(content, owner)
        
        # Get metadata
        metadata = store.get_metadata(content_hash)
        
        assert metadata is not None
        assert metadata["hash"] == content_hash
        assert metadata["owner"] == owner
        assert metadata["size"] == len(content)
        assert "timestamp" in metadata
        assert "created_at" in metadata


def test_duplicate_content():
    """Test storing duplicate content"""
    with tempfile.TemporaryDirectory() as tmpdir:
        store = ContentStore(Path(tmpdir))
        
        content = b"Duplicate test"
        owner1 = "d" * 40
        owner2 = "e" * 40
        
        # Store same content twice with different owners
        hash1 = store.store(content, owner1)
        hash2 = store.store(content, owner2)
        
        # Should have same hash
        assert hash1 == hash2
        
        # Content should exist
        assert store.exists(hash1)


def test_content_not_found():
    """Test retrieving non-existent content"""
    with tempfile.TemporaryDirectory() as tmpdir:
        store = ContentStore(Path(tmpdir))
        
        # Try to retrieve non-existent content
        with pytest.raises(StorageException):
            store.retrieve("f" * 64)


def test_content_exists():
    """Test checking content existence"""
    with tempfile.TemporaryDirectory() as tmpdir:
        store = ContentStore(Path(tmpdir))
        
        content = b"Exists test"
        owner = "f" * 40
        
        content_hash = store.store(content, owner)
        
        assert store.exists(content_hash) is True
        assert store.exists("nonexistent" + "0" * 53) is False


def test_remove_content():
    """Test content removal"""
    with tempfile.TemporaryDirectory() as tmpdir:
        store = ContentStore(Path(tmpdir))
        
        content = b"Remove me"
        owner = "g" * 40
        
        content_hash = store.store(content, owner)
        assert store.exists(content_hash) is True
        
        # Remove with correct owner
        result = store.remove(content_hash, owner)
        assert result is True
        assert store.exists(content_hash) is False


def test_remove_unauthorized():
    """Test removal with wrong owner"""
    with tempfile.TemporaryDirectory() as tmpdir:
        store = ContentStore(Path(tmpdir))
        
        content = b"Protected content"
        owner = "h" * 40
        wrong_owner = "i" * 40
        
        content_hash = store.store(content, owner)
        
        # Try to remove with wrong owner
        result = store.remove(content_hash, wrong_owner)
        assert result is False
        assert store.exists(content_hash) is True
