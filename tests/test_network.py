"""
Network Tests
"""
from src.network.protocol import NetworkMessage, MessageType
from src.network.peer_manager import PeerManager
from src.network.node import P2PNode

def test_network_imports():
    """Test network module imports"""
    assert NetworkMessage is not None
    assert MessageType is not None
    assert PeerManager is not None
    assert P2PNode is not None
