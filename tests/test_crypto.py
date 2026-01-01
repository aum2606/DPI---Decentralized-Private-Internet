"""
Cryptography Tests
"""

import pytest
from src.crypto.identity import Identity
from src.crypto.encryption import generate_symmetric_key, encrypt_symmetric, decrypt_symmetric
from src.crypto.hashing import hash_data


def test_identity_creation():
    """Test identity creation"""
    identity = Identity.create_new()
    assert identity.address is not None
    assert len(identity.address) == 40


def test_signing():
    """Test signing"""
    identity = Identity.create_new()
    message = b"Hello"
    signature = identity.sign(message)
    assert len(signature) == 64
    assert identity.verify(signature, message)


def test_encryption():
    """Test encryption"""
    key = generate_symmetric_key()
    plaintext = b"Secret"
    ciphertext = encrypt_symmetric(plaintext, key)
    decrypted = decrypt_symmetric(ciphertext, key)
    assert decrypted == plaintext


def test_hashing():
    """Test hashing"""
    data = b"test"
    hash1 = hash_data(data)
    assert len(hash1) == 64
