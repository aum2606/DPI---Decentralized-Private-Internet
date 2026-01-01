"""
Consensus Mechanism - Proof of Authority (PoA) for MVP
"""

import logging
from typing import List

logger = logging.getLogger(__name__)


class Consensus:
    """
    Simple Proof of Authority consensus for MVP.
    
    Validators take turns creating blocks in round-robin fashion.
    """
    
    def __init__(self, validators: List[str]):
        """
        Initialize consensus with list of validators.
        
        Args:
            validators: List of validator addresses
        """
        self.validators = validators if validators else []
        logger.info(f"Consensus initialized with {len(self.validators)} validators")
    
    def is_valid_validator(self, address: str, block_index: int) -> bool:
        """
        Check if address is authorized validator for this block.
        
        Args:
            address: Validator address
            block_index: Block height
        
        Returns:
            bool: True if authorized
        """
        if not self.validators:
            # If no validators configured, any address is valid (single node mode)
            return True
        
        if address not in self.validators:
            return False
        
        # Round-robin: check if it's this validator's turn
        expected_validator = self.select_next_validator(block_index)
        return address == expected_validator
    
    def select_next_validator(self, block_index: int) -> str:
        """
        Select validator for given block index.
        
        Args:
            block_index: Block height
        
        Returns:
            str: Validator address
        """
        if not self.validators:
            raise ValueError("No validators configured")
        
        # Simple round-robin
        index = block_index % len(self.validators)
        return self.validators[index]
    
    def add_validator(self, address: str) -> None:
        """Add a new validator"""
        if address not in self.validators:
            self.validators.append(address)
            logger.info(f"Added validator: {address}")
    
    def validate_block(self, block, previous_block) -> bool:
        """
        Validate block according to PoA consensus rules.
        
        Args:
            block: Block to validate
            previous_block: Previous block in chain
        
        Returns:
            bool: True if block is valid
        """
        # Check validator is authorized
        if not self.is_valid_validator(block.validator, block.index):
            logger.error(f"Unauthorized validator: {block.validator}")
            return False
        
        # Check block index is sequential
        if block.index != previous_block.index + 1:
            logger.error(f"Non-sequential block index: {block.index}")
            return False
        
        # Check previous hash matches
        if block.previous_hash != previous_block.compute_hash():
            logger.error("Previous hash mismatch")
            return False
        
        return True
    
    def remove_validator(self, address: str) -> None:
        """Remove a validator"""
        if address in self.validators:
            self.validators.remove(address)
            logger.info(f"Removed validator: {address}")
