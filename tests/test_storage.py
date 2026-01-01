"""
Storage Tests
"""

import pytest
import tempfile
from pathlib import Path
from src.storage.local_db import LocalDB


def test_local_db():
    """Test database"""
    with tempfile.TemporaryDirectory() as tmpdir:
        db = LocalDB(Path(tmpdir))
        db.put("test", "key", b"value")
        assert db.get("test", "key") == b"value"
        db.close()
