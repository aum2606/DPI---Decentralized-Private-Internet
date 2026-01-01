# DPI Quick Start Guide

## 🚀 Getting Started with Your Decentralized Private Internet

### Step 1: Complete Setup (If Not Already Done)

The automated setup script is running. Once complete, you'll see:
```
✓ Setup complete!
```

If you need to run setup manually:
```bash
# Open WSL Ubuntu terminal
cd /mnt/c/Users/aumpa/OneDrive/Documents/dpi
bash setup_wsl.sh
```

### Step 2: Activate Virtual Environment

```bash
cd /mnt/c/Users/aumpa/OneDrive/Documents/dpi
source venv/bin/activate
```

You should see `(venv)` in your prompt.

### Step 3: Verify Installation

```bash
# Check DPI command is available
dpi --help

# Check version
dpi version

# Run all tests
pytest tests/ -v
```

Expected output:
```
tests/test_crypto.py::test_identity_creation PASSED
tests/test_crypto.py::test_signing PASSED
tests/test_crypto.py::test_encryption PASSED
tests/test_crypto.py::test_hashing PASSED
tests/test_blockchain.py::test_genesis_block PASSED
tests/test_blockchain.py::test_block_hash PASSED
tests/test_storage.py::test_local_db PASSED
```

### Step 4: Explore the Crypto System

```bash
# Start IPython (install if needed: pip install ipython)
ipython
```

```python
# In IPython:
from src.crypto.identity import Identity
from src.crypto.encryption import generate_symmetric_key, encrypt_symmetric, decrypt_symmetric
from src.crypto.hashing import hash_data

# Create a new identity
identity = Identity.create_new()
print(f"My Address: {identity.address}")
print(f"Public Key: {identity.public_key_hex}")

# Sign a message
message = b"Hello, Decentralized World!"
signature = identity.sign(message)
print(f"Signature: {signature.hex()}")

# Verify signature
is_valid = identity.verify(signature, message)
print(f"Signature Valid: {is_valid}")

# Save identity to file (password protected)
from pathlib import Path
identity.save_to_file(Path("data/identities/my_identity.key"), password="secure_password")

# Load identity back
loaded_identity = Identity.load_from_file(Path("data/identities/my_identity.key"), password="secure_password")
print(f"Loaded Address: {loaded_identity.address}")

# Encrypt some data
key = generate_symmetric_key()
plaintext = b"This is secret information"
ciphertext = encrypt_symmetric(plaintext, key)
print(f"Encrypted: {ciphertext[:32].hex()}...")

# Decrypt it back
decrypted = decrypt_symmetric(ciphertext, key)
print(f"Decrypted: {decrypted}")
```

### Step 5: Explore the Blockchain

```python
from src.blockchain.block import Block
from src.blockchain.transaction import Transaction, TransactionType, create_register_identity_tx
from src.blockchain.chain import Blockchain
from src.blockchain.consensus import Consensus
from src.crypto.identity import Identity
from pathlib import Path

# Create identity and consensus
identity = Identity.create_new()
consensus = Consensus([identity.address])

# Create blockchain
blockchain = Blockchain(Path("data"), consensus)
print(f"Chain Height: {blockchain.get_height()}")
print(f"Genesis Block: {blockchain.chain[0].compute_hash()[:16]}...")

# Create and add a transaction
message = f"register_identity:{identity.address}:{{'public_key': '{identity.public_key_hex}'}}:1234567890.0"
signature = identity.sign(message.encode('utf-8'))

tx = create_register_identity_tx(
    sender_address=identity.address,
    public_key=identity.public_key_hex,
    signature=signature.hex()
)

print(f"Transaction ID: {tx.tx_id[:16]}...")
blockchain.add_transaction(tx)

# Create a block
block = blockchain.create_block(identity)
if block:
    blockchain.add_block(block)
    print(f"Block {block.index} added! Hash: {block.compute_hash()[:16]}...")
    print(f"Chain Height: {blockchain.get_height()}")
```

### Step 6: Explore Content Storage

```python
from src.storage.content import ContentStore
from pathlib import Path

# Create content store
store = ContentStore(Path("data"))

# Store some content
content = b"This is my secret document that will be content-addressed!"
owner = identity.address

content_hash = store.store(content, owner)
print(f"Content Hash: {content_hash}")
print(f"Content stored at: data/content/{content_hash[:2]}/{content_hash}")

# Retrieve content
retrieved = store.retrieve(content_hash)
print(f"Retrieved: {retrieved}")
print(f"Match: {retrieved == content}")

# List all content
all_content = store.list_content()
print(f"Total content items: {len(all_content)}")

# List content by owner
my_content = store.list_content(owner=owner)
print(f"My content: {my_content}")
```

### Step 7: Explore the Database

```python
from src.storage.local_db import LocalDB
from pathlib import Path

# Open database
db = LocalDB(Path("data/db"))

# Store some data
db.put("mydata", "key1", b"value1")
db.put("mydata", "key2", b"value2")

# Retrieve data
value = db.get("mydata", "key1")
print(f"Retrieved: {value}")

# Store JSON
db.put_json("config", "settings", {"theme": "dark", "language": "en"})
settings = db.get_json("config", "settings")
print(f"Settings: {settings}")

# Iterate over namespace
print("All items in 'mydata':")
for key, value in db.iterate("mydata"):
    print(f"  {key}: {value}")

# Count items
count = db.count("mydata")
print(f"Total items: {count}")

db.close()
```

## 📚 Next Steps

### Learn More
- Read [`Readme.md`](file:///c:/Users/aumpa/OneDrive/Documents/dpi/Readme.md) for project overview
- Read [`claude.md`](file:///c:/Users/aumpa/OneDrive/Documents/dpi/claude.md) for detailed specifications
- Explore walkthrough for implementation details

### Extend the Project
1. Implement the network layer (WebSocket P2P)
2. Complete the messaging system
3. Build the full CLI interface
4. Add more tests
5. Create a web interface

### Run Tests with Coverage
```bash
pytest tests/ -v --cov=src --cov-report=html
# Open htmlcov/index.html in browser to see coverage report
```

### Code Quality Checks
```bash
# Format code
black src/ tests/ cli/

# Sort imports
isort src/ tests/ cli/

# Type checking
mypy src/
```

## 🐛 Troubleshooting

### Import Errors
If you get import errors, ensure you're in the virtual environment and have installed the package:
```bash
source venv/bin/activate
pip install -e .
```

### LevelDB Errors
If you get LevelDB errors, ensure it's installed:
```bash
sudo apt-get install libleveldb-dev
pip install --upgrade plyvel
```

### Permission Errors
Ensure data directory has correct permissions:
```bash
chmod 700 data/
chmod 700 data/identities/
```

## 🎉 Success!

You now have a working foundation for the Decentralized Private Internet!

**What works:**
- ✅ Cryptographic identities with Ed25519
- ✅ Symmetric and asymmetric encryption
- ✅ Content-addressed storage
- ✅ Blockchain with transactions and blocks
- ✅ Proof of Authority consensus
- ✅ LevelDB database
- ✅ Comprehensive test suite

**What's next:**
- ⏳ P2P networking
- ⏳ End-to-end encrypted messaging
- ⏳ Full CLI commands
- ⏳ Multi-node testing

Happy coding! 🚀
