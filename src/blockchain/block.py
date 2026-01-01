"""
Block Structure

Defines the block structure for the DPI blockchain.
"""

import time
import logging
from typing import List, Dict, Any
from pydantic import BaseModel, Field, ConfigDict

from src.blockchain.transaction import Transaction
from src.crypto.hashing import hash_string, compute_merkle_root
from src.core.constants import GENESIS_BLOCK_INDEX, GENESIS_PREVIOUS_HASH

logger = logging.getLogger(__name__)


class Block(BaseModel):
    """
    Blockchain block structure.
    
    Each block contains:
    - Index (height in chain)
    - Timestamp
    - List of transactions
    - Previous block hash
    - Merkle root of transactions
    - Validator address
    - Signature from validator
    - Nonce (for future PoW compatibility)
    """
    
    index: int = Field(description="Block height/index")
    timestamp: float = Field(description="Unix timestamp")
    transactions: List[Transaction] = Field(default_factory=list, description="List of transactions")
    previous_hash: str = Field(description="Hash of previous block")
    merkle_root: str = Field(description="Merkle root of transactions")
    validator: str = Field(description="Address of block creator")
    signature: str = Field(default="", description="Validator's signature")
    nonce: int = Field(default=0, description="Nonce for PoW (future)")
    
    def compute_hash(self) -> str:
        """
        Compute block hash.
        
        Hash includes all block data except the signature.
        
        Returns:
            str: SHA256 hash of block
        """
        # Create deterministic string representation
        tx_hashes = [tx.tx_id for tx in self.transactions]
        data = (
            f"{self.index}:{self.timestamp}:{tx_hashes}:"
            f"{self.previous_hash}:{self.merkle_root}:"
            f"{self.validator}:{self.nonce}"
        )
        return hash_string(data)
    
    def compute_merkle_root(self) -> str:
        """
        Compute Merkle root of transactions.
        
        Returns:
            str: Merkle root hash
        """
        if not self.transactions:
            return "0" * 64  # Empty block has zero hash
        
        tx_hashes = [tx.tx_id for tx in self.transactions]
        return compute_merkle_root(tx_hashes)
    
    def validate_merkle_root(self) -> bool:
        """
        Validate that merkle_root matches transactions.
        
        Returns:
            bool: True if merkle root is correct
        """
        expected = self.compute_merkle_root()
        return self.merkle_root == expected
    
    @classmethod
    def create_genesis_block(cls, validator_address: str) -> 'Block':
        """
        Create the genesis block (first block in chain).
        
        Args:
            validator_address: Address of genesis validator
        
        Returns:
            Block: Genesis block
        """
        genesis = cls(
            index=GENESIS_BLOCK_INDEX,
            timestamp=time.time(),
            transactions=[],
            previous_hash=GENESIS_PREVIOUS_HASH,
            merkle_root="0" * 64,
            validator=validator_address,
            signature="",
            nonce=0
        )
        
        logger.info(f"Created genesis block: {genesis.compute_hash()[:8]}...")
        return genesis
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Convert block to dictionary.
        
        Returns:
            dict: Block data
        """
        return {
            "index": self.index,
            "timestamp": self.timestamp,
            "transactions": [tx.model_dump() for tx in self.transactions],
            "previous_hash": self.previous_hash,
            "merkle_root": self.merkle_root,
            "validator": self.validator,
            "signature": self.signature,
            "nonce": self.nonce,
            "hash": self.compute_hash()
        }
    
    model_config = ConfigDict(
        # Pydantic V2 handles serialization automatically
        # Custom serializers can be added via model_serializer if needed
    )
