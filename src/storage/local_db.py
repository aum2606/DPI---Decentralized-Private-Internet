"""
Local Database using LevelDB

Provides fast key-value storage with namespacing for different data types.
LevelDB is used for its performance and simplicity.
"""

import logging
from pathlib import Path
from typing import Optional, Iterator, Tuple
import json

import plyvel

from src.core.exceptions import DatabaseError
from src.core.constants import (
    DB_NAMESPACE_BLOCKS,
    DB_NAMESPACE_TXS,
    DB_NAMESPACE_PEERS,
    DB_NAMESPACE_CONTENT,
    DB_NAMESPACE_STATE,
)

logger = logging.getLogger(__name__)


class LocalDB:
    """
    Local key-value database using LevelDB with namespace support.
    
    Namespaces allow storing different types of data with isolated keys:
    - blocks: Blockchain blocks indexed by height
    - txs: Transactions indexed by ID
    - peers: Known peers indexed by address
    - content: Content metadata indexed by hash
    - state: Chain state and other metadata
    """
    
    def __init__(self, db_path: Path):
        """
        Initialize database connection.
        
        Args:
            db_path: Path to the database directory
        
        Raises:
            DatabaseError: If database cannot be opened
        """
        self.db_path = db_path
        self.db_path.mkdir(parents=True, exist_ok=True)
        
        try:
            # Open LevelDB database
            # create_if_missing=True ensures it's created if it doesn't exist
            self.db = plyvel.DB(
                str(db_path),
                create_if_missing=True,
                error_if_exists=False
            )
            logger.info(f"Database opened at: {db_path}")
        except Exception as e:
            logger.error(f"Failed to open database: {e}")
            raise DatabaseError(f"Failed to open database: {e}")
    
    def _make_key(self, namespace: str, key: str) -> bytes:
        """
        Create namespaced key.
        
        Format: namespace:key
        
        Args:
            namespace: Namespace (e.g., 'blocks', 'txs')
            key: Key within namespace
        
        Returns:
            bytes: Prefixed key
        """
        full_key = f"{namespace}:{key}"
        return full_key.encode('utf-8')
    
    def get(self, namespace: str, key: str) -> Optional[bytes]:
        """
        Get value from database.
        
        Args:
            namespace: Namespace to search in
            key: Key to retrieve
        
        Returns:
            Optional[bytes]: Value if found, None otherwise
        """
        try:
            db_key = self._make_key(namespace, key)
            value = self.db.get(db_key)
            
            if value is not None:
                logger.debug(f"Retrieved {namespace}:{key} ({len(value)} bytes)")
            
            return value
        except Exception as e:
            logger.error(f"Error getting {namespace}:{key}: {e}")
            raise DatabaseError(f"Get operation failed: {e}")
    
    def put(self, namespace: str, key: str, value: bytes) -> None:
        """
        Store value in database.
        
        Args:
            namespace: Namespace to store in
            key: Key to store under
            value: Value to store
        """
        try:
            db_key = self._make_key(namespace, key)
            self.db.put(db_key, value)
            logger.debug(f"Stored {namespace}:{key} ({len(value)} bytes)")
        except Exception as e:
            logger.error(f"Error putting {namespace}:{key}: {e}")
            raise DatabaseError(f"Put operation failed: {e}")
    
    def delete(self, namespace: str, key: str) -> None:
        """
        Delete key from database.
        
        Args:
            namespace: Namespace to delete from
            key: Key to delete
        """
        try:
            db_key = self._make_key(namespace, key)
            self.db.delete(db_key)
            logger.debug(f"Deleted {namespace}:{key}")
        except Exception as e:
            logger.error(f"Error deleting {namespace}:{key}: {e}")
            raise DatabaseError(f"Delete operation failed: {e}")
    
    def exists(self, namespace: str, key: str) -> bool:
        """
        Check if key exists in database.
        
        Args:
            namespace: Namespace to check
            key: Key to check
        
        Returns:
            bool: True if key exists
        """
        return self.get(namespace, key) is not None
    
    def iterate(self, namespace: str) -> Iterator[Tuple[str, bytes]]:
        """
        Iterate over all keys in a namespace.
        
        Args:
            namespace: Namespace to iterate over
        
        Yields:
            Tuple[str, bytes]: (key, value) pairs
        """
        try:
            prefix = f"{namespace}:".encode('utf-8')
            prefix_len = len(prefix)
            
            # Iterate with prefix
            for db_key, value in self.db.iterator(prefix=prefix):
                # Remove namespace prefix from key
                key = db_key[prefix_len:].decode('utf-8')
                yield (key, value)
                
        except Exception as e:
            logger.error(f"Error iterating {namespace}: {e}")
            raise DatabaseError(f"Iteration failed: {e}")
    
    def get_json(self, namespace: str, key: str) -> Optional[dict]:
        """
        Get JSON value from database.
        
        Convenience method for JSON-encoded values.
        
        Args:
            namespace: Namespace to search in
            key: Key to retrieve
        
        Returns:
            Optional[dict]: Parsed JSON if found, None otherwise
        """
        value_bytes = self.get(namespace, key)
        if value_bytes is None:
            return None
        
        try:
            return json.loads(value_bytes.decode('utf-8'))
        except Exception as e:
            logger.error(f"Error decoding JSON for {namespace}:{key}: {e}")
            return None
    
    def put_json(self, namespace: str, key: str, value: dict) -> None:
        """
        Store JSON value in database.
        
        Convenience method for JSON-encoded values.
        
        Args:
            namespace: Namespace to store in
            key: Key to store under
            value: Dictionary to store
        """
        try:
            value_bytes = json.dumps(value).encode('utf-8')
            self.put(namespace, key, value_bytes)
        except Exception as e:
            logger.error(f"Error encoding JSON for {namespace}:{key}: {e}")
            raise DatabaseError(f"JSON encoding failed: {e}")
    
    def batch_write(self, operations: list) -> None:
        """
        Perform batch write operations atomically.
        
        Args:
            operations: List of ('put'|'delete', namespace, key, value) tuples
                       For delete operations, value should be None
        """
        try:
            with self.db.write_batch() as batch:
                for op in operations:
                    if op[0] == 'put':
                        _, namespace, key, value = op
                        db_key = self._make_key(namespace, key)
                        batch.put(db_key, value)
                    elif op[0] == 'delete':
                        _, namespace, key = op
                        db_key = self._make_key(namespace, key)
                        batch.delete(db_key)
            
            logger.debug(f"Batch write completed: {len(operations)} operations")
        except Exception as e:
            logger.error(f"Batch write failed: {e}")
            raise DatabaseError(f"Batch write failed: {e}")
    
    def count(self, namespace: str) -> int:
        """
        Count keys in a namespace.
        
        Args:
            namespace: Namespace to count
        
        Returns:
            int: Number of keys
        """
        count = sum(1 for _ in self.iterate(namespace))
        return count
    
    def clear_namespace(self, namespace: str) -> int:
        """
        Delete all keys in a namespace.
        
        WARNING: This is a destructive operation!
        
        Args:
            namespace: Namespace to clear
        
        Returns:
            int: Number of keys deleted
        """
        try:
            keys_to_delete = [key for key, _ in self.iterate(namespace)]
            
            for key in keys_to_delete:
                self.delete(namespace, key)
            
            logger.warning(f"Cleared namespace '{namespace}': {len(keys_to_delete)} keys deleted")
            return len(keys_to_delete)
            
        except Exception as e:
            logger.error(f"Error clearing namespace {namespace}: {e}")
            raise DatabaseError(f"Clear namespace failed: {e}")
    
    def close(self) -> None:
        """Close the database connection."""
        try:
            self.db.close()
            logger.info(f"Database closed: {self.db_path}")
        except Exception as e:
            logger.error(f"Error closing database: {e}")
    
    def __enter__(self):
        """Context manager entry"""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.close()
        return False
