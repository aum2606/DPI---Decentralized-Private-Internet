"""
Blockchain Chain Tests
"""

import pytest
import tempfile
from pathlib import Path
from src.blockchain.chain import Blockchain
from src.blockchain.block import Block
from src.blockchain.transaction import create_register_identity_tx
from src.blockchain.consensus import Consensus
from src.crypto.identity import Identity
from src.core.exceptions import BlockchainException, InvalidBlockError


def test_genesis_creation():
    """Test creating genesis block"""
    with tempfile.TemporaryDirectory() as tmpdir:
        consensus = Consensus(["a" * 40])
        blockchain = Blockchain(Path(tmpdir), consensus)
        
        # Initialize with genesis
        genesis = blockchain.initialize("a" * 40)
        
        assert genesis.index == 0
        assert blockchain.get_height() == 1
        assert blockchain.get_latest_block() == genesis


def test_cannot_initialize_twice():
    """Test that genesis can only be created once"""
    with tempfile.TemporaryDirectory() as tmpdir:
        consensus = Consensus(["a" * 40])
        blockchain = Blockchain(Path(tmpdir), consensus)
        
        blockchain.initialize("a" * 40)
        
        # Try to initialize again
        with pytest.raises(BlockchainException):
            blockchain.initialize("a" * 40)


def test_add_block():
    """Test adding a valid block to chain"""
    with tempfile.TemporaryDirectory() as tmpdir:
        identity = Identity.create_new()
        consensus = Consensus([identity.address])
        blockchain = Blockchain(Path(tmpdir), consensus)
        
        # Initialize
        genesis = blockchain.initialize(identity.address)
        
        # Add transaction
        msg = f"register_identity:{identity.address}:{{}}:{genesis.timestamp}"
        sig = identity.sign(msg.encode())
        tx = create_register_identity_tx(
            sender_address=identity.address,
            public_key=identity.public_key_hex,
            signature=sig.hex()
        )
        
        blockchain.add_transaction(tx)
        
        # Create and add block
        block = blockchain.create_block(identity)
        assert block is not None
        
        blockchain.add_block(block)
        
        assert blockchain.get_height() == 2
        assert len(blockchain.pending_transactions) == 0


def test_block_retrieval():
    """Test getting blocks by index and hash"""
    with tempfile.TemporaryDirectory() as tmpdir:
        identity = Identity.create_new()
        consensus = Consensus([identity.address])
        blockchain = Blockchain(Path(tmpdir), consensus)
        
        genesis = blockchain.initialize(identity.address)
        
        # Get by index
        block = blockchain.get_block(0)
        assert block == genesis
        
        # Get by hash
        genesis_hash = genesis.compute_hash()
        block = blockchain.get_block_by_hash(genesis_hash)
        assert block == genesis
        
        # Get non-existent
        assert blockchain.get_block(999) is None
        assert blockchain.get_block_by_hash("f" * 64) is None


def test_chain_validation():
    """Test validating chain integrity"""
    with tempfile.TemporaryDirectory() as tmpdir:
        identity = Identity.create_new()
        consensus = Consensus([identity.address])
        blockchain = Blockchain(Path(tmpdir), consensus)
        
        blockchain.initialize(identity.address)
        
        # Chain should be valid
        assert blockchain.validate_chain() is True


def test_pending_transactions():
    """Test transaction pool management"""
    with tempfile.TemporaryDirectory() as tmpdir:
        identity = Identity.create_new()
        consensus = Consensus([identity.address])
        blockchain = Blockchain(Path(tmpdir), consensus)
        
        blockchain.initialize(identity.address)
        
        # Create transactions
        for i in range(3):
            msg = f"register_identity:{identity.address}:{{}}: {i}"
            sig = identity.sign(msg.encode())
            tx = create_register_identity_tx(
                sender_address=identity.address,
                public_key=identity.public_key_hex,
                signature=sig.hex()
            )
            blockchain.add_transaction(tx)
        
        assert len(blockchain.pending_transactions) == 3
        
        # Create block (should clear pending)
        block = blockchain.create_block(identity)
        blockchain.add_block(block)
        
        assert len(blockchain.pending_transactions) == 0


def test_list_blocks():
    """Test block pagination"""
    with tempfile.TemporaryDirectory() as tmpdir:
        identity = Identity.create_new()
        consensus = Consensus([identity.address])
        blockchain = Blockchain(Path(tmpdir), consensus)
        
        blockchain.initialize(identity.address)
        
        # List blocks
        blocks = blockchain.list_blocks(start=0, limit=10)
        
        assert len(blocks) == 1
        assert blocks[0]["index"] == 0
        assert "hash" in blocks[0]
        assert "tx_count" in blocks[0]


def test_persistence():
    """Test blockchain persistence across restarts"""
    with tempfile.TemporaryDirectory() as tmpdir:
        identity = Identity.create_new()
        
        # Create blockchain and add data
        consensus1 = Consensus([identity.address])
        blockchain1 = Blockchain(Path(tmpdir), consensus1)
        genesis = blockchain1.initialize(identity.address)
        genesis_hash = genesis.compute_hash()
        blockchain1.close()
        
        # Reload blockchain
        consensus2 = Consensus([identity.address])
        blockchain2 = Blockchain(Path(tmpdir), consensus2)
        
        # Should have loaded genesis
        assert blockchain2.get_height() == 1
        reloaded_genesis = blockchain2.get_block(0)
        assert reloaded_genesis.compute_hash() == genesis_hash
        
        blockchain2.close()
