"""
Hashing Utilities

Provides cryptographic hashing functions and Merkle tree implementation.
"""

import logging
from hashlib import sha256, sha3_256
from typing import List, Optional

from src.core.exceptions import InvalidHashError
from src.core.constants import HASH_ALGORITHM

logger = logging.getLogger(__name__)


def hash_data(data: bytes, algorithm: str = HASH_ALGORITHM) -> str:
    """
    Hash data using the specified algorithm.
    
    Args:
        data: Data to hash
        algorithm: Hash algorithm (default: sha256)
    
    Returns:
        str: Hex-encoded hash digest
    """
    if algorithm == "sha256":
        return sha256(data).hexdigest()
    elif algorithm == "sha3_256":
        return sha3_256(data).hexdigest()
    else:
        raise ValueError(f"Unsupported hash algorithm: {algorithm}")


def hash_string(text: str, algorithm: str = HASH_ALGORITHM) -> str:
    """
    Hash a string using the specified algorithm.
    
    Args:
        text: Text to hash
        algorithm: Hash algorithm (default: sha256)
    
    Returns:
        str: Hex-encoded hash digest
    """
    return hash_data(text.encode('utf-8'), algorithm)


def verify_hash(data: bytes, expected_hash: str, algorithm: str = HASH_ALGORITHM) -> bool:
    """
    Verify that data matches expected hash.
    
    Args:
        data: Data to verify
        expected_hash: Expected hash (hex string)
        algorithm: Hash algorithm (default: sha256)
    
    Returns:
        bool: True if hash matches
    """
    computed_hash = hash_data(data, algorithm)
    return computed_hash == expected_hash


def is_valid_hash(hash_str: str, expected_length: int = 64) -> bool:
    """
    Check if a string is a valid hash (hex string of correct length).
    
    Args:
        hash_str: Hash string to validate
        expected_length: Expected length (default: 64 for SHA256)
    
    Returns:
        bool: True if valid hash format
    """
    if not isinstance(hash_str, str):
        return False
    if len(hash_str) != expected_length:
        return False
    try:
        int(hash_str, 16)  # Check if valid hex
        return True
    except ValueError:
        return False


class MerkleTree:
    """
    Merkle Tree implementation for efficient verification of large datasets.
    
    A Merkle tree allows verifying that a specific item is part of a dataset
    without downloading the entire dataset.
    """
    
    def __init__(self, leaves: List[str]):
        """
        Initialize Merkle tree from leaf hashes.
        
        Args:
            leaves: List of leaf node hashes (hex strings)
        """
        if not leaves:
            raise ValueError("Cannot create Merkle tree with no leaves")
        
        self.leaves = leaves
        self.levels = []
        self.root = self._build_tree()
        
        logger.debug(f"Built Merkle tree with {len(leaves)} leaves, root: {self.root[:8]}...")
    
    def _build_tree(self) -> str:
        """
        Build the Merkle tree bottom-up.
        
        Returns:
            str: Root hash
        """
        current_level = self.leaves.copy()
        
        while len(current_level) > 1:
            self.levels.append(current_level)
            next_level = []
            
            # Process pairs of nodes
            for i in range(0, len(current_level), 2):
                left = current_level[i]
                
                # If odd number of nodes, duplicate the last one
                if i + 1 < len(current_level):
                    right = current_level[i + 1]
                else:
                    right = left
                
                # Hash the concatenation of left and right
                parent = self._hash_pair(left, right)
                next_level.append(parent)
            
            current_level = next_level
        
        # The last level has only the root
        self.levels.append(current_level)
        return current_level[0]
    
    def _hash_pair(self, left: str, right: str) -> str:
        """
        Hash a pair of nodes.
        
        Args:
            left: Left node hash
            right: Right node hash
        
        Returns:
            str: Combined hash
        """
        combined = left + right
        return hash_string(combined)
    
    def get_root(self) -> str:
        """Get the Merkle root hash"""
        return self.root
    
    def get_proof(self, index: int) -> List[tuple]:
        """
        Get Merkle proof for a leaf at given index.
        
        A Merkle proof allows verifying that a specific leaf is part of the tree
        without having the entire tree.
        
        Args:
            index: Index of the leaf
        
        Returns:
            List[tuple]: List of (hash, 'left'|'right') pairs
        
        Raises:
            IndexError: If index is invalid
        """
        if index < 0 or index >= len(self.leaves):
            raise IndexError(f"Index {index} out of range [0, {len(self.leaves)-1}]")
        
        proof = []
        current_index = index
        
        for level in self.levels[:-1]:  # Exclude root level
            # Determine if we need left or right sibling
            if current_index % 2 == 0:
                # We're on the left, need right sibling
                if current_index + 1 < len(level):
                    sibling = level[current_index + 1]
                    proof.append((sibling, 'right'))
                else:
                    # Odd number of nodes, duplicate ourselves
                    sibling = level[current_index]
                    proof.append((sibling, 'right'))
            else:
                # We're on the right, need left sibling
                sibling = level[current_index - 1]
                proof.append((sibling, 'left'))
            
            # Move up to parent level
            current_index = current_index // 2
        
        return proof
    
    @staticmethod
    def verify_proof(leaf_hash: str, proof: List[tuple], root: str) -> bool:
        """
        Verify a Merkle proof.
        
        Args:
            leaf_hash: Hash of the leaf being verified
            proof: List of (hash, 'left'|'right') pairs
            root: Expected root hash
        
        Returns:
            bool: True if proof is valid
        """
        current_hash = leaf_hash
        
        for sibling_hash, position in proof:
            if position == 'left':
                # Sibling is on the left
                combined = sibling_hash + current_hash
            else:
                # Sibling is on the right
                combined = current_hash + sibling_hash
            
            current_hash = hash_string(combined)
        
        return current_hash == root


def compute_merkle_root(hashes: List[str]) -> str:
    """
    Compute Merkle root from a list of hashes.
    
    Convenience function that creates a tree and returns the root.
    
    Args:
        hashes: List of hash strings
    
    Returns:
        str: Merkle root hash
    """
    if not hashes:
        # Empty tree has a zero hash
        return "0" * 64
    
    tree = MerkleTree(hashes)
    return tree.get_root()


def double_hash(data: bytes) -> str:
    """
    Double SHA256 hash (like Bitcoin).
    
    More resistant to certain attacks.
    
    Args:
        data: Data to hash
    
    Returns:
        str: Hex-encoded double hash
    """
    first_hash = sha256(data).digest()
    second_hash = sha256(first_hash).hexdigest()
    return second_hash
