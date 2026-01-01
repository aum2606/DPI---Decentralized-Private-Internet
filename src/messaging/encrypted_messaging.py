"""
Encrypted Messaging System
"""
from dataclasses import dataclass, field
from typing import Optional, List
from datetime import datetime
from pathlib import Path
import json
import uuid
import logging

from ..crypto.identity import Identity
from ..crypto.encryption import encrypt_asymmetric, decrypt_asymmetric
from ..storage.local_db import LocalDB
from ..core.exceptions import CryptoError, StorageError

logger = logging.getLogger(__name__)


@dataclass
class Message:
    """Encrypted message structure"""
    msg_id: str
    sender_address: str
    recipient_address: str
    encrypted_content: str  # Base64 encoded encrypted content
    timestamp: float
    signature: str
    delivered: bool = False
    read: bool = False
    
    def to_dict(self) -> dict:
        return {
            "msg_id": self.msg_id,
            "sender_address": self.sender_address,
            "recipient_address": self.recipient_address,
            "encrypted_content": self.encrypted_content,
            "timestamp": self.timestamp,
            "signature": self.signature,
            "delivered": self.delivered,
            "read": self.read
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> 'Message':
        return cls(
            msg_id=data["msg_id"],
            sender_address=data["sender_address"],
            recipient_address=data["recipient_address"],
            encrypted_content=data["encrypted_content"],
            timestamp=data["timestamp"],
            signature=data["signature"],
            delivered=data.get("delivered", False),
            read=data.get("read", False)
        )


class MessageStore:
    """Storage for encrypted messages"""
    
    def __init__(self, db_path: Path):
        self.db = LocalDB(db_path)
    
    def save_message(self, message: Message, box: str = "inbox"):
        """Save message to inbox or outbox"""
        key = f"{box}:{message.msg_id}"
        self.db.put_json("messages", key, message.to_dict())
    
    def get_message(self, msg_id: str, box: str = "inbox") -> Optional[Message]:
        """Get message by ID"""
        key = f"{box}:{msg_id}"
        data = self.db.get_json("messages", key)
        if data:
            return Message.from_dict(data)
        return None
    
    def list_messages(self, box: str = "inbox", limit: int = 100) -> List[Message]:
        """List messages from inbox or outbox"""
        messages = []
        prefix = f"{box}:"
        
        for key, value in self.db.iterate("messages"):
            if key.startswith(prefix):
                if isinstance(value, dict):
                    messages.append(Message.from_dict(value))
                elif isinstance(value, (bytes, str)):
                    try:
                        data = json.loads(value) if isinstance(value, bytes) else json.loads(value)
                        messages.append(Message.from_dict(data))
                    except:
                        pass
                
                if len(messages) >= limit:
                    break
        
        # Sort by timestamp (newest first)
        messages.sort(key=lambda m: m.timestamp, reverse=True)
        return messages
    
    def mark_as_read(self, msg_id: str, box: str = "inbox"):
        """Mark message as read"""
        message = self.get_message(msg_id, box)
        if message:
            message.read = True
            self.save_message(message, box)
    
    def mark_as_delivered(self, msg_id: str):
        """Mark outbox message as delivered"""
        message = self.get_message(msg_id, "outbox")
        if message:
            message.delivered = True
            self.save_message(message, "outbox")
    
    def delete_message(self, msg_id:str, box: str = "inbox"):
        """Delete a message"""
        key = f"{box}:{msg_id}"
        self.db.delete("messages", key)
    
    def close(self):
        """Close database"""
        self.db.close()


class MessagingSystem:
    """End-to-end encrypted messaging"""
    
    def __init__(self, identity: Identity, db_path: Path):
        self.identity = identity
        self.store = MessageStore(db_path)
    
    def create_message(self, recipient_public_key: str, content: str) -> Message:
        """Create encrypted message"""
        try:
            # For simplicity, use the signing keys for encryption (not ideal but works)
            # Convert Ed25519 keys to X25519 for encryption
            from nacl.bindings import crypto_sign_ed25519_pk_to_curve25519, crypto_sign_ed25519_sk_to_curve25519
            
            # Convert recipient's Ed25519 public key to X25519 for encryption
            recipient_pk_bytes = bytes.fromhex(recipient_public_key)
            recipient_x25519_pk = crypto_sign_ed25519_pk_to_curve25519(recipient_pk_bytes)
            
            # Convert our Ed25519 private key to X25519
            sender_x25519_sk = crypto_sign_ed25519_sk_to_curve25519(self.identity._signing_key._signing_key)
            
            # Encrypt content
            encrypted = encrypt_asymmetric(
                content.encode(),
                recipient_x25519_pk,
                sender_x25519_sk
            )
            
            # Store encrypted content as hex string
            encrypted_hex = encrypted.hex()
            
            # Create message struct
            msg_id = str(uuid.uuid4())
            timestamp = datetime.now().timestamp()
            
            # Sign the message
            to_sign = f"{msg_id}:{self.identity.address}:{encrypted_hex}:{timestamp}"
            signature = self.identity.sign(to_sign.encode())
            
            # Derive recipient address from public key
            from ..crypto.hashing import hash_data
            recipient_address = hash_data(recipient_pk_bytes)[:40]
            
            message = Message(
                msg_id=msg_id,
                sender_address=self.identity.address,
                recipient_address=recipient_address,
                encrypted_content=encrypted_hex,
                timestamp=timestamp,
                signature=signature.hex()
            )
            
            # Save to outbox
            self.store.save_message(message, "outbox")
            
            return message
            
        except Exception as e:
            logger.error(f"Failed to create message: {e}")
            raise CryptoError(f"Message creation failed: {e}")
    
    def decrypt_message(self, message: Message, sender_public_key: bytes) -> str:
        """Decrypt received message
        
        Args:
            message: Message to decrypt
            sender_public_key: Sender's Ed25519 public key
        """
        try:
            from nacl.bindings import crypto_sign_ed25519_pk_to_curve25519, crypto_sign_ed25519_sk_to_curve25519
            
            # Convert hex to bytes
            encrypted_bytes = bytes.fromhex(message.encrypted_content)
            
            # Convert sender's Ed25519 public key to X25519
            sender_x25519_pk = crypto_sign_ed25519_pk_to_curve25519(sender_public_key)
            
            # Convert our Ed25519 private key to X25519
            recipient_x25519_sk = crypto_sign_ed25519_sk_to_curve25519(self.identity._signing_key._signing_key)
            
            # Decrypt content
            decrypted = decrypt_asymmetric(
                encrypted_bytes,
                sender_x25519_pk,
                recipient_x25519_sk
            )
            
            return decrypted.decode()
            
        except Exception as e:
            logger.error(f"Failed to decrypt message: {e}")
            raise CryptoError(f"Decryption failed: {e}")
    
    def receive_message(self, message: Message) -> bool:
        """Receive and store incoming message"""
        try:
            # Verify it's for us
            if message.recipient_address != self.identity.address:
                logger.warning(f"Message not for us: {message.recipient_address}")
                return False
            
            # TODO: Verify sender signature (would need sender's public key)
            
            # Save to inbox
            self.store.save_message(message, "inbox")
            logger.info(f"Received message from {message.sender_address}")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to receive message: {e}")
            return False
    
    def get_inbox(self, limit: int = 100) -> List[Message]:
        """Get inbox messages"""
        return self.store.list_messages("inbox", limit)
    
    def get_outbox(self, limit: int = 100) -> List[Message]:
        """Get outbox messages"""
        return self.store.list_messages("outbox", limit)
    
    def read_message(self, msg_id: str) -> Optional[str]:
        """Read and decrypt message"""
        message = self.store.get_message(msg_id, "inbox")
        if not message:
            return None
        
        # Decrypt
        content = self.decrypt_message(message)
        
        # Mark as read
        self.store.mark_as_read(msg_id, "inbox")
        
        return content
    
    def delete_message(self, msg_id: str, box: str = "inbox"):
        """Delete message"""
        self.store.delete_message(msg_id, box)
    
    def close(self):
        """Close message store"""
        self.store.close()
