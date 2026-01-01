"""
Transaction Types and Structures

Defines all transaction types supported by the DPI blockchain.
Transactions are the atomic units of state changes.
"""

import logging
import time
from enum import Enum
from typing import Dict, Any, Optional
from pydantic import BaseModel, Field, field_validator, ConfigDict

from src.crypto.hashing import hash_data, hash_string
from src.crypto.identity import verify_signature_standalone
from src.core.exceptions import InvalidTransactionError
from src.core.constants import TX_REGISTER_IDENTITY, TX_PUBLISH_CONTENT, TX_REVOKE_CONTENT

logger = logging.getLogger(__name__)


class TransactionType(str, Enum):
    """Enumeration of transaction types"""
    REGISTER_IDENTITY = TX_REGISTER_IDENTITY
    PUBLISH_CONTENT = TX_PUBLISH_CONTENT
    REVOKE_CONTENT = TX_REVOKE_CONTENT


class Transaction(BaseModel):
    """
    Base transaction structure.
    
    All transactions include:
    - Unique ID (hash of transaction data)
    - Type (register identity, publish content, revoke content)
    - Sender address
    - Payload (type-specific data)
    - Timestamp
    - Digital signature
    """
    
    tx_id: str = Field(description="Transaction ID (SHA256 hash)")
    tx_type: TransactionType = Field(description="Transaction type")
    sender: str = Field(description="Sender's address (40 hex chars)")
    payload: Dict[str, Any] = Field(description="Transaction-specific data")
    timestamp: float = Field(description="Unix timestamp")
    signature: str = Field(description="Hex-encoded signature")
    
    @field_validator('sender')
    @classmethod
    def validate_address(cls, v):
        """Validate address format"""
        if not isinstance(v, str) or len(v) != 40:
            raise ValueError("Address must be 40 hex characters")
        try:
            int(v, 16)
        except ValueError:
            raise ValueError("Address must be valid hex string")
        return v
    
    @field_validator('signature')
    @classmethod
    def validate_signature(cls, v):
        """Validate signature format"""
        if not isinstance(v, str) or len(v) != 128:  # 64 bytes = 128 hex chars
            raise ValueError("Signature must be 128 hex characters")
        return v
    
    def compute_hash(self) -> str:
        """
        Compute transaction hash.
        
        Hash includes: type, sender, payload, timestamp
        (Signature is NOT included in the hash)
        
        Returns:
            str: SHA256 hash of transaction data
        """
        # Create deterministic string representation
        # tx_type is already a string due to use_enum_values=True
        data = f"{self.tx_type}:{self.sender}:{self.payload}:{self.timestamp}"
        return hash_string(data)
    
    def verify_signature(self, public_key_hex: str) -> bool:
        """
        Verify transaction signature.
        
        Args:
            public_key_hex: Hex-encoded public key of sender
        
        Returns:
            bool: True if signature is valid
        """
        try:
            # Reconstruct the signed message
            message = f"{self.tx_type.value}:{self.sender}:{self.payload}:{self.timestamp}"
            message_bytes = message.encode('utf-8')
            
            # Convert hex signature to bytes
            signature_bytes = bytes.fromhex(self.signature)
            
            # Verify signature
            return verify_signature_standalone(public_key_hex, signature_bytes, message_bytes)
            
        except Exception as e:
            logger.error(f"Signature verification failed: {e}")
            return False
    
    def validate(self, known_public_keys: Optional[Dict[str, str]] = None) -> bool:
        """
        Validate transaction.
        
        Checks:
        1. Transaction ID matches computed hash
        2. Timestamp is reasonable (not too far in future/past)
        3. Payload is valid for transaction type
        4. Signature is valid (if public key is provided)
        
        Args:
            known_public_keys: Dict mapping addresses to public keys
        
        Returns:
            bool: True if transaction is valid
        
        Raises:
            InvalidTransactionError: If validation fails
        """
        # Check transaction ID
        expected_id = self.compute_hash()
        if self.tx_id != expected_id:
            raise InvalidTransactionError(f"Invalid tx_id: expected {expected_id}, got {self.tx_id}")
        
        # Check timestamp (reject if more than 1 hour in the future)
        current_time = time.time()
        if self.timestamp > current_time + 3600:
            raise InvalidTransactionError(f"Timestamp too far in future: {self.timestamp}")
        
        # Validate payload based on type
        self._validate_payload()
        
        # Verify signature if we have the public key
        if known_public_keys and self.sender in known_public_keys:
            public_key = known_public_keys[self.sender]
            if not self.verify_signature(public_key):
                raise InvalidTransactionError(f"Invalid signature for tx {self.tx_id}")
        
        return True
    
    def _validate_payload(self) -> None:
        """
        Validate payload based on transaction type.
        
        Raises:
            InvalidTransactionError: If payload is invalid
        """
        if self.tx_type == TransactionType.REGISTER_IDENTITY:
            # Payload should have: public_key, metadata (optional)
            if "public_key" not in self.payload:
                raise InvalidTransactionError("REGISTER_IDENTITY missing public_key")
            
        elif self.tx_type == TransactionType.PUBLISH_CONTENT:
            # Payload should have: content_hash, encrypted_metadata (optional)
            if "content_hash" not in self.payload:
                raise InvalidTransactionError("PUBLISH_CONTENT missing content_hash")
            
            # Validate hash format
            content_hash = self.payload["content_hash"]
            if not isinstance(content_hash, str) or len(content_hash) != 64:
                raise InvalidTransactionError("Invalid content_hash format")
            
        elif self.tx_type == TransactionType.REVOKE_CONTENT:
            # Payload should have: content_hash, reason_hash (optional)
            if "content_hash" not in self.payload:
                raise InvalidTransactionError("REVOKE_CONTENT missing content_hash")
    
    model_config = ConfigDict(use_enum_values=True)


def create_register_identity_tx(
    sender_address: str,
    public_key: str,
    signature: str,
    metadata: Optional[Dict[str, Any]] = None
) -> Transaction:
    """
    Create a REGISTER_IDENTITY transaction.
    
    Args:
        sender_address: Sender's address
        public_key: Hex-encoded public key
        signature: Hex-encoded signature
        metadata: Optional metadata
    
    Returns:
        Transaction: New transaction
    """
    payload = {
        "public_key": public_key,
        "metadata": metadata or {}
    }
    
    timestamp = time.time()
    
    # Create transaction without ID first
    tx_data = {
        "tx_id": "",  # Will be computed
        "tx_type": TransactionType.REGISTER_IDENTITY,
        "sender": sender_address,
        "payload": payload,
        "timestamp": timestamp,
        "signature": signature
    }
    
    # Compute ID
    temp_tx = Transaction(**tx_data)
    tx_data["tx_id"] = temp_tx.compute_hash()
    
    return Transaction(**tx_data)


def create_publish_content_tx(
    sender_address: str,
    content_hash: str,
    signature: str,
    encrypted_metadata: Optional[str] = None
) -> Transaction:
    """
    Create a PUBLISH_CONTENT transaction.
    
    Args:
        sender_address: Sender's address
        content_hash: SHA256 hash of content
        signature: Hex-encoded signature
        encrypted_metadata: Optional encrypted metadata
    
    Returns:
        Transaction: New transaction
    """
    payload = {
        "content_hash": content_hash,
        "encrypted_metadata": encrypted_metadata
    }
    
    timestamp = time.time()
    
    tx_data = {
        "tx_id": "",
        "tx_type": TransactionType.PUBLISH_CONTENT,
        "sender": sender_address,
        "payload": payload,
        "timestamp": timestamp,
        "signature": signature
    }
    
    temp_tx = Transaction(**tx_data)
    tx_data["tx_id"] = temp_tx.compute_hash()
    
    return Transaction(**tx_data)


def create_revoke_content_tx(
    sender_address: str,
    content_hash: str,
    signature: str,
    reason_hash: Optional[str] = None
) -> Transaction:
    """
    Create a REVOKE_CONTENT transaction.
    
    Args:
        sender_address: Sender's address
        content_hash: SHA256 hash of content to revoke
        signature: Hex-encoded signature
        reason_hash: Optional hash of revocation reason
    
    Returns:
        Transaction: New transaction
    """
    payload = {
        "content_hash": content_hash,
        "reason_hash": reason_hash
    }
    
    timestamp = time.time()
    
    tx_data = {
        "tx_id": "",
        "tx_type": TransactionType.REVOKE_CONTENT,
        "sender": sender_address,
        "payload": payload,
        "timestamp": timestamp,
        "signature": signature
    }
    
    temp_tx = Transaction(**tx_data)
    tx_data["tx_id"] = temp_tx.compute_hash()
    
    return Transaction(**tx_data)
