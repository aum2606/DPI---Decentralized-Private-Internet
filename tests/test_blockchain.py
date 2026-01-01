"""
Blockchain Tests
"""

import pytest
from src.blockchain.block import Block


def test_genesis_block():
    """Test genesis block"""
    genesis = Block.create_genesis_block("a" * 40)
    assert genesis.index == 0
    assert len(genesis.compute_hash()) == 64
