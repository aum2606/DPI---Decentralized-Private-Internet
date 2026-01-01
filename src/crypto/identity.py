"""
Cryptographic Identity Management

This module handles creation, storage, and management of cryptographic identities.
Each identity consists of an Ed25519 keypair used for signing and verification.
"""

import os
import json
import logging
from pathlib import Path
from typing import Optional, Dict, Any
from hashlib import sha256

import nacl.signing
import nacl.encoding
import nacl.secret
import nacl.utils
from nacl.public import PrivateKey as X25519PrivateKey, PublicKey as X25519PublicKey

from src.core.exceptions import (
    InvalidSignatureError,
    InvalidKeyError,
    IdentityNotFoundError,
    IdentityAlreadyExistsError,
    CryptoException,
)
from src.core.constants import ADDRESS_LENGTH

logger = logging.getLogger(__name__)


class Identity:
    """
    Cryptographic identity for DPI nodes.
    
    An identity consists of:
    - Ed25519 keypair for signing/verification
    - Derived X25519 keypair for encryption
    - Address (SHA256 hash of public signing key)
    
    Private keys are encrypted when stored to disk.
    """
    
    def __init__(self, signing_key: nacl.signing.SigningKey):
        """
        Initialize identity from a signing key.
        
        Args:
            signing_key: Ed25519 signing key
        """
        self._signing_key = signing_key
        self._verify_key = signing_key.verify_key
        
        # Derive X25519 keys for encryption (converted from Ed25519)
        # This allows us to use the same keypair for both signing and encryption
        self._encryption_private_key = signing_key.to_curve25519_private_key()
        self._encryption_public_key = self._verify_key.to_curve25519_public_key()
        
        # Compute address from public key
        self._address = self._compute_address()
        
        logger.debug(f"Identity initialized with address: {self._address}")
    
    @property
    def address(self) -> str:
        """Get the identity address (40 hex characters)"""
        return self._address
    
    @property
    def public_key(self) -> bytes:
        """Get the Ed25519 public key (for verification)"""
        return bytes(self._verify_key)
    
    @property
    def public_key_hex(self) -> str:
        """Get the public key as hex string"""
        return self._verify_key.encode(encoder=nacl.encoding.HexEncoder).decode()
    
    @property
    def encryption_public_key(self) -> bytes:
        """Get the X25519 public key (for encryption)"""
        return bytes(self._encryption_public_key)
    
    def _compute_address(self) -> str:
        """
        Compute address from public key.
        
        Address = first 40 hex chars of SHA256(public_key)
        This is similar to Ethereum addresses.
        
        Returns:
            str: 40-character hex address
        """
        public_key_bytes = bytes(self._verify_key)
        hash_digest = sha256(public_key_bytes).hexdigest()
        return hash_digest[:ADDRESS_LENGTH]
    
    def sign(self, message: bytes) -> bytes:
        """
        Sign a message with the private key.
        
        Args:
            message: Message to sign
        
        Returns:
            bytes: 64-byte signature
        """
        try:
            signed = self._signing_key.sign(message)
            # Return just the signature, not message+signature
            return signed.signature
        except Exception as e:
            logger.error(f"Signing failed: {e}")
            raise CryptoException(f"Failed to sign message: {e}")
    
    def verify(self, signature: bytes, message: bytes) -> bool:
        """
        Verify a signature against a message.
        
        Args:
            signature: 64-byte signature
            message: Original message
        
        Returns:
            bool: True if signature is valid
        """
        try:
            self._verify_key.verify(message, signature)
            return True
        except nacl.exceptions.BadSignatureError:
            return False
        except Exception as e:
            logger.error(f"Verification error: {e}")
            return False
    
    def save_to_file(self, file_path: Path, password: str) -> None:
        """
        Save identity to encrypted file.
        
        The private key is encrypted with a password-derived key before storage.
        
        Args:
            file_path: Path to save the identity
            password: Password to encrypt the private key
        
        Raises:
            IdentityAlreadyExistsError: If file already exists
        """
        if file_path.exists():
            raise IdentityAlreadyExistsError(f"Identity file already exists: {file_path}")
        
        try:
            # Derive encryption key from password using Argon2id
            password_bytes = password.encode('utf-8')
            # Argon2id requires exactly 16 bytes for salt
            salt = nacl.utils.random(16)  # argon2id.SALTBYTES = 16
            
            # Use nacl's key derivation
            from nacl.pwhash import argon2id
            key = argon2id.kdf(
                nacl.secret.SecretBox.KEY_SIZE,
                password_bytes,
                salt,
                opslimit=argon2id.OPSLIMIT_INTERACTIVE,
                memlimit=argon2id.MEMLIMIT_INTERACTIVE
            )
            
            # Encrypt the private key
            box = nacl.secret.SecretBox(key)
            private_key_bytes = bytes(self._signing_key)
            encrypted_key = box.encrypt(private_key_bytes)
            
            # Create identity data
            identity_data = {
                "version": "1.0",
                "address": self._address,
                "public_key": self.public_key_hex,
                "salt": nacl.encoding.HexEncoder.encode(salt).decode(),
                "encrypted_private_key": nacl.encoding.HexEncoder.encode(encrypted_key).decode(),
            }
            
            # Write to file
            file_path.parent.mkdir(parents=True, exist_ok=True)
            with open(file_path, 'w') as f:
                json.dump(identity_data, f, indent=2)
            
            # Set restrictive permissions (owner only)
            os.chmod(file_path, 0o600)
            
            logger.info(f"Identity saved to: {file_path}")
            
        except Exception as e:
            logger.error(f"Failed to save identity: {e}")
            raise CryptoException(f"Failed to save identity: {e}")
    
    @classmethod
    def load_from_file(cls, file_path: Path, password: str) -> 'Identity':
        """
        Load identity from encrypted file.
        
        Args:
            file_path: Path to the identity file
            password: Password to decrypt the private key
        
        Returns:
            Identity: Loaded identity
        
        Raises:
            IdentityNotFoundError: If file doesn't exist
            InvalidKeyError: If password is wrong
        """
        if not file_path.exists():
            raise IdentityNotFoundError(f"Identity file not found: {file_path}")
        
        try:
            # Read identity data
            with open(file_path, 'r') as f:
                identity_data = json.load(f)
            
            # Extract encrypted key and salt
            salt = nacl.encoding.HexEncoder.decode(identity_data["salt"])
            encrypted_key = nacl.encoding.HexEncoder.decode(identity_data["encrypted_private_key"])
            
            # Derive key from password
            password_bytes = password.encode('utf-8')
            from nacl.pwhash import argon2id
            key = argon2id.kdf(
                nacl.secret.SecretBox.KEY_SIZE,
                password_bytes,
                salt,
                opslimit=argon2id.OPSLIMIT_INTERACTIVE,
                memlimit=argon2id.MEMLIMIT_INTERACTIVE
            )
            
            # Decrypt private key
            box = nacl.secret.SecretBox(key)
            private_key_bytes = box.decrypt(encrypted_key)
            
            # Create signing key
            signing_key = nacl.signing.SigningKey(private_key_bytes)
            
            logger.info(f"Identity loaded from: {file_path}")
            return cls(signing_key)
            
        except nacl.exceptions.CryptoError:
            raise InvalidKeyError("Invalid password or corrupted key file")
        except Exception as e:
            logger.error(f"Failed to load identity: {e}")
            raise CryptoException(f"Failed to load identity: {e}")
    
    @classmethod
    def create_new(cls) -> 'Identity':
        """
        Create a new identity with random keypair.
        
        Returns:
            Identity: New identity with fresh keypair
        """
        signing_key = nacl.signing.SigningKey.generate()
        logger.info("New identity created")
        return cls(signing_key)
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Export public identity information.
        
        NOTE: This does NOT include the private key!
        
        Returns:
            dict: Public identity data
        """
        return {
            "address": self._address,
            "public_key": self.public_key_hex,
            "encryption_public_key": nacl.encoding.HexEncoder.encode(
                self.encryption_public_key
            ).decode(),
        }
    
    @classmethod
    def from_public_key(cls, public_key_hex: str) -> 'Identity':
        """
        Create limited identity from public key (for verification only).
        
        This creates an identity that can only verify signatures,
        not sign new messages.
        
        Args:
            public_key_hex: Hex-encoded public key
        
        Returns:
            Identity: Read-only identity
        """
        try:
            verify_key = nacl.signing.VerifyKey(
                public_key_hex,
                encoder=nacl.encoding.HexEncoder
            )
            # Create a dummy signing key (can't be used for signing)
            # This is a bit of a hack, but allows reusing the Identity class
            signing_key = nacl.signing.SigningKey(b'\x00' * 32)
            identity = cls.__new__(cls)
            identity._signing_key = None  # Mark as read-only
            identity._verify_key = verify_key
            identity._encryption_public_key = verify_key.to_curve25519_public_key()
            identity._encryption_private_key = None
            identity._address = identity._compute_address()
            return identity
        except Exception as e:
            raise InvalidKeyError(f"Invalid public key: {e}")
    
    def can_sign(self) -> bool:
        """Check if this identity can sign messages"""
        return self._signing_key is not None
    
    def __repr__(self) -> str:
        return f"Identity(address={self._address[:8]}...)"


def verify_signature_standalone(
    public_key_hex: str,
    signature: bytes,
    message: bytes
) -> bool:
    """
    Verify a signature without creating an Identity object.
    
    Utility function for quick signature verification.
    
    Args:
        public_key_hex: Hex-encoded public key
        signature: Signature bytes
        message: Original message
    
    Returns:
        bool: True if signature is valid
    """
    try:
        verify_key = nacl.signing.VerifyKey(
            public_key_hex,
            encoder=nacl.encoding.HexEncoder
        )
        verify_key.verify(message, signature)
        return True
    except:
        return False
