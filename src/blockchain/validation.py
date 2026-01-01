"""
Block and Transaction Validation
"""

import logging
import time
from typing import Dict

from src.blockchain.block import Block
from src.blockchain.transaction import Transaction
from src.core.exceptions import InvalidBlockError, InvalidTransactionError

logger = logging.getLogger(__name__)


def validate_transaction(tx: Transaction, known_public_keys: Dict[str, str]) -> bool:
    """
    Validate a transaction.
    
    Args:
        tx: Transaction to validate
        known_public_keys: Dict of address -> public_key
    
    Returns:
        bool: True if valid
    
    Raises:
        InvalidTransactionError: If validation fails
    """
    try:
        return tx.validate(known_public_keys)
    except Exception as e:
        logger.error(f"Transaction validation failed: {e}")
        raise


def validate_block(block: Block, previous_block: Block, known_public_keys: Dict[str, str]) -> bool:
    """
    Validate a block.
    
    Checks:
    1. Block index is sequential
    2. Previous hash matches
    3. Timestamp is reasonable
    4. Merkle root is correct
    5. All transactions are valid
    
    Args:
        block: Block to validate
        previous_block: Previous block in chain
        known_public_keys: Dict of address -> public_key
    
    Returns:
        bool: True if valid
    
    Raises:
        InvalidBlockError: If validation fails
    """
    # Check index is sequential
    if block.index != previous_block.index + 1:
        raise InvalidBlockError(
            f"Invalid block index: expected {previous_block.index + 1}, got {block.index}"
        )
    
    # Check previous hash
    if block.previous_hash != previous_block.compute_hash():
        raise InvalidBlockError("Invalid previous_hash")
    
    # Check timestamp (should be after previous block)
    if block.timestamp <= previous_block.timestamp:
        raise InvalidBlockError("Block timestamp not after previous block")
    
    # Check merkle root
    if not block.validate_merkle_root():
        raise InvalidBlockError("Invalid Merkle root")
    
    # Validate all transactions
    for tx in block.transactions:
        validate_transaction(tx, known_public_keys)
    
    logger.debug(f"Block {block.index} validated successfully")
    return True
