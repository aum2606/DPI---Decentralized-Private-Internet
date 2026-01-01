"""
Encryption Utilities

Provides symmetric and asymmetric encryption functionality using NaCl/libsodium.
All encryption uses authenticated encryption (AEAD) to prevent tampering.
"""

import logging
from typing import Tuple

import nacl.utils
import nacl.secret
import nacl.public
import nacl.encoding
from nacl.public import PrivateKey, PublicKey, Box

from src.core.exceptions import EncryptionError, DecryptionError, InvalidKeyError
from src.core.constants import KEY_SIZE

logger = logging.getLogger(__name__)


def generate_symmetric_key() -> bytes:
    """
    Generate a random 256-bit symmetric key for ChaCha20-Poly1305.
    
    Returns:
        bytes: 32-byte random key
    """
    return nacl.utils.random(nacl.secret.SecretBox.KEY_SIZE)


def encrypt_symmetric(plaintext: bytes, key: bytes) -> bytes:
    """
    Encrypt data with a symmetric key using ChaCha20-Poly1305.
    
    This provides authenticated encryption - the ciphertext cannot be
    tampered with without detection.
    
    Args:
        plaintext: Data to encrypt
        key: 32-byte symmetric key
    
    Returns:
        bytes: Encrypted data (includes nonce)
    
    Raises:
        EncryptionError: If encryption fails
    """
    try:
        if len(key) != nacl.secret.SecretBox.KEY_SIZE:
            raise InvalidKeyError(
                f"Key must be {nacl.secret.SecretBox.KEY_SIZE} bytes, got {len(key)}"
            )
        
        box = nacl.secret.SecretBox(key)
        # encrypt() automatically generates a nonce and prepends it
        ciphertext = box.encrypt(plaintext)
        
        logger.debug(f"Encrypted {len(plaintext)} bytes to {len(ciphertext)} bytes")
        return ciphertext
        
    except Exception as e:
        logger.error(f"Symmetric encryption failed: {e}")
        raise EncryptionError(f"Symmetric encryption failed: {e}")


def decrypt_symmetric(ciphertext: bytes, key: bytes) -> bytes:
    """
    Decrypt data with a symmetric key.
    
    Args:
        ciphertext: Encrypted data (with nonce)
        key: 32-byte symmetric key
    
    Returns:
        bytes: Decrypted plaintext
    
    Raises:
        DecryptionError: If decryption fails or data is tampered
    """
    try:
        if len(key) != nacl.secret.SecretBox.KEY_SIZE:
            raise InvalidKeyError(
                f"Key must be {nacl.secret.SecretBox.KEY_SIZE} bytes, got {len(key)}"
            )
        
        box = nacl.secret.SecretBox(key)
        # decrypt() verifies authentication and extracts the nonce
        plaintext = box.decrypt(ciphertext)
        
        logger.debug(f"Decrypted {len(ciphertext)} bytes to {len(plaintext)} bytes")
        return plaintext
        
    except nacl.exceptions.CryptoError as e:
        logger.error(f"Symmetric decryption failed (data may be tampered): {e}")
        raise DecryptionError(f"Decryption failed: {e}")
    except Exception as e:
        logger.error(f"Symmetric decryption failed: {e}")
        raise DecryptionError(f"Decryption failed: {e}")


def encrypt_asymmetric(
    plaintext: bytes,
    recipient_public_key: bytes,
    sender_private_key: bytes
) -> bytes:
    """
    Encrypt data for a recipient using X25519 key exchange + ChaCha20-Poly1305.
    
    This creates a shared secret between sender and recipient, then uses
    symmetric encryption. Only the recipient's private key can decrypt.
    
    Args:
        plaintext: Data to encrypt
        recipient_public_key: Recipient's X25519 public key (32 bytes)
        sender_private_key: Sender's X25519 private key (32 bytes)
    
    Returns:
        bytes: Encrypted data (includes nonce)
    
    Raises:
        EncryptionError: If encryption fails
    """
    try:
        # Validate key sizes
        if len(recipient_public_key) != 32:
            raise InvalidKeyError(f"Public key must be 32 bytes, got {len(recipient_public_key)}")
        if len(sender_private_key) != 32:
            raise InvalidKeyError(f"Private key must be 32 bytes, got {len(sender_private_key)}")
        
        # Create key objects
        recipient_pk = PublicKey(recipient_public_key)
        sender_sk = PrivateKey(sender_private_key)
        
        # Create encryption box (shared secret derived from ECDH)
        box = Box(sender_sk, recipient_pk)
        
        # Encrypt with authenticated encryption
        ciphertext = box.encrypt(plaintext)
        
        logger.debug(f"Asymmetric encrypted {len(plaintext)} bytes to {len(ciphertext)} bytes")
        return ciphertext
        
    except Exception as e:
        logger.error(f"Asymmetric encryption failed: {e}")
        raise EncryptionError(f"Asymmetric encryption failed: {e}")


def decrypt_asymmetric(
    ciphertext: bytes,
    sender_public_key: bytes,
    recipient_private_key: bytes
) -> bytes:
    """
    Decrypt data using X25519 key exchange.
    
    Args:
        ciphertext: Encrypted data (with nonce)
        sender_public_key: Sender's X25519 public key (32 bytes)
        recipient_private_key: Recipient's X25519 private key (32 bytes)
    
    Returns:
        bytes: Decrypted plaintext
    
    Raises:
        DecryptionError: If decryption fails or data is tampered
    """
    try:
        # Validate key sizes
        if len(sender_public_key) != 32:
            raise InvalidKeyError(f"Public key must be 32 bytes, got {len(sender_public_key)}")
        if len(recipient_private_key) != 32:
            raise InvalidKeyError(f"Private key must be 32 bytes, got {len(recipient_private_key)}")
        
        # Create key objects
        sender_pk = PublicKey(sender_public_key)
        recipient_sk = PrivateKey(recipient_private_key)
        
        # Create decryption box (same shared secret from ECDH)
        box = Box(recipient_sk, sender_pk)
        
        # Decrypt and verify authentication
        plaintext = box.decrypt(ciphertext)
        
        logger.debug(f"Asymmetric decrypted {len(ciphertext)} bytes to {len(plaintext)} bytes")
        return plaintext
        
    except nacl.exceptions.CryptoError as e:
        logger.error(f"Asymmetric decryption failed (data may be tampered): {e}")
        raise DecryptionError(f"Decryption failed: {e}")
    except Exception as e:
        logger.error(f"Asymmetric decryption failed: {e}")
        raise DecryptionError(f"Decryption failed: {e}")


def encrypt_for_public_key(plaintext: bytes, public_key: bytes) -> Tuple[bytes, bytes]:
    """
    Encrypt data for a recipient using only their public key.
    
    This generates an ephemeral keypair, encrypts the data, and returns
    both the ciphertext and the ephemeral public key. The recipient can
    decrypt using their private key and the ephemeral public key.
    
    Args:
        plaintext: Data to encrypt
        public_key: Recipient's X25519 public key (32 bytes)
    
    Returns:
        Tuple[bytes, bytes]: (ciphertext, ephemeral_public_key)
    
    Raises:
        EncryptionError: If encryption fails
    """
    try:
        # Generate ephemeral keypair
        ephemeral_key = PrivateKey.generate()
        ephemeral_public = bytes(ephemeral_key.public_key)
        
        # Encrypt using ephemeral private key and recipient public key
        recipient_pk = PublicKey(public_key)
        box = Box(ephemeral_key, recipient_pk)
        ciphertext = box.encrypt(plaintext)
        
        logger.debug(f"Encrypted {len(plaintext)} bytes with ephemeral key")
        return ciphertext, ephemeral_public
        
    except Exception as e:
        logger.error(f"Ephemeral encryption failed: {e}")
        raise EncryptionError(f"Ephemeral encryption failed: {e}")


def decrypt_with_ephemeral_key(
    ciphertext: bytes,
    ephemeral_public_key: bytes,
    private_key: bytes
) -> bytes:
    """
    Decrypt data encrypted with an ephemeral key.
    
    Args:
        ciphertext: Encrypted data
        ephemeral_public_key: Sender's ephemeral public key
        private_key: Recipient's private key
    
    Returns:
        bytes: Decrypted plaintext
    
    Raises:
        DecryptionError: If decryption fails
    """
    try:
        ephemeral_pk = PublicKey(ephemeral_public_key)
        recipient_sk = PrivateKey(private_key)
        
        box = Box(recipient_sk, ephemeral_pk)
        plaintext = box.decrypt(ciphertext)
        
        logger.debug(f"Decrypted {len(ciphertext)} bytes with ephemeral key")
        return plaintext
        
    except nacl.exceptions.CryptoError as e:
        logger.error(f"Ephemeral decryption failed: {e}")
        raise DecryptionError(f"Decryption failed: {e}")
    except Exception as e:
        logger.error(f"Ephemeral decryption failed: {e}")
        raise DecryptionError(f"Decryption failed: {e}")


def constant_time_compare(a: bytes, b: bytes) -> bool:
    """
    Constant-time comparison to prevent timing attacks.
    
    Args:
        a: First bytes object
        b: Second bytes object
    
    Returns:
        bool: True if equal
    """
    return nacl.bindings.sodium_memcmp(a, b)
