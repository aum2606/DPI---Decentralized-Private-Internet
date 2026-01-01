"""
Simple DHT (Distributed Hash Table) Implementation
Simplified Kademlia-style DHT for peer and content discovery
"""
import logging
from typing import Dict, List, Optional, Set, Tuple
from dataclasses import dataclass
from datetime import datetime
import hashlib

from ..network.protocol import PeerInfo
from ..storage.local_db import LocalDB
from pathlib import Path

logger = logging.getLogger(__name__)


def xor_distance(a: str, b: str) -> int:
    """Calculate XOR distance between two hex IDs"""
    try:
        return int(a, 16) ^ int(b, 16)
    except:
        return 2**160  # Max distance


@dataclass
class DHTEntry:
    """DHT entry for peer or content"""
    key: str
    value: str  # For peers: address, for content: location/hash
    entry_type: str  # 'peer' or 'content'
    timestamp: float
    
    def to_dict(self) -> dict:
        return {
            "key": self.key,
            "value": self.value,
            "entry_type": self.entry_type,
            "timestamp": self.timestamp
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> 'DHTEntry':
        return cls(
            key=data["key"],
            value=data["value"],
            entry_type=data["entry_type"],
            timestamp=data["timestamp"]
        )


class DHT:
    """Simple DHT for peer and content discovery"""
    
    def __init__(self, node_id: str, db_path: Path, k: int = 20):
        """
        Args:
            node_id: This node's ID (hex string)
            db_path: Path to database
            k: K-bucket size (number of peers per bucket)
        """
        self.node_id = node_id
        self.k = k
        self.db = LocalDB(db_path)
        self.local_storage: Dict[str, DHTEntry] = {}
        
        # Load persisted entries
        self._load_entries()
    
    def _load_entries(self):
        """Load DHT entries from database"""
        for key, value in self.db.iterate("dht"):
            try:
                if isinstance(value, dict):
                    entry = DHTEntry.from_dict(value)
                    self.local_storage[entry.key] = entry
            except Exception as e:
                logger.error(f"Failed to load DHT entry: {e}")
    
    def _persist_entry(self, entry: DHTEntry):
        """Persist DHT entry to database"""
        self.db.put_json("dht", entry.key, entry.to_dict())
    
    def store(self, key: str, value: str, entry_type: str = "content"):
        """Store key-value pair in DHT"""
        entry = DHTEntry(
            key=key,
            value=value,
            entry_type=entry_type,
            timestamp=datetime.now().timestamp()
        )
        
        self.local_storage[key] = entry
        self._persist_entry(entry)
        
        logger.info(f"Stored DHT entry: {key[:16] if len(key) >= 16 else key}... = {value[:32] if len(value) >= 32 else value}...")
    
    def find_value(self, key: str) -> Optional[str]:
        """Find value for key"""
        entry = self.local_storage.get(key)
        if entry:
            return entry.value
        return None
    
    def find_closest_peers(self, target_id: str, count: int = None) -> List[PeerInfo]:
        """Find closest peers to target ID"""
        if count is None:
            count = self.k
        
        # Get all peer entries
        peer_entries = [
            e for e in self.local_storage.values()
            if e.entry_type == "peer"
        ]
        
        # Sort by XOR distance to target
        peer_entries.sort(key=lambda e: xor_distance(e.key, target_id))
        
        # Convert to PeerInfo
        peers = []
        for entry in peer_entries[:count]:
            try:
                # Value is address
                peers.append(PeerInfo(
                    peer_id=entry.key,
                    address=entry.value
                ))
            except Exception as e:
                logger.error(f"Invalid peer entry: {e}")
        
        return peers
    
    def add_peer(self, peer_id: str, address: str):
        """Add peer to DHT"""
        self.store(peer_id, address, entry_type="peer")
    
    def remove_peer(self, peer_id: str):
        """Remove peer from DHT"""
        if peer_id in self.local_storage:
            del self.local_storage[peer_id]
            self.db.delete("dht", peer_id)
    
    def find_content(self, content_hash: str) -> Optional[str]:
        """Find content location by hash"""
        return self.find_value(content_hash)
    
    def announce_content(self, content_hash: str, location: str):
        """Announce content availability"""
        self.store(content_hash, location, entry_type="content")
    
    def get_stats(self) -> dict:
        """Get DHT statistics"""
        peer_count = sum(1 for e in self.local_storage.values() if e.entry_type == "peer")
        content_count = sum(1 for e in self.local_storage.values() if e.entry_type == "content")
        
        return {
            "total_entries": len(self.local_storage),
            "peers": peer_count,
            "content": content_count,
            "node_id": self.node_id
        }
    
    def close(self):
        """Close DHT"""
        self.db.close()
