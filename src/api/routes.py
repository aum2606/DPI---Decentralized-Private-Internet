"""
DPI Web Dashboard - API Routes

REST API endpoints for the Decentralized Private Internet dashboard.
"""

import json
import logging
from pathlib import Path
from flask import Blueprint, request, jsonify, current_app

from src.crypto.identity import Identity
from src.storage.content import ContentStore
from src.blockchain.chain import Blockchain
from src.blockchain.consensus import Consensus
from src.messaging.encrypted_messaging import MessagingSystem

logger = logging.getLogger(__name__)

# Create API blueprint
api_bp = Blueprint('api', __name__)


# ==================== Helper Functions ====================

def get_data_dir() -> Path:
    """Get the data directory from app config."""
    return Path(current_app.config['DATA_DIR'])


def get_identities_dir() -> Path:
    """Get the identities directory."""
    return get_data_dir() / "identities"


# ==================== Status Endpoints ====================

@api_bp.route('/status', methods=['GET'])
def get_status():
    """Get system status overview."""
    try:
        data_dir = get_data_dir()
        identities_dir = get_identities_dir()
        
        # Count identities
        identity_count = 0
        if identities_dir.exists():
            identity_count = len(list(identities_dir.glob("*.json")))
        
        # Count content
        content_count = 0
        content_dir = data_dir / "content"
        if content_dir.exists():
            for subdir in content_dir.iterdir():
                if subdir.is_dir():
                    content_count += len([f for f in subdir.iterdir() if not f.name.endswith('.meta')])
        
        # Get blockchain status
        chain_height = 0
        chain_initialized = False
        try:
            consensus = Consensus([])
            blockchain = Blockchain(data_dir, consensus)
            chain_height = blockchain.get_height()
            chain_initialized = chain_height > 0
            blockchain.close()
        except Exception:
            pass
        
        return jsonify({
            'status': 'online',
            'version': '0.1.0',
            'identities': identity_count,
            'content': content_count,
            'chain': {
                'initialized': chain_initialized,
                'height': chain_height
            },
            'node': {
                'running': False,  # TODO: Check actual node status
                'peers': 0
            }
        })
    except Exception as e:
        logger.error(f"Status error: {e}")
        return jsonify({'error': str(e)}), 500


# ==================== Identity Endpoints ====================

@api_bp.route('/identity', methods=['GET'])
def list_identities():
    """List all identities."""
    try:
        identities_dir = get_identities_dir()
        identities = []
        
        if identities_dir.exists():
            for identity_file in identities_dir.glob("*.json"):
                name = identity_file.stem
                # Read public info from file
                try:
                    with open(identity_file, 'r') as f:
                        data = json.load(f)
                        identities.append({
                            'name': name,
                            'address': data.get('address', 'N/A'),
                            'public_key': data.get('public_key', 'N/A')[:32] + '...' if data.get('public_key') else 'N/A'
                        })
                except Exception:
                    identities.append({'name': name, 'address': 'Error reading', 'public_key': 'N/A'})
        
        return jsonify({'identities': identities})
    except Exception as e:
        logger.error(f"List identities error: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/identity', methods=['POST'])
def create_identity():
    """Create a new identity."""
    try:
        data = request.get_json()
        name = data.get('name')
        password = data.get('password')
        
        if not name or not password:
            return jsonify({'error': 'Name and password are required'}), 400
        
        identities_dir = get_identities_dir()
        identities_dir.mkdir(parents=True, exist_ok=True)
        
        identity_file = identities_dir / f"{name}.json"
        if identity_file.exists():
            return jsonify({'error': f'Identity "{name}" already exists'}), 400
        
        # Create new identity
        identity = Identity.create_new()
        identity.save_to_file(identity_file, password)
        
        return jsonify({
            'success': True,
            'name': name,
            'address': identity.address,
            'public_key': identity.public_key_hex
        })
    except Exception as e:
        logger.error(f"Create identity error: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/identity/<name>', methods=['GET'])
def get_identity(name):
    """Get identity details."""
    try:
        password = request.args.get('password')
        identities_dir = get_identities_dir()
        identity_file = identities_dir / f"{name}.json"
        
        if not identity_file.exists():
            return jsonify({'error': f'Identity "{name}" not found'}), 404
        
        # Read public info
        with open(identity_file, 'r') as f:
            data = json.load(f)
        
        result = {
            'name': name,
            'address': data.get('address', 'N/A'),
            'public_key': data.get('public_key', 'N/A'),
            'encryption_public_key': data.get('encryption_public_key', 'N/A')
        }
        
        # If password provided, verify it works
        if password:
            try:
                Identity.load_from_file(identity_file, password)
                result['verified'] = True
            except Exception:
                result['verified'] = False
        
        return jsonify(result)
    except Exception as e:
        logger.error(f"Get identity error: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/identity/<name>', methods=['DELETE'])
def delete_identity(name):
    """Delete an identity."""
    try:
        identities_dir = get_identities_dir()
        identity_file = identities_dir / f"{name}.json"
        
        if not identity_file.exists():
            return jsonify({'error': f'Identity "{name}" not found'}), 404
        
        identity_file.unlink()
        return jsonify({'success': True, 'message': f'Identity "{name}" deleted'})
    except Exception as e:
        logger.error(f"Delete identity error: {e}")
        return jsonify({'error': str(e)}), 500


# ==================== Content Endpoints ====================

@api_bp.route('/content', methods=['GET'])
def list_content():
    """List all stored content."""
    try:
        data_dir = get_data_dir()
        store = ContentStore(data_dir)
        
        owner = request.args.get('owner')
        content_list = store.list_content(owner=owner)
        
        return jsonify({'content': content_list})
    except Exception as e:
        logger.error(f"List content error: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/content', methods=['POST'])
def publish_content():
    """Publish new content."""
    try:
        data_dir = get_data_dir()
        identities_dir = get_identities_dir()
        
        # Get form data
        identity_name = request.form.get('identity', 'default')
        password = request.form.get('password')
        
        if not password:
            return jsonify({'error': 'Password is required'}), 400
        
        # Load identity
        identity_file = identities_dir / f"{identity_name}.json"
        if not identity_file.exists():
            return jsonify({'error': f'Identity "{identity_name}" not found'}), 404
        
        try:
            identity = Identity.load_from_file(identity_file, password)
        except Exception:
            return jsonify({'error': 'Invalid password'}), 401
        
        # Handle file upload or text content
        if 'file' in request.files:
            file = request.files['file']
            content_bytes = file.read()
        elif request.form.get('content'):
            content_bytes = request.form.get('content').encode('utf-8')
        else:
            return jsonify({'error': 'File or content is required'}), 400
        
        # Store content
        store = ContentStore(data_dir)
        content_hash = store.store(content_bytes, identity.address)
        
        return jsonify({
            'success': True,
            'hash': content_hash,
            'size': len(content_bytes)
        })
    except Exception as e:
        logger.error(f"Publish content error: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/content/<content_hash>', methods=['GET'])
def get_content(content_hash):
    """Retrieve content by hash."""
    try:
        data_dir = get_data_dir()
        store = ContentStore(data_dir)
        
        if not store.exists(content_hash):
            return jsonify({'error': 'Content not found'}), 404
        
        content = store.retrieve(content_hash)
        metadata = store.get_metadata(content_hash)
        
        # Try to decode as text
        try:
            text = content.decode('utf-8')
            return jsonify({
                'hash': content_hash,
                'content': text,
                'metadata': metadata,
                'is_text': True
            })
        except UnicodeDecodeError:
            # Binary content
            import base64
            return jsonify({
                'hash': content_hash,
                'content': base64.b64encode(content).decode('ascii'),
                'metadata': metadata,
                'is_text': False
            })
    except Exception as e:
        logger.error(f"Get content error: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/content/<content_hash>', methods=['DELETE'])
def delete_content(content_hash):
    """Delete content by hash."""
    try:
        data = request.get_json()
        identity_name = data.get('identity', 'default')
        password = data.get('password')
        
        if not password:
            return jsonify({'error': 'Password is required'}), 400
        
        data_dir = get_data_dir()
        identities_dir = get_identities_dir()
        
        # Load identity
        identity_file = identities_dir / f"{identity_name}.json"
        if not identity_file.exists():
            return jsonify({'error': f'Identity "{identity_name}" not found'}), 404
        
        try:
            identity = Identity.load_from_file(identity_file, password)
        except Exception:
            return jsonify({'error': 'Invalid password'}), 401
        
        # Remove content
        store = ContentStore(data_dir)
        if store.remove(content_hash, identity.address):
            return jsonify({'success': True, 'message': 'Content deleted'})
        else:
            return jsonify({'error': 'Not authorized to delete this content'}), 403
    except Exception as e:
        logger.error(f"Delete content error: {e}")
        return jsonify({'error': str(e)}), 500


# ==================== Blockchain Endpoints ====================

@api_bp.route('/chain', methods=['GET'])
def get_chain_status():
    """Get blockchain status."""
    try:
        data_dir = get_data_dir()
        consensus = Consensus([])
        blockchain = Blockchain(data_dir, consensus)
        
        height = blockchain.get_height()
        latest_block = blockchain.get_latest_block()
        
        result = {
            'initialized': height > 0,
            'height': height,
            'pending_transactions': len(blockchain.pending_transactions),
            'validators': consensus.validators
        }
        
        if latest_block:
            result['latest_block'] = {
                'index': latest_block.index,
                'hash': latest_block.hash[:16] + '...',
                'timestamp': latest_block.timestamp,
                'transactions': len(latest_block.transactions)
            }
        
        blockchain.close()
        return jsonify(result)
    except Exception as e:
        logger.error(f"Chain status error: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/chain', methods=['POST'])
def init_chain():
    """Initialize blockchain with genesis block."""
    try:
        data = request.get_json()
        identity_name = data.get('identity', 'default')
        password = data.get('password')
        
        if not password:
            return jsonify({'error': 'Password is required'}), 400
        
        data_dir = get_data_dir()
        identities_dir = get_identities_dir()
        
        # Load identity
        identity_file = identities_dir / f"{identity_name}.json"
        if not identity_file.exists():
            return jsonify({'error': f'Identity "{identity_name}" not found'}), 404
        
        try:
            identity = Identity.load_from_file(identity_file, password)
        except Exception:
            return jsonify({'error': 'Invalid password'}), 401
        
        # Initialize blockchain
        consensus = Consensus([])
        blockchain = Blockchain(data_dir, consensus)
        
        if blockchain.get_height() > 0:
            blockchain.close()
            return jsonify({'error': 'Blockchain already initialized'}), 400
        
        genesis = blockchain.initialize(identity.address)
        blockchain.close()
        
        return jsonify({
            'success': True,
            'genesis': {
                'index': genesis.index,
                'hash': genesis.hash,
                'timestamp': genesis.timestamp
            }
        })
    except Exception as e:
        logger.error(f"Init chain error: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/chain/blocks', methods=['GET'])
def list_blocks():
    """List blockchain blocks."""
    try:
        data_dir = get_data_dir()
        start = int(request.args.get('start', 0))
        limit = int(request.args.get('limit', 10))
        
        consensus = Consensus([])
        blockchain = Blockchain(data_dir, consensus)
        
        blocks = blockchain.list_blocks(start=start, limit=limit)
        height = blockchain.get_height()
        
        blockchain.close()
        
        return jsonify({
            'blocks': blocks,
            'total': height,
            'start': start,
            'limit': limit
        })
    except Exception as e:
        logger.error(f"List blocks error: {e}")
        return jsonify({'error': str(e)}), 500


# ==================== Messaging Endpoints ====================

@api_bp.route('/messages', methods=['GET'])
def list_messages():
    """List messages."""
    try:
        data = request.args
        identity_name = data.get('identity', 'default')
        password = data.get('password')
        box = data.get('box', 'inbox')
        limit = int(data.get('limit', 20))
        
        if not password:
            return jsonify({'error': 'Password is required'}), 400
        
        data_dir = get_data_dir()
        identities_dir = get_identities_dir()
        
        # Load identity
        identity_file = identities_dir / f"{identity_name}.json"
        if not identity_file.exists():
            return jsonify({'error': f'Identity "{identity_name}" not found'}), 404
        
        try:
            identity = Identity.load_from_file(identity_file, password)
        except Exception:
            return jsonify({'error': 'Invalid password'}), 401
        
        # Get messages
        msg_db_path = data_dir / "messages" / identity.address
        messenger = MessagingSystem(identity, msg_db_path)
        
        if box == 'inbox':
            messages = messenger.get_inbox(limit=limit)
        else:
            messages = messenger.get_outbox(limit=limit)
        
        messenger.close()
        
        return jsonify({'messages': messages, 'box': box})
    except Exception as e:
        logger.error(f"List messages error: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/messages', methods=['POST'])
def send_message():
    """Send an encrypted message."""
    try:
        data = request.get_json()
        identity_name = data.get('identity', 'default')
        password = data.get('password')
        recipient_pubkey = data.get('recipient')
        content = data.get('content')
        
        if not password:
            return jsonify({'error': 'Password is required'}), 400
        if not recipient_pubkey:
            return jsonify({'error': 'Recipient public key is required'}), 400
        if not content:
            return jsonify({'error': 'Message content is required'}), 400
        
        data_dir = get_data_dir()
        identities_dir = get_identities_dir()
        
        # Load identity
        identity_file = identities_dir / f"{identity_name}.json"
        if not identity_file.exists():
            return jsonify({'error': f'Identity "{identity_name}" not found'}), 404
        
        try:
            identity = Identity.load_from_file(identity_file, password)
        except Exception:
            return jsonify({'error': 'Invalid password'}), 401
        
        # Send message using MessagingSystem
        msg_db_path = data_dir / "messages" / identity.address
        messenger = MessagingSystem(identity, msg_db_path)
        
        message = messenger.create_message(recipient_pubkey, content)
        messenger.close()
        
        return jsonify({
            'success': True,
            'message_id': message.msg_id
        })
    except Exception as e:
        logger.error(f"Send message error: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/messages/<msg_id>', methods=['GET'])
def read_message(msg_id):
    """Read and decrypt a message."""
    try:
        identity_name = request.args.get('identity', 'default')
        password = request.args.get('password')
        
        if not password:
            return jsonify({'error': 'Password is required'}), 400
        
        data_dir = get_data_dir()
        identities_dir = get_identities_dir()
        
        # Load identity
        identity_file = identities_dir / f"{identity_name}.json"
        if not identity_file.exists():
            return jsonify({'error': f'Identity "{identity_name}" not found'}), 404
        
        try:
            identity = Identity.load_from_file(identity_file, password)
        except Exception:
            return jsonify({'error': 'Invalid password'}), 401
        
        # Read message using MessagingSystem
        msg_db_path = data_dir / "messages" / identity.address
        messenger = MessagingSystem(identity, msg_db_path)
        
        msg_data = messenger.read_message(msg_id)
        messenger.close()
        
        if not msg_data:
            return jsonify({'error': 'Message not found'}), 404
        
        return jsonify(msg_data)
    except Exception as e:
        logger.error(f"Read message error: {e}")
        return jsonify({'error': str(e)}), 500
