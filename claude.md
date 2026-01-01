# CLAUDE.md - Decentralized Private Internet (DPI) Project

## Project Overview

You are building a **Decentralized Private Internet (DPI)** - a peer-to-peer network that enables anonymous, censorship-resistant information exchange using blockchain technology and modern cryptography.

**Primary Goals:**
- Users exchange information without central servers
- User identities remain private (cryptographic identities only)
- All communications are encrypted end-to-end
- Content is stored in a distributed manner
- Blockchain provides trust and immutability without revealing user data

---

## MVP Scope (What to Build First)

Build a minimal but functional version with these core features:

### Must Have (MVP)
1. **P2P Networking** - Nodes can discover and connect to each other
2. **Cryptographic Identity** - Users identified by public key, not real identity
3. **Basic Blockchain** - Simple chain for recording content hashes and identities
4. **Encrypted Messaging** - Send encrypted messages between nodes
5. **Content Storage** - Store and retrieve encrypted content by hash
6. **CLI Interface** - Command-line tool to interact with the network

### Not in MVP (Future Expansion)
- Zero-knowledge proofs
- Smart contracts
- Onion routing (multi-hop)
- Web GUI
- Mobile apps
- Token economics
- Advanced consensus (use simple PoA/PoS for MVP)

---

## Technology Stack

```
Python 3.11+
├── Networking: asyncio, aiohttp, websockets
├── Cryptography: cryptography, pynacl
├── Storage: leveldb (plyvel), sqlite3
├── Serialization: msgpack, pydantic
├── CLI: typer, rich
└── Testing: pytest, pytest-asyncio
```

### Required Packages (requirements.txt)
```
asyncio-dgram>=2.1.2
aiohttp>=3.9.0
websockets>=12.0
cryptography>=41.0.0
pynacl>=1.5.0
plyvel>=1.5.0
pydantic>=2.5.0
msgpack>=1.0.7
typer>=0.9.0
rich>=13.7.0
pytest>=7.4.0
pytest-asyncio>=0.21.0
```

---

## Project Structure

Create this exact structure:

```
dpi/
├── src/
│   ├── __init__.py
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py          # Configuration management
│   │   ├── constants.py       # Project constants
│   │   └── exceptions.py      # Custom exceptions
│   │
│   ├── crypto/
│   │   ├── __init__.py
│   │   ├── identity.py        # Cryptographic identity (keypairs)
│   │   ├── encryption.py      # Symmetric/asymmetric encryption
│   │   └── hashing.py         # Hashing utilities
│   │
│   ├── network/
│   │   ├── __init__.py
│   │   ├── node.py            # Main P2P node class
│   │   ├── peer.py            # Peer representation
│   │   ├── discovery.py       # Peer discovery mechanism
│   │   ├── protocol.py        # Message protocol definitions
│   │   └── transport.py       # Network transport layer
│   │
│   ├── blockchain/
│   │   ├── __init__.py
│   │   ├── block.py           # Block structure
│   │   ├── chain.py           # Blockchain management
│   │   ├── transaction.py     # Transaction types
│   │   ├── consensus.py       # Simple PoA consensus for MVP
│   │   └── validation.py      # Block/transaction validation
│   │
│   ├── storage/
│   │   ├── __init__.py
│   │   ├── content.py         # Content-addressed storage
│   │   ├── local_db.py        # Local database operations
│   │   └── dht.py             # Simple DHT implementation
│   │
│   ├── messaging/
│   │   ├── __init__.py
│   │   ├── message.py         # Message structures
│   │   └── handler.py         # Message handling logic
│   │
│   └── api/
│       ├── __init__.py
│       └── local.py           # Local API for CLI
│
├── cli/
│   ├── __init__.py
│   └── main.py                # CLI entry point
│
├── tests/
│   ├── __init__.py
│   ├── test_crypto.py
│   ├── test_network.py
│   ├── test_blockchain.py
│   └── test_storage.py
│
├── data/                      # Runtime data directory
│   └── .gitkeep
│
├── requirements.txt
├── setup.py
├── pyproject.toml
└── README.md
```

---

## Implementation Guide

### Phase 1: Core Infrastructure

#### 1.1 Configuration (src/core/config.py)
```python
# Implement a Config class using pydantic BaseSettings
# Key configurations:
# - NODE_HOST: str = "0.0.0.0"
# - NODE_PORT: int = 8765
# - DATA_DIR: Path = "./data"
# - BOOTSTRAP_NODES: List[str] = []
# - MAX_PEERS: int = 50
# - BLOCK_TIME: int = 10  # seconds
```

#### 1.2 Cryptographic Identity (src/crypto/identity.py)
```python
# Implement Identity class with:
# - Generate Ed25519 keypair on creation
# - Property: address (SHA256 hash of public key, first 40 chars)
# - Method: sign(message: bytes) -> bytes
# - Method: verify(signature: bytes, message: bytes) -> bool
# - Method: to_dict() -> dict (for serialization, PUBLIC KEY ONLY)
# - Class method: from_private_key(key_bytes) -> Identity
# - Save/load private key to/from file (encrypted with password)

# IMPORTANT: Private key should NEVER leave the local machine
# Address format: 40 character hex string (like Ethereum addresses)
```

#### 1.3 Encryption Utilities (src/crypto/encryption.py)
```python
# Implement:
# - encrypt_asymmetric(plaintext: bytes, recipient_public_key: bytes) -> bytes
#   Use X25519 key exchange + ChaCha20-Poly1305
# - decrypt_asymmetric(ciphertext: bytes, private_key: bytes) -> bytes
# - encrypt_symmetric(plaintext: bytes, key: bytes) -> bytes
# - decrypt_symmetric(ciphertext: bytes, key: bytes) -> bytes
# - generate_symmetric_key() -> bytes (32 bytes)

# Use PyNaCl (libsodium) for all crypto operations
```

---

### Phase 2: Networking Layer

#### 2.1 Protocol Messages (src/network/protocol.py)
```python
# Define message types as Pydantic models:

class MessageType(Enum):
    HANDSHAKE = "handshake"
    HANDSHAKE_ACK = "handshake_ack"
    PEER_LIST = "peer_list"
    PEER_REQUEST = "peer_request"
    CONTENT_ANNOUNCE = "content_announce"
    CONTENT_REQUEST = "content_request"
    CONTENT_RESPONSE = "content_response"
    DIRECT_MESSAGE = "direct_message"
    TRANSACTION = "transaction"
    BLOCK = "block"
    BLOCK_REQUEST = "block_request"
    PING = "ping"
    PONG = "pong"

class NetworkMessage(BaseModel):
    type: MessageType
    sender: str  # sender's address
    payload: dict
    timestamp: float
    signature: bytes  # signature of (type + payload + timestamp)
```

#### 2.2 Peer Management (src/network/peer.py)
```python
# Implement Peer class:
# - address: str (public key hash)
# - host: str
# - port: int
# - public_key: bytes
# - last_seen: float
# - is_connected: bool
# - connection: Optional[WebSocketConnection]

# Track peer reputation (simple score for MVP)
```

#### 2.3 Node Implementation (src/network/node.py)
```python
# Main Node class - the heart of the system
# 
# Attributes:
# - identity: Identity
# - peers: Dict[str, Peer]
# - blockchain: Blockchain
# - content_store: ContentStore
# - message_handlers: Dict[MessageType, Callable]
#
# Methods:
# - async start() - Start listening for connections
# - async stop() - Graceful shutdown
# - async connect_to_peer(host, port) - Outbound connection
# - async broadcast(message) - Send to all peers
# - async send_to_peer(address, message) - Send to specific peer
# - async handle_message(peer, message) - Route to appropriate handler
#
# Lifecycle:
# 1. Load or create identity
# 2. Load blockchain from disk
# 3. Start WebSocket server
# 4. Connect to bootstrap nodes
# 5. Request peer lists
# 6. Sync blockchain
# 7. Ready to send/receive
```

#### 2.4 Peer Discovery (src/network/discovery.py)
```python
# Simple discovery for MVP:
# - Bootstrap nodes (hardcoded or config)
# - Peer exchange (ask connected peers for their peers)
# - Periodic peer list requests
#
# Future: Implement Kademlia DHT for better discovery
```

---

### Phase 3: Blockchain Layer

#### 3.1 Transaction Types (src/blockchain/transaction.py)
```python
# Transaction types for MVP:

class TransactionType(Enum):
    REGISTER_IDENTITY = "register_identity"  # Register public key
    PUBLISH_CONTENT = "publish_content"      # Announce content hash
    REVOKE_CONTENT = "revoke_content"        # Mark content as revoked

class Transaction(BaseModel):
    tx_id: str  # SHA256 hash of transaction data
    tx_type: TransactionType
    sender: str  # Sender's address
    payload: dict
    timestamp: float
    signature: bytes
    
    # Payload schemas:
    # REGISTER_IDENTITY: {public_key: hex_string, metadata: {}}
    # PUBLISH_CONTENT: {content_hash: str, encrypted_metadata: bytes}
    # REVOKE_CONTENT: {content_hash: str, reason_hash: str}
```

#### 3.2 Block Structure (src/blockchain/block.py)
```python
class Block(BaseModel):
    index: int
    timestamp: float
    transactions: List[Transaction]
    previous_hash: str
    merkle_root: str
    validator: str  # Address of block creator
    signature: bytes
    nonce: int = 0  # For future PoW compatibility
    
    def compute_hash(self) -> str:
        # SHA256 of block data (excluding signature)
        
    def compute_merkle_root(self) -> str:
        # Merkle root of transaction hashes
```

#### 3.3 Blockchain Management (src/blockchain/chain.py)
```python
class Blockchain:
    def __init__(self, data_dir: Path):
        self.chain: List[Block] = []
        self.pending_transactions: List[Transaction] = []
        self.data_dir = data_dir
        
    def create_genesis_block(self) -> Block
    def add_transaction(self, tx: Transaction) -> bool
    def create_block(self, validator_identity: Identity) -> Block
    def add_block(self, block: Block) -> bool
    def validate_block(self, block: Block) -> bool
    def validate_chain(self) -> bool
    def get_balance(self, address: str) -> int  # For future tokens
    def save_to_disk(self)
    def load_from_disk(self)
    
    # State tracking:
    # - registered_identities: Set[str]
    # - published_content: Dict[str, ContentMetadata]
```

#### 3.4 Consensus (src/blockchain/consensus.py)
```python
# MVP: Simple Proof of Authority (PoA)
# - Designated validators take turns creating blocks
# - For single-node testing, the node validates its own blocks
# - For multi-node, implement simple round-robin

# Future: Implement proper PoS with staking

class Consensus:
    def __init__(self, validators: List[str]):
        self.validators = validators
        
    def is_valid_validator(self, address: str, block_index: int) -> bool:
        # Round-robin: validators[index % len(validators)]
        
    def select_next_validator(self, block_index: int) -> str
```

---

### Phase 4: Storage Layer

#### 4.1 Content-Addressed Storage (src/storage/content.py)
```python
class ContentStore:
    def __init__(self, data_dir: Path):
        self.data_dir = data_dir / "content"
        self.index: Dict[str, ContentMetadata] = {}
        
    def store(self, content: bytes, owner: str) -> str:
        """Store content, return content hash (address)"""
        content_hash = sha256(content).hexdigest()
        # Save to disk: data_dir/content/{hash[:2]}/{hash}
        # Update index
        return content_hash
        
    def retrieve(self, content_hash: str) -> Optional[bytes]:
        """Get content by hash"""
        
    def delete(self, content_hash: str, owner: str) -> bool:
        """Delete content (only owner can delete)"""
        
    def list_content(self, owner: Optional[str] = None) -> List[str]:
        """List content hashes, optionally filtered by owner"""
```

#### 4.2 Local Database (src/storage/local_db.py)
```python
# Use LevelDB for fast key-value storage
# Namespaces:
# - peers:{address} -> Peer data
# - blocks:{index} -> Block data  
# - txs:{tx_id} -> Transaction data
# - content:{hash} -> Content metadata
# - state:* -> Chain state

class LocalDB:
    def __init__(self, path: Path):
        self.db = plyvel.DB(str(path), create_if_missing=True)
        
    def get(self, namespace: str, key: str) -> Optional[bytes]
    def put(self, namespace: str, key: str, value: bytes)
    def delete(self, namespace: str, key: str)
    def iterate(self, namespace: str) -> Iterator[Tuple[str, bytes]]
```

---

### Phase 5: Messaging Layer

#### 5.1 Encrypted Messages (src/messaging/message.py)
```python
class DirectMessage(BaseModel):
    message_id: str
    sender: str  # Sender's address (can be anonymous)
    recipient: str  # Recipient's address
    encrypted_content: bytes  # Encrypted with recipient's public key
    timestamp: float
    signature: bytes  # Proves sender owns the sending address
    
    # Content structure (after decryption):
    # {
    #     "type": "text" | "file" | "content_ref",
    #     "body": str | bytes | content_hash,
    #     "metadata": {}
    # }
```

#### 5.2 Message Handler (src/messaging/handler.py)
```python
class MessageHandler:
    def __init__(self, node: 'Node'):
        self.node = node
        self.inbox: Dict[str, DirectMessage] = {}  # message_id -> message
        self.outbox: Dict[str, DirectMessage] = {}
        
    async def send_message(self, recipient: str, content: dict) -> str:
        """Encrypt and send message to recipient"""
        # 1. Get recipient's public key from blockchain
        # 2. Encrypt content
        # 3. Create DirectMessage
        # 4. Route to recipient (direct or via peers)
        
    async def receive_message(self, message: DirectMessage):
        """Handle incoming message"""
        # 1. Verify signature
        # 2. Decrypt content
        # 3. Store in inbox
        # 4. Notify (callback/event)
```

---

### Phase 6: CLI Interface

#### 6.1 CLI Commands (cli/main.py)
```python
# Use Typer for CLI with Rich for pretty output

Commands to implement:

# Identity Management
dpi identity create [--password]     # Create new identity
dpi identity show                    # Show current identity (address, public key)
dpi identity export [--file]         # Export public key
dpi identity list                    # List known identities

# Node Operations  
dpi node start [--port] [--bootstrap] # Start the node
dpi node status                       # Show node status
dpi node peers                        # List connected peers
dpi node connect <host:port>          # Connect to peer

# Blockchain
dpi chain status                      # Chain height, last block, etc.
dpi chain block <index>               # Show block details
dpi chain tx <tx_id>                  # Show transaction details

# Content
dpi content publish <file>            # Publish content
dpi content get <hash>                # Retrieve content
dpi content list                      # List published content
dpi content delete <hash>             # Delete content

# Messaging
dpi message send <address> <message>  # Send encrypted message
dpi message inbox                     # Show received messages
dpi message read <message_id>         # Read specific message
dpi message outbox                    # Show sent messages
```

---

## Implementation Order

Follow this order for smooth development:

```
1. src/core/* (config, constants, exceptions)
2. src/crypto/* (identity, encryption, hashing)
3. src/storage/local_db.py (database foundation)
4. src/blockchain/transaction.py
5. src/blockchain/block.py
6. src/blockchain/chain.py
7. src/blockchain/consensus.py
8. src/storage/content.py
9. src/network/protocol.py
10. src/network/peer.py
11. src/network/transport.py
12. src/network/discovery.py
13. src/network/node.py
14. src/messaging/*
15. cli/main.py
16. tests/*
```

---

## Code Standards

### Must Follow
- Use `async/await` for all I/O operations
- Type hints on all functions
- Docstrings on all public methods
- Pydantic models for all data structures
- Handle exceptions gracefully (never crash the node)
- Log important events (use Python logging)

### Naming Conventions
- Classes: PascalCase
- Functions/methods: snake_case
- Constants: UPPER_SNAKE_CASE
- Private methods: _prefixed

### Security Requirements
- NEVER log private keys
- NEVER transmit private keys
- Always validate signatures before trusting data
- Always encrypt sensitive data before storage
- Use constant-time comparison for signatures

---

## Testing Requirements

Write tests for:
1. **Crypto tests**: Key generation, signing, verification, encryption
2. **Blockchain tests**: Block creation, validation, chain integrity
3. **Network tests**: Message serialization, peer management
4. **Storage tests**: Content addressing, retrieval, deletion
5. **Integration tests**: Full node operation, multi-node scenarios

Run tests with: `pytest tests/ -v`

---

## Expansion Points

Design with these future features in mind:

1. **Onion Routing**: The message routing should be abstracted to allow multi-hop
2. **Smart Contracts**: Transaction types should be extensible
3. **Token Economy**: Block structure includes space for rewards
4. **Web Interface**: API layer is separate for easy HTTP wrapper
5. **Mobile**: Core logic is separate from transport for portability
6. **Zero-Knowledge Proofs**: Identity system allows for ZKP integration
7. **IPFS Integration**: Content storage abstraction allows swapping backends

---

## Quick Start for Development

```bash
# Create project
mkdir dpi && cd dpi

# Create virtual environment
python -m venv venv
source venv/bin/activate  # or `venv\Scripts\activate` on Windows

# Install dependencies
pip install -r requirements.txt

# Run tests
pytest tests/ -v

# Start a node
python -m cli.main node start --port 8765

# In another terminal, start second node and connect
python -m cli.main node start --port 8766 --bootstrap localhost:8765
```

---

## Common Pitfalls to Avoid

1. **Don't block the event loop** - Use `asyncio.to_thread()` for CPU-heavy operations
2. **Don't trust incoming data** - Always validate before processing
3. **Don't store plaintext secrets** - Encrypt private keys at rest
4. **Don't ignore network errors** - Implement retry logic and timeouts
5. **Don't forget cleanup** - Close connections and files properly
6. **Don't hardcode** - Use configuration for all tunables

---

## Success Criteria

MVP is complete when:
- [ ] Two nodes can discover and connect to each other
- [ ] Users can create and manage cryptographic identities
- [ ] Encrypted messages can be sent between nodes
- [ ] Content can be published, stored, and retrieved by hash
- [ ] Transactions are recorded on a synchronized blockchain
- [ ] All operations available via CLI
- [ ] Basic tests pass

---

## Questions to Ask Yourself

Before implementing each component:
1. How will this scale to 1000 nodes?
2. What happens if this component fails?
3. Can this leak private information?
4. Is this data structure efficient for the access patterns?
5. Can this be extended without breaking changes?

---

Good luck! Build incrementally, test frequently, and keep the architecture clean for future expansion.