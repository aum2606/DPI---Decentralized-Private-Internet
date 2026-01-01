"""
Blockchain Chain Management

This module implements the blockchain chain management system that maintains
the complete blockchain, validates blocks, and manages transactions.
"""

import json
import logging
from pathlib import Path
from typing import Optional, List, Dict, Any

from src.blockchain.block import Block
from src.blockchain.transaction import Transaction
from src.blockchain.consensus import Consensus
from src.blockchain.validation import validate_block, validate_transaction
from src.storage.local_db import LocalDB
from src.core.exceptions import BlockchainException, InvalidBlockError
from src.crypto.identity import Identity

logger = logging.getLogger(__name__)


class Blockchain:
    """
    Blockchain chain management.
    
    Maintains the complete blockchain, validates blocks, and manages transactions.
    Uses LevelDB for persistent storage.
    """
    
    def __init__(self, data_dir: Path, consensus: Consensus):
        """
        Initialize blockchain.
        
        Args:
            data_dir: Base data directory
            consensus: Consensus mechanism
        """
        self.data_dir = data_dir
        self.consensus = consensus
        
        # Initialize database
        db_path = data_dir / "blockchain_db"
        self.db = LocalDB(db_path)
        
        # In-memory chain (loaded from disk)
        self.chain: List[Block] = []
        
        # Pending transactions (not yet in a block)
        self.pending_transactions: List[Transaction] = []
        
        # Load existing chain from database
        self._load_chain()
        
        logger.info(f"Blockchain initialized with {len(self.chain)} blocks")
    
    def initialize(self, validator_address: str) -> Block:
        """
        Initialize blockchain with genesis block if it doesn't exist.
        
        Args:
            validator_address: Address of genesis validator
        
        Returns:
            Block: Genesis block
        
        Raises:
            BlockchainException: If genesis already exists
        """
        if len(self.chain) > 0:
            raise BlockchainException("Blockchain already initialized")
        
        # Create genesis block
        genesis = Block.create_genesis_block(validator_address)
        
        # Add to chain
        self.chain.append(genesis)
        
        # Save to database
        self._save_block(genesis)
        self.db.put_json("metadata", "height", len(self.chain))
        
        logger.info(f"Genesis block created: {genesis.compute_hash()[:16]}...")
        return genesis
    
    def add_block(self, block: Block) -> bool:
        """
        Add validated block to chain.
        
        Args:
            block: Block to add
        
        Returns:
            bool: True if block was added
        
        Raises:
            InvalidBlockError: If block is invalid
        """
        try:
            # Validate block
            if len(self.chain) == 0:
                raise InvalidBlockError("Cannot add block to uninitialized chain")
            
            # Check block index
            expected_index = len(self.chain)
            if block.index != expected_index:
                raise InvalidBlockError(f"Invalid block index: expected {expected_index}, got {block.index}")
            
            # Check previous hash
            latest_block = self.get_latest_block()
            expected_prev_hash = latest_block.compute_hash()
            if block.previous_hash != expected_prev_hash:
                raise InvalidBlockError(f"Invalid previous hash")
            
            # Validate with consensus
            if not self.consensus.validate_block(block, latest_block):
                raise InvalidBlockError("Block failed consensus validation")
            
            # Validate Merkle root
            if not block.validate_merkle_root():
                raise InvalidBlockError("Invalid Merkle root")
            
            # Add to chain
            self.chain.append(block)
            
            # Save to database
            self._save_block(block)
            self.db.put_json("metadata", "height", len(self.chain))
            
            # Remove transactions from pending pool
            block_tx_ids = {tx.tx_id for tx in block.transactions}
            self.pending_transactions = [
                tx for tx in self.pending_transactions 
                if tx.tx_id not in block_tx_ids
            ]
            
            logger.info(f"Block {block.index} added to chain: {block.compute_hash()[:16]}...")
            return True
            
        except InvalidBlockError:
            raise
        except Exception as e:
            logger.error(f"Failed to add block: {e}")
            raise BlockchainException(f"Failed to add block: {e}")
    
    def get_block(self, index: int) -> Optional[Block]:
        """
        Get block by index.
        
        Args:
            index: Block index
        
        Returns:
            Block or None if not found
        """
        if 0 <= index < len(self.chain):
            return self.chain[index]
        return None
    
    def get_block_by_hash(self, block_hash: str) -> Optional[Block]:
        """
        Get block by hash.
        
        Args:
            block_hash: Block hash
        
        Returns:
            Block or None if not found
        """
        for block in self.chain:
            if block.compute_hash() == block_hash:
                return block
        return None
    
    def get_height(self) -> int:
        """
        Get current blockchain height.
        
        Returns:
            int: Number of blocks in chain
        """
        return len(self.chain)
    
    def get_latest_block(self) -> Optional[Block]:
        """
        Get most recent block.
        
        Returns:
            Block or None if chain is empty
        """
        if len(self.chain) > 0:
            return self.chain[-1]
        return None
    
    def list_blocks(self, start: int = 0, limit: int = 10) -> List[Dict[str, Any]]:
        """
        List blocks with pagination.
        
        Args:
            start: Starting index (default: 0)
            limit: Maximum number of blocks to return (default: 10)
        
        Returns:
            list: List of block data dictionaries
        """
        blocks = []
        end = min(start + limit, len(self.chain))
        
        for i in range(start, end):
            block = self.chain[i]
            blocks.append({
                "index": block.index,
                "hash": block.compute_hash(),
                "timestamp": block.timestamp,
                "validator": block.validator,
                "tx_count": len(block.transactions),
                "merkle_root": block.merkle_root
            })
        
        return blocks
    
    def add_transaction(self, tx: Transaction) -> bool:
        """
        Add transaction to pending pool.
        
        Args:
            tx: Transaction to add
        
        Returns:
            bool: True if transaction was added
        
        Raises:
            BlockchainException: If transaction is invalid
        """
        try:
            # Validate transaction
            # Note: Full validation with known_public_keys would require looking up
            # registered identities from previous blocks
            tx.validate(known_public_keys=None)
            
            # Check if already in pending pool
            if any(t.tx_id == tx.tx_id for t in self.pending_transactions):
                logger.debug(f"Transaction already in pending pool: {tx.tx_id[:16]}...")
                return False
            
            # Add to pending pool
            self.pending_transactions.append(tx)
            
            logger.info(f"Transaction added to pending pool: {tx.tx_id[:16]}...")
            return True
            
        except Exception as e:
            logger.error(f"Failed to add transaction: {e}")
            raise BlockchainException(f"Failed to add transaction: {e}")
    
    def create_block(self, validator_identity: Identity) -> Optional[Block]:
        """
        Create new block from pending transactions.
        
        Args:
            validator_identity: Identity of validator creating the block
        
        Returns:
            Block: New block or None if no pending transactions
        """
        if len(self.pending_transactions) == 0:
            logger.debug("No pending transactions to create block")
            return None
        
        if len(self.chain) == 0:
            raise BlockchainException("Chain not initialized")
        
        # Get latest block
        latest_block = self.get_latest_block()
        
        # Compute Merkle root
        import time
        new_block = Block(
            index=len(self.chain),
            timestamp=time.time(),
            transactions=self.pending_transactions.copy(),
            previous_hash=latest_block.compute_hash(),
            merkle_root="",  # Will be computed
            validator=validator_identity.address,
            signature="",  # Will be signed
            nonce=0
        )
        
        # Compute Merkle root
        new_block.merkle_root = new_block.compute_merkle_root()
        
        # Sign block
        block_data = new_block.compute_hash().encode('utf-8')
        signature = validator_identity.sign(block_data)
        new_block.signature = signature.hex()
        
        logger.info(f"Block created with {len(self.pending_transactions)} transactions")
        return new_block
    
    def validate_chain(self) -> bool:
        """
        Validate entire blockchain integrity.
        
        Returns:
            bool: True if chain is valid
        """
        for i in range(1, len(self.chain)):
            current_block = self.chain[i]
            previous_block = self.chain[i - 1]
            
            # Validate previous hash
            if current_block.previous_hash != previous_block.compute_hash():
                logger.error(f"Invalid previous hash at block {i}")
                return False
            
            # Validate Merkle root
            if not current_block.validate_merkle_root():
                logger.error(f"Invalid Merkle root at block {i}")
                return False
            
            # Validate with consensus
            if not self.consensus.validate_block(current_block, previous_block):
                logger.error(f"Block {i} failed consensus validation")
                return False
        
        logger.info("Blockchain validation: OK")
        return True
    
    def _save_block(self, block: Block) -> None:
        """Save block to database"""
        block_data = block.model_dump()
        self.db.put_json("blocks", str(block.index), block_data)
    
    def _load_chain(self) -> None:
        """Load blockchain from database"""
        try:
            # Get chain height
            height = self.db.get_json("metadata", "height")
            if height is None:
                logger.info("No existing blockchain found")
                return
            
            # Load blocks
            for i in range(height):
                block_data = self.db.get_json("blocks", str(i))
                if block_data is None:
                    logger.warning(f"Block {i} not found in database")
                    break
                
                block = Block(**block_data)
                self.chain.append(block)
            
            logger.info(f"Loaded {len(self.chain)} blocks from database")
            
        except Exception as e:
            logger.error(f"Failed to load blockchain: {e}")
            self.chain = []
    
    def close(self) -> None:
        """Close database connection"""
        self.db.close()
