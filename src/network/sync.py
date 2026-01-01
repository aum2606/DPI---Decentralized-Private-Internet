"""
Blockchain Synchronization
"""
import asyncio
import logging
from typing import Optional, List
from datetime import datetime
import uuid

from ..blockchain.chain import Blockchain
from ..blockchain.block import Block
from ..blockchain.transaction import Transaction
from ..network.protocol import NetworkMessage, MessageType
from ..network.node import P2PNode
from ..core.exceptions import BlockchainError

logger = logging.getLogger(__name__)


class BlockchainSync:
    """Handles blockchain synchronization between peers"""
    
    def __init__(self, blockchain: Blockchain, node: P2PNode):
        self.blockchain = blockchain
        self.node = node
        
        # Register sync message handlers
        self._register_handlers()
    
    def _register_handlers(self):
        """Register blockchain sync handlers"""
        self.node.register_handler(MessageType.CHAIN_REQUEST, self._handle_chain_request)
        self.node.register_handler(MessageType.CHAIN_RESPONSE, self._handle_chain_response)
        self.node.register_handler(MessageType.BLOCK_REQUEST, self._handle_block_request)
        self.node.register_handler(MessageType.BLOCK_RESPONSE, self._handle_block_response)
        self.node.register_handler(MessageType.NEW_BLOCK, self._handle_new_block)
        self.node.register_handler(MessageType.NEW_TRANSACTION, self._handle_new_transaction)
        self.node.register_handler(MessageType.TX_POOL_REQUEST, self._handle_tx_pool_request)
        self.node.register_handler(MessageType.TX_POOL_RESPONSE, self._handle_tx_pool_response)
    
    async def _handle_chain_request(self, peer_id: str, message: NetworkMessage):
        """Handle chain status request"""
        try:
            height = self.blockchain.get_height()
            latest_block = self.blockchain.get_latest_block()
            
            payload = {
                "height": height,
                "latest_hash": latest_block.compute_hash() if latest_block else None,
                "validator_address": self.blockchain.validator_address
            }
            
            await self.node.send_to_peer(peer_id, MessageType.CHAIN_RESPONSE, payload)
            
        except Exception as e:
            logger.error(f"Chain request error: {e}")
    
    async def _handle_chain_response(self, peer_id: str, message: NetworkMessage):
        """Handle chain status response"""
        try:
            peer_height = message.payload.get("height", 0)
            our_height = self.blockchain.get_height()
            
            logger.info(f"Peer {peer_id} height: {peer_height}, our height: {our_height}")
            
            # If peer has longer chain, request blocks
            if peer_height > our_height:
                await self._request_blocks_from_peer(peer_id, our_height, peer_height)
            
        except Exception as e:
            logger.error(f"Chain response error: {e}")
    
    async def _request_blocks_from_peer(self, peer_id: str, start: int, end: int):
        """Request block range from peer"""
        try:
            payload = {
                "start_index": start + 1,  # Request from next block
                "end_index": min(end, start + 10)  # Limit to 10 blocks at a time
            }
            
            await self.node.send_to_peer(peer_id, MessageType.BLOCK_REQUEST, payload)
            
        except Exception as e:
            logger.error(f"Block request error: {e}")
    
    async def _handle_block_request(self, peer_id: str, message: NetworkMessage):
        """Handle block range request"""
        try:
            start = message.payload.get("start_index", 0)
            end = message.payload.get("end_index", 0)
            
            blocks = []
            for i in range(start, end + 1):
                block = self.blockchain.get_block_by_index(i)
                if block:
                    blocks.append(block.to_dict())
                else:
                    break
            
            payload = {"blocks": blocks}
            await self.node.send_to_peer(peer_id, MessageType.BLOCK_RESPONSE, payload)
            
        except Exception as e:
            logger.error(f"Block request handler error: {e}")
    
    async def _handle_block_response(self, peer_id: str, message: NetworkMessage):
        """Handle block range response"""
        try:
            blocks_data = message.payload.get("blocks", [])
            
            for block_data in blocks_data:
                block = Block.from_dict(block_data)
                
                # Validate and add block
                if self.blockchain.validate_block(block):
                    self.blockchain.add_block(block)
                    logger.info(f"Added block {block.index} from peer {peer_id}")
                else:
                    logger.warning(f"Invalid block {block.index} from peer {peer_id}")
                    break
            
        except Exception as e:
            logger.error(f"Block response handler error: {e}")
    
    async def _handle_new_block(self, peer_id: str, message: NetworkMessage):
        """Handle newly mined block announcement"""
        try:
            block_data = message.payload.get("block")
            if not block_data:
                return
            
            block = Block.from_dict(block_data)
            
            # Validate and add block
            if self.blockchain.validate_block(block):
                self.blockchain.add_block(block)
                logger.info(f"Added new block {block.index} from peer {peer_id}")
                
                # Forward to other peers (exclude sender)
                await self.node.broadcast_message(
                    MessageType.NEW_BLOCK,
                    {"block": block_data}
                )
            else:
                logger.warning(f"Invalid new block from peer {peer_id}")
            
        except Exception as e:
            logger.error(f"New block handler error: {e}")
    
    async def _handle_new_transaction(self, peer_id: str, message: NetworkMessage):
        """Handle new transaction announcement"""
        try:
            tx_data = message.payload.get("transaction")
            if not tx_data:
                return
            
            tx = Transaction.from_dict(tx_data)
            
            # Add to pending transactions
            self.blockchain.add_pending_transaction(tx)
            logger.info(f"Added transaction {tx.tx_id[:16]} from peer {peer_id}")
            
            # Forward to other peers
            await self.node.broadcast_message(
                MessageType.NEW_TRANSACTION,
                {"transaction": tx_data}
            )
            
        except Exception as e:
            logger.error(f"New transaction handler error: {e}")
    
    async def _handle_tx_pool_request(self, peer_id: str, message: NetworkMessage):
        """Handle transaction pool request"""
        try:
            pending = self.blockchain.get_pending_transactions()
            tx_list = [tx.to_dict() for tx in pending]
            
            payload = {"transactions": tx_list}
            await self.node.send_to_peer(peer_id, MessageType.TX_POOL_RESPONSE, payload)
            
        except Exception as e:
            logger.error(f"TX pool request error: {e}")
    
    async def _handle_tx_pool_response(self, peer_id: str, message: NetworkMessage):
        """Handle transaction pool response"""
        try:
            tx_list = message.payload.get("transactions", [])
            
            for tx_data in tx_list:
                tx = Transaction.from_dict(tx_data)
                self.blockchain.add_pending_transaction(tx)
            
            logger.info(f"Received {len(tx_list)} pending transactions from {peer_id}")
            
        except Exception as e:
            logger.error(f"TX pool response error: {e}")
    
    async def broadcast_new_block(self, block: Block):
        """Broadcast newly created block"""
        try:
            await self.node.broadcast_message(
                MessageType.NEW_BLOCK,
                {"block": block.to_dict()}
            )
        except Exception as e:
            logger.error(f"Failed to broadcast block: {e}")
    
    async def broadcast_transaction(self, tx: Transaction):
        """Broadcast new transaction"""
        try:
            await self.node.broadcast_message(
                MessageType.NEW_TRANSACTION,
                {"transaction": tx.to_dict()}
            )
        except Exception as e:
            logger.error(f"Failed to broadcast transaction: {e}")
    
    async def sync_with_network(self):
        """Initiate sync with all peers"""
        try:
            # Request chain status from all peers
            await self.node.broadcast_message(
                MessageType.CHAIN_REQUEST,
                {"timestamp": datetime.now().timestamp()}
            )
            
            # Request transaction pools
            await self.node.broadcast_message(
                MessageType.TX_POOL_REQUEST,
                {"timestamp": datetime.now().timestamp()}
            )
            
        except Exception as e:
            logger.error(f"Sync failed: {e}")
