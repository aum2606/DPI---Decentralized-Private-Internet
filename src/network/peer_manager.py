"""
Peer Connection Manager
"""
import asyncio
import websockets
from websockets.server import WebSocketServerProtocol
from websockets.client import WebSocketClientProtocol
from typing import Dict, Set, Optional, Callable
from pathlib import Path
import logging
from datetime import datetime
import uuid

from .protocol import NetworkMessage, MessageType, PeerInfo
from ..core.exceptions import NetworkError

logger = logging.getLogger(__name__)


class PeerConnection:
    """Manages a single peer connection"""
    
    def __init__(self, peer_id: str, websocket, is_outbound: bool = False):
        self.peer_id = peer_id
        self.websocket = websocket
        self.is_outbound = is_outbound
        self.connected_at = datetime.now()
        self.last_activity = datetime.now()
        
    async def send_message(self, message: NetworkMessage):
        """Send message to peer"""
        try:
            await self.websocket.send(message.to_json())
            self.last_activity = datetime.now()
        except Exception as e:
            logger.error(f"Failed to send message to {self.peer_id}: {e}")
            raise NetworkError(f"Send failed: {e}")
    
    async def receive_message(self) -> Optional[NetworkMessage]:
        """Receive message from peer"""
        try:
            data = await self.websocket.recv()
            self.last_activity = datetime.now()
            return NetworkMessage.from_json(data)
        except Exception as e:
            logger.error(f"Failed to receive from {self.peer_id}: {e}")
            return None
    
    async def close(self):
        """Close connection"""
        try:
            await self.websocket.close()
        except:
            pass


class PeerManager:
    """Manages all peer connections"""
    
    def __init__(self, node_id: str, max_peers: int = 50):
        self.node_id = node_id
        self.max_peers = max_peers
        self.peers: Dict[str, PeerConnection] = {}
        self.known_peers: Dict[str, PeerInfo] = {}
        self.message_handlers: Dict[MessageType, Callable] = {}
        
    def register_handler(self, msg_type: MessageType, handler: Callable):
        """Register message handler"""
        self.message_handlers[msg_type] = handler
    
    async def add_peer(self, peer_id: str, websocket, is_outbound: bool = False) -> bool:
        """Add new peer connection"""
        if len(self.peers) >= self.max_peers:
            logger.warning("Max peers reached")
            return False
        
        if peer_id in self.peers:
            logger.warning(f"Peer {peer_id} already connected")
            return False
        
        connection = PeerConnection(peer_id, websocket, is_outbound)
        self.peers[peer_id] = connection
        logger.info(f"Added peer: {peer_id} (total: {len(self.peers)})")
        
        return True
    
    async def remove_peer(self, peer_id: str):
        """Remove peer connection"""
        if peer_id in self.peers:
            await self.peers[peer_id].close()
            del self.peers[peer_id]
            logger.info(f"Removed peer: {peer_id} (remaining: {len(self.peers)})")
    
    async def send_to_peer(self, peer_id: str, message: NetworkMessage):
        """Send message to specific peer"""
        if peer_id not in self.peers:
            raise NetworkError(f"Peer {peer_id} not connected")
        
        await self.peers[peer_id].send_message(message)
    
    async def broadcast(self, message: NetworkMessage, exclude: Optional[Set[str]] = None):
        """Broadcast message to all peers"""
        exclude = exclude or set()
        
        for peer_id, connection in list(self.peers.items()):
            if peer_id not in exclude:
                try:
                    await connection.send_message(message)
                except Exception as e:
                    logger.error(f"Broadcast to {peer_id} failed: {e}")
    
    async def handle_peer_messages(self, peer_id: str):
        """Handle incoming messages from peer"""
        connection = self.peers.get(peer_id)
        if not connection:
            return
        
        try:
            while True:
                message = await connection.receive_message()
                if message is None:
                    break
                
                # Route to appropriate handler
                handler = self.message_handlers.get(message.msg_type)
                if handler:
                    try:
                        await handler(peer_id, message)
                    except Exception as e:
                        logger.error(f"Handler error for {message.msg_type}: {e}")
                else:
                    logger.warning(f"No handler for {message.msg_type}")
        
        except Exception as e:
            logger.error(f"Error handling peer {peer_id}: {e}")
        finally:
            await self.remove_peer(peer_id)
    
    def get_peer_count(self) -> int:
        """Get number of connected peers"""
        return len(self.peers)
    
    def get_peer_list(self) -> list:
        """Get list of connected peer IDs"""
        return list(self.peers.keys())
    
    def add_known_peer(self, peer_info: PeerInfo):
        """Add to known peers list"""
        self.known_peers[peer_info.peer_id] = peer_info
    
    def get_known_peers(self) -> list:
        """Get list of known peers"""
        return list(self.known_peers.values())
