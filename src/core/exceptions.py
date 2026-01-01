"""
Custom Exceptions for DPI

Well-defined exception hierarchy for better error handling and debugging.
"""


class DPIException(Exception):
    """Base exception for all DPI-related errors"""
    pass


# ============================================================================
# Network Exceptions
# ============================================================================

class NetworkException(DPIException):
    """Base class for network-related errors"""
    pass


class PeerConnectionError(NetworkException):
    """Failed to connect to peer"""
    pass


class PeerTimeoutError(NetworkException):
    """Peer connection timed out"""
    pass


class HandshakeError(NetworkException):
    """Handshake with peer failed"""
    pass


class InvalidMessageError(NetworkException):
    """Received invalid or malformed message"""
    pass


class MessageRoutingError(NetworkException):
    """Failed to route message to destination"""
    pass


# Alias for compatibility
NetworkError = NetworkException


# ============================================================================
# Cryptography Exceptions
# ============================================================================

class CryptoException(DPIException):
    """Base class for cryptography-related errors"""
    pass


# Alias for compatibility
CryptoError = CryptoException


class InvalidSignatureError(CryptoException):
    """Signature verification failed"""
    pass


class EncryptionError(CryptoException):
    """Encryption operation failed"""
    pass


class DecryptionError(CryptoException):
    """Decryption operation failed"""
    pass


class InvalidKeyError(CryptoException):
    """Invalid cryptographic key"""
    pass


class IdentityNotFoundError(CryptoException):
    """Identity file not found"""
    pass


class IdentityAlreadyExistsError(CryptoException):
    """Identity already exists"""
    pass


# ============================================================================
# Blockchain Exceptions
# ============================================================================

class BlockchainException(DPIException):
    """Base class for blockchain-related errors"""
    pass


# Alias for compatibility
BlockchainError = BlockchainException


class InvalidBlockError(BlockchainException):
    """Block validation failed"""
    pass


class InvalidTransactionError(BlockchainException):
    """Transaction validation failed"""
    pass


class ChainValidationError(BlockchainException):
    """Blockchain integrity check failed"""
    pass


class GenesisBlockError(BlockchainException):
    """Error with genesis block"""
    pass


class ConsensusError(BlockchainException):
    """Consensus mechanism error"""
    pass


class UnauthorizedValidatorError(ConsensusError):
    """Node not authorized to validate blocks"""
    pass


class DuplicateTransactionError(BlockchainException):
    """Transaction already exists in chain or pool"""
    pass


# ============================================================================
# Storage Exceptions
# ============================================================================

class StorageException(DPIException):
    """Base class for storage-related errors"""
    pass


# Alias for compatibility
StorageError = StorageException


class ContentNotFoundError(StorageException):
    """Content not found in storage"""
    pass


class ContentAlreadyExistsError(StorageException):
    """Content already exists"""
    pass


class DatabaseError(StorageException):
    """Database operation failed"""
    pass


class CorruptedDataError(StorageException):
    """Data corruption detected"""
    pass


class InsufficientStorageError(StorageException):
    """Not enough storage space"""
    pass


# ============================================================================
# Messaging Exceptions
# ============================================================================

class MessagingException(DPIException):
    """Base class for messaging-related errors"""
    pass


class RecipientNotFoundError(MessagingException):
    """Message recipient not found or not registered"""
    pass


class MessageDeliveryError(MessagingException):
    """Failed to deliver message"""
    pass


class InvalidMessageFormatError(MessagingException):
    """Message format is invalid"""
    pass


# ============================================================================
# Configuration Exceptions
# ============================================================================

class ConfigurationException(DPIException):
    """Base class for configuration errors"""
    pass


class InvalidConfigError(ConfigurationException):
    """Configuration is invalid"""
    pass


class MissingConfigError(ConfigurationException):
    """Required configuration is missing"""
    pass


# ============================================================================
# Validation Exceptions
# ============================================================================

class ValidationException(DPIException):
    """Base class for validation errors"""
    pass


class InvalidAddressError(ValidationException):
    """Address format is invalid"""
    pass


class InvalidHashError(ValidationException):
    """Hash format is invalid"""
    pass


class InvalidTimestampError(ValidationException):
    """Timestamp is invalid or out of acceptable range"""
    pass
