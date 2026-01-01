"""
WebSocket P2P Node
"""
import asyncio
import websockets
from websockets.server import serve
from typing import Optional, Callable
import logging
from pathlib import Path
import uuid
from datetime import datetime

from .protocol import NetworkMessage, MessageType, PeerInfo
from .peer_manager import PeerManager
from ..core.exceptions import NetworkError

logger = logging.getLogger(__name__)


class P2PNode:
    """P2P Network Node"""
    
    def __init__(self, node_id: str, host: str = "0.0.0.0", port: int = 8765):
        self.node_id = node_id
        self.host = host
        self.port = port
        self.peer_manager = PeerManager(node_id)
        self.server = None
        self.running = False
        
        # Register default message handlers
        self._register_default_handlers()
    
    def _register_default_handlers(self):
        """Register default protocol handlers"""
        self.peer_manager.register_handler(MessageType.PING, self._handle_ping)
        self.peer_manager.register_handler(MessageType.PONG, self._handle_pong)
        self.peer_manager.register_handler(MessageType.PEER_REQUEST, self._handle_peer_request)
        self.peer_manager.register_handler(MessageType.PEER_RESPONSE, self._handle_peer_response)
    
    async def _handle_ping(self, peer_id: str, message: NetworkMessage):
        """Handle PING message"""
        pong = NetworkMessage(
            msg_type=MessageType.PONG,
            sender_id=self.node_id,
            timestamp=datetime.now().timestamp(),
            msg_id=str(uuid.uuid4()),
            payload={"reply_to": message.msg_id}
        )
        await self.peer_manager.send_to_peer(peer_id, pong)
    
    async def _handle_pong(self, peer_id: str, message: NetworkMessage):
        """Handle PONG message"""
        logger.debug(f"Received PONG from {peer_id}")
    
    async def _handle_peer_request(self, peer_id: str, message: NetworkMessage):
        """Handle peer list request"""
        known_peers = [p.to_dict() for p in self.peer_manager.get_known_peers()]
        
        response = NetworkMessage(
            msg_type=MessageType.PEER_RESPONSE,
            sender_id=self.node_id,
            timestamp=datetime.now().timestamp(),
            msg_id=str(uuid.uuid4()),
            payload={"peers": known_peers}
        )
        await self.peer_manager.send_to_peer(peer_id, response)
    
    async def _handle_peer_response(self, peer_id: str, message: NetworkMessage):
        """Handle peer list response"""
        peers = message.payload.get("peers", [])
        for peer_data in peers:
            peer_info = PeerInfo.from_dict(peer_data)
            self.peer_manager.add_known_peer(peer_info)
        
        logger.info(f"Received {len(peers)} peers from {peer_id}")
    
    async def _handle_connection(self, websocket, path):
        """Handle incoming WebSocket connection"""
        peer_id = None
        
        try:
            # Wait for initial handshake message
            handshake_data = await websocket.recv()
            handshake = NetworkMessage.from_json(handshake_data)
            
            peer_id = handshake.sender_id
            logger.info(f"New connection from {peer_id}")
            
            # Add peer
            if await self.peer_manager.add_peer(peer_id, websocket, is_outbound=False):
                # Send handshake response
                response = NetworkMessage(
                    msg_type=MessageType.PONG,
                    sender_id=self.node_id,
                    timestamp=datetime.now().timestamp(),
                    msg_id=str(uuid.uuid4()),
                    payload={"status": "connected"}
                )
                await websocket.send(response.to_json())
                
                # Start handling messages
                await self.peer_manager.handle_peer_messages(peer_id)
            
        except Exception as e:
            logger.error(f"Connection error: {e}")
        finally:
            if peer_id:
                await self.peer_manager.remove_peer(peer_id)
    
    async def start_server(self):
        """Start WebSocket server"""
        try:
            self.server = await serve(self._handle_connection, self.host, self.port)
            self.running = True
            logger.info(f"P2P server started on {self.host}:{self.port}")
            
            # Keep server running
            await asyncio.Future()  # run forever
            
        except Exception as e:
            logger.error(f"Server error: {e}")
            raise NetworkError(f"Failed to start server: {e}")
    
    async def connect_to_peer(self, address: str) -> bool:
        """Connect to a peer"""
        try:
            uri = f"ws://{address}"
            logger.info(f"Connecting to {uri}")
            
            websocket = await websockets.connect(uri)
            
            # Send handshake
            handshake = NetworkMessage(
                msg_type=MessageType.PING,
                sender_id=self.node_id,
                timestamp=datetime.now().timestamp(),
                msg_id=str(uuid.uuid4()),
                payload={"action": "handshake"}
            )
            await websocket.send(handshake.to_json())
            
            # Wait for response
            response_data = await websocket.recv()
            response = NetworkMessage.from_json(response_data)
            
            peer_id = response.sender_id
            
            # Add peer
            if await self.peer_manager.add_peer(peer_id, websocket, is_outbound=True):
                # Add to known peers
                peer_info = PeerInfo(peer_id=peer_id, address=address)
                self.peer_manager.add_known_peer(peer_info)
                
                # Start handling messages in background
                asyncio.create_task(self.peer_manager.handle_peer_messages(peer_id))
                
                logger.info(f"Connected to peer {peer_id}")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Failed to connect to {address}: {e}")
            return False
    
    async def broadcast_message(self, msg_type: MessageType, payload: dict):
        """Broadcast message to all peers"""
        message = NetworkMessage(
            msg_type=msg_type,
            sender_id=self.node_id,
            timestamp=datetime.now().timestamp(),
            msg_id=str(uuid.uuid4()),
            payload=payload
        )
        await self.peer_manager.broadcast(message)
    
    async def send_to_peer(self, peer_id: str, msg_type: MessageType, payload: dict):
        """Send message to specific peer"""
        message = NetworkMessage(
            msg_type=msg_type,
            sender_id=self.node_id,
            timestamp=datetime.now().timestamp(),
            msg_id=str(uuid.uuid4()),
            payload=payload
        )
        await self.peer_manager.send_to_peer(peer_id, message)
    
    def register_handler(self, msg_type: MessageType, handler: Callable):
        """Register custom message handler"""
        self.peer_manager.register_handler(msg_type, handler)
    
    async def stop(self):
        """Stop the node"""
        self.running = False
        if self.server:
            self.server.close()
            await self.server.wait_closed()
        
        # Close all peer connections
        for peer_id in list(self.peer_manager.peers.keys()):
            await self.peer_manager.remove_peer(peer_id)
        
        logger.info("P2P node stopped")
    
    def get_status(self) -> dict:
        """Get node status"""
        return {
            "node_id": self.node_id,
            "address": f"{self.host}:{self.port}",
            "running": self.running,
            "peer_count": self.peer_manager.get_peer_count(),
            "known_peers": len(self.peer_manager.known_peers)
        }
