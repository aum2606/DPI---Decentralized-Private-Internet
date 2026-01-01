"""
Constants for DPI

All protocol constants, magic numbers, and configuration defaults.
"""

# Protocol Version
PROTOCOL_VERSION = "0.1.0"

# Network Constants
DEFAULT_PORT = 8765
DEFAULT_HOST = "0.0.0.0"
MAX_PEERS = 50
PEER_TIMEOUT = 60  # seconds
CONNECTION_TIMEOUT = 10  # seconds
HANDSHAKE_TIMEOUT = 5  # seconds
MESSAGE_MAX_SIZE = 10 * 1024 * 1024  # 10 MB
PING_INTERVAL = 30  # seconds
PEER_EXCHANGE_INTERVAL = 60  # seconds

# Blockchain Constants
BLOCK_TIME = 10  # Target seconds between blocks
MAX_TRANSACTIONS_PER_BLOCK = 100
GENESIS_BLOCK_INDEX = 0
GENESIS_PREVIOUS_HASH = "0" * 64

# Cryptography Constants
KEY_SIZE = 32  # 256 bits
SIGNATURE_SIZE = 64  # Ed25519 signature size
ADDRESS_LENGTH = 40  # 40 hex characters (20 bytes)
HASH_ALGORITHM = "sha256"

# Storage Constants
DB_NAMESPACE_BLOCKS = "blocks"
DB_NAMESPACE_TXS = "txs"
DB_NAMESPACE_PEERS = "peers"
DB_NAMESPACE_CONTENT = "content"
DB_NAMESPACE_STATE = "state"

# Content Storage
CONTENT_SHARD_BITS = 2  # First 2 chars of hash for sharding
MAX_CONTENT_SIZE = 100 * 1024 * 1024  # 100 MB

# Message Types (for reference, actual enum in protocol.py)
MSG_HANDSHAKE = "handshake"
MSG_HANDSHAKE_ACK = "handshake_ack"
MSG_PING = "ping"
MSG_PONG = "pong"
MSG_PEER_REQUEST = "peer_request"
MSG_PEER_LIST = "peer_list"
MSG_TRANSACTION = "transaction"
MSG_BLOCK = "block"
MSG_BLOCK_REQUEST = "block_request"
MSG_CONTENT_ANNOUNCE = "content_announce"
MSG_CONTENT_REQUEST = "content_request"
MSG_CONTENT_RESPONSE = "content_response"
MSG_DIRECT_MESSAGE = "direct_message"

# Transaction Types
TX_REGISTER_IDENTITY = "register_identity"
TX_PUBLISH_CONTENT = "publish_content"
TX_REVOKE_CONTENT = "revoke_content"

# Consensus  
CONSENSUS_POA = "poa"  # Proof of Authority (MVP)
CONSENSUS_POS = "pos"  # Proof of Stake (future)

# Logging
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
LOG_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

# File Extensions
IDENTITY_FILE_EXT = ".key"
BLOCKCHAIN_FILE = "chain.dat"
DB_NAME = "dpi.db"

# Timeouts and Retry
MAX_RETRY_ATTEMPTS = 3
RETRY_DELAY = 1  # seconds
SYNC_TIMEOUT = 30  # seconds
BLOCK_SYNC_BATCH = 10  # Number of blocks to sync at once

# Reputation (simple scoring for MVP)
INITIAL_REPUTATION = 100
MIN_REPUTATION = 0
MAX_REPUTATION = 1000
REPUTATION_DECAY_RATE = 1  # Points lost per hour of inactivity

# DHT Constants (for future use)
DHT_K_BUCKET_SIZE = 20
DHT_ALPHA = 3  # Parallel lookups
DHT_REPLICATION = 3

# Cache Sizes
PEER_CACHE_SIZE = 1000
TRANSACTION_POOL_SIZE = 10000
BLOCK_CACHE_SIZE = 100
