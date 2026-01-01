"""
Network Protocol Message Types
"""
from enum import Enum
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from datetime import datetime
import json


class MessageType(Enum):
    """Network message types"""
    # Peer management
    PING = "ping"
    PONG = "pong"
    PEER_REQUEST = "peer_request"
    PEER_RESPONSE = "peer_response"
    
    # Blockchain sync
    CHAIN_REQUEST = "chain_request"
    CHAIN_RESPONSE = "chain_response"
    BLOCK_REQUEST = "block_request"
    BLOCK_RESPONSE = "block_response"
    NEW_BLOCK = "new_block"
    
    # Transaction propagation
    NEW_TRANSACTION = "new_transaction"
    TX_POOL_REQUEST = "tx_pool_request"
    TX_POOL_RESPONSE = "tx_pool_response"
    
    # Messaging
    DIRECT_MESSAGE = "direct_message"
    MESSAGE_ACK = "message_ack"
    
    # DHT
    DHT_FIND_NODE = "dht_find_node"
    DHT_FIND_VALUE = "dht_find_value"
    DHT_STORE = "dht_store"
    DHT_RESPONSE = "dht_response"


@dataclass
class NetworkMessage:
    """Base network message structure"""
    msg_type: MessageType
    sender_id: str
    timestamp: float
    msg_id: str
    payload: Dict[str, Any]
    signature: Optional[str] = None
    
    def to_dict(self) -> dict:
        """Convert to dictionary"""
        return {
            "msg_type": self.msg_type.value,
            "sender_id": self.sender_id,
            "timestamp": self.timestamp,
            "msg_id": self.msg_id,
            "payload": self.payload,
            "signature": self.signature
        }
    
    def to_json(self) -> str:
        """Convert to JSON string"""
        return json.dumps(self.to_dict())
    
    @classmethod
    def from_dict(cls, data: dict) -> 'NetworkMessage':
        """Create from dictionary"""
        return cls(
            msg_type=MessageType(data["msg_type"]),
            sender_id=data["sender_id"],
            timestamp=data["timestamp"],
            msg_id=data["msg_id"],
            payload=data["payload"],
            signature=data.get("signature")
        )
    
    @classmethod
    def from_json(cls, json_str: str) -> 'NetworkMessage':
        """Create from JSON string"""
        return cls.from_dict(json.loads(json_str))


@dataclass
class PeerInfo:
    """Peer connection information"""
    peer_id: str
    address: str  # host:port
    public_key: Optional[str] = None
    last_seen: float = field(default_factory=lambda: datetime.now().timestamp())
    
    def to_dict(self) -> dict:
        return {
            "peer_id": self.peer_id,
            "address": self.address,
            "public_key": self.public_key,
            "last_seen": self.last_seen
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> 'PeerInfo':
        return cls(
            peer_id=data["peer_id"],
            address=data["address"],
            public_key=data.get("public_key"),
            last_seen=data.get("last_seen", datetime.now().timestamp())
        )
