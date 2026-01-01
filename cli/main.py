"""
DPI Command-Line Interface
"""

import typer
from rich.console import Console
from rich.table import Table
from rich import print as rprint
from pathlib import Path
import json
import sys

# Create main app
app = typer.Typer(
    name="dpi",
    help="Decentralized Private Internet - P2P Network",
    add_completion=False
)
console = Console()

# Default data directory
DATA_DIR = Path("data")
IDENTITIES_DIR = DATA_DIR / "identities"


# ==================== Identity Commands ====================

identity_app = typer.Typer(help="Manage cryptographic identities")
app.add_typer(identity_app, name="identity")


@identity_app.command("create")
def identity_create(
    name: str = typer.Argument(..., help="Identity name"),
    password: str = typer.Option(None, "--password", "-p", help="Password (will prompt if not provided)")
):
    """Create new cryptographic identity"""
    from src.crypto.identity import Identity
    
    try:
        # Ensure directory exists
        IDENTITIES_DIR.mkdir(parents=True, exist_ok=True)
        
        # Get password
        if password is None:
            password = typer.prompt("Enter password", hide_input=True)
            password_confirm = typer.prompt("Confirm password", hide_input=True)
            if password != password_confirm:
                console.print("[red]Passwords do not match![/red]")
                raise typer.Exit(1)
        
        # Create identity
        identity = Identity.create_new()
        
        # Save to file
        identity_path = IDENTITIES_DIR / f"{name}.key"
        identity.save_to_file(identity_path, password)
        
        console.print(f"[green]✓[/green] Identity created: [bold]{name}[/bold]")
        console.print(f"  Address: [cyan]{identity.address}[/cyan]")
        console.print(f"  Saved to: {identity_path}")
        
    except Exception as e:
        console.print(f"[red]Error creating identity: {e}[/red]")
        raise typer.Exit(1)


@identity_app.command("show")
def identity_show(
    name: str = typer.Argument("default", help="Identity name"),
    password: str = typer.Option(None, "--password", "-p", help="Password")
):
    """Show identity details"""
    from src.crypto.identity import Identity
    
    try:
        identity_path = IDENTITIES_DIR / f"{name}.key"
        
        if not identity_path.exists():
            console.print(f"[red]Identity not found: {name}[/red]")
            raise typer.Exit(1)
        
        # Get password
        if password is None:
            password = typer.prompt("Enter password", hide_input=True)
        
        # Load identity
        identity = Identity.load_from_file(identity_path, password)
        
        console.print(f"\n[bold]Identity: {name}[/bold]")
        console.print(f"  Address:    [cyan]{identity.address}[/cyan]")
        console.print(f"  Public Key: {identity.public_key_hex[:32]}...")
        console.print(f"  File:       {identity_path}\n")
        
    except Exception as e:
        console.print(f"[red]Error loading identity: {e}[/red]")
        raise typer.Exit(1)


@identity_app.command("list")
def identity_list():
    """List all saved identities"""
    try:
        if not IDENTITIES_DIR.exists():
            console.print("[yellow]No identities directory found[/yellow]")
            return
        
        # Find all .key files
        identity_files = list(IDENTITIES_DIR.glob("*.key"))
        
        if not identity_files:
            console.print("[yellow]No identities found[/yellow]")
            return
        
        table = Table(title="Saved Identities")
        table.add_column("Name", style="cyan")
        table.add_column("File")
        
        for identity_file in sorted(identity_files):
            name = identity_file.stem
            table.add_row(name, str(identity_file))
        
        console.print(table)
        
    except Exception as e:
        console.print(f"[red]Error listing identities: {e}[/red]")
        raise typer.Exit(1)


# ==================== Content Commands ====================

content_app = typer.Typer(help="Manage content-addressed storage")
app.add_typer(content_app, name="content")


@content_app.command("publish")
def content_publish(
    file: Path = typer.Argument(..., help="File to publish"),
    identity: str = typer.Option("default", "--identity", "-i", help="Identity name"),
    password: str = typer.Option(None, "--password", "-p", help="Password")
):
    """Publish file to content store"""
    from src.storage.content import ContentStore
    from src.crypto.identity import Identity
    
    try:
        if not file.exists():
            console.print(f"[red]File not found: {file}[/red]")
            raise typer.Exit(1)
        
        # Load identity
        identity_path = IDENTITIES_DIR / f"{identity}.key"
        if not identity_path.exists():
            console.print(f"[red]Identity not found: {identity}[/red]")
            raise typer.Exit(1)
        
        if password is None:
            password = typer.prompt("Enter password", hide_input=True)
        
        user_identity = Identity.load_from_file(identity_path, password)
        
        # Read file
        content = file.read_bytes()
        
        # Store content
        store = ContentStore(DATA_DIR)
        content_hash = store.store(content, user_identity.address)
        
        console.print(f"[green]✓[/green] Content published")
        console.print(f"  Hash: [cyan]{content_hash}[/cyan]")
        console.print(f"  Size: {len(content)} bytes")
        console.print(f"  File: {file}")
        
    except Exception as e:
        console.print(f"[red]Error publishing content: {e}[/red]")
        raise typer.Exit(1)


@content_app.command("get")
def content_get(
    hash: str = typer.Argument(..., help="Content hash"),
    output: Path = typer.Option(None, "--output", "-o", help="Output file (stdout if not specified)")
):
    """Retrieve content by hash"""
    from src.storage.content import ContentStore
    
    try:
        store = ContentStore(DATA_DIR)
        content = store.retrieve(hash)
        
        if output:
            output.write_bytes(content)
            console.print(f"[green]✓[/green] Content saved to: {output}")
        else:
            # Write to stdout
            sys.stdout.buffer.write(content)
        
    except Exception as e:
        console.print(f"[red]Error retrieving content: {e}[/red]")
        raise typer.Exit(1)


@content_app.command("list")
def content_list(
    identity: str = typer.Option(None, "--identity", "-i", help="Filter by identity"),
    password: str = typer.Option(None, "--password", "-p", help="Password")
):
    """List all stored content"""
    from src.storage.content import ContentStore
    from src.crypto.identity import Identity
    
    try:
        store = ContentStore(DATA_DIR)
        
        # Get owner address if identity specified
        owner = None
        if identity:
            identity_path = IDENTITIES_DIR / f"{identity}.key"
            if not identity_path.exists():
                console.print(f"[red]Identity not found: {identity}[/red]")
                raise typer.Exit(1)
            
            if password is None:
                password = typer.prompt("Enter password", hide_input=True)
            
            user_identity = Identity.load_from_file(identity_path, password)
            owner = user_identity.address
        
        # List content
        content_list = store.list_content(owner=owner)
        
        if not content_list:
            console.print("[yellow]No content found[/yellow]")
            return
        
        table = Table(title="Content Store")
        table.add_column("Hash", style="cyan")
        table.add_column("Size", justify="right")
        table.add_column("Owner", style="dim")
        table.add_column("Created")
        
        for item in content_list:
            table.add_row(
                item["hash"][:16] + "...",
                f"{item['size']} bytes",
                item["owner"][:8] + "...",
                item["created_at"]
            )
        
        console.print(table)
        console.print(f"\nTotal: {len(content_list)} items")
        
    except Exception as e:
        console.print(f"[red]Error listing content: {e}[/red]")
        raise typer.Exit(1)


# ==================== Blockchain Commands ====================

chain_app = typer.Typer(help="Manage blockchain")
app.add_typer(chain_app, name="chain")


@chain_app.command("init")
def chain_init(
    identity: str = typer.Option("default", "--identity", "-i", help="Validator identity"),
    password: str = typer.Option(None, "--password", "-p", help="Password")
):
    """Initialize new blockchain"""
    from src.blockchain.chain import Blockchain
    from src.blockchain.consensus import Consensus
    from src.crypto.identity import Identity
    
    try:
        # Load identity
        identity_path = IDENTITIES_DIR / f"{identity}.key"
        if not identity_path.exists():
            console.print(f"[red]Identity not found: {identity}[/red]")
            raise typer.Exit(1)
        
        if password is None:
            password = typer.prompt("Enter password", hide_input=True)
        
        user_identity = Identity.load_from_file(identity_path, password)
        
        # Create blockchain
        consensus = Consensus([user_identity.address])
        blockchain = Blockchain(DATA_DIR, consensus)
        
        # Initialize
        genesis = blockchain.initialize(user_identity.address)
        blockchain.close()
        
        console.print(f"[green]✓[/green] Blockchain initialized")
        console.print(f"  Genesis block: [cyan]{genesis.compute_hash()[:16]}...[/cyan]")
        console.print(f"  Validator: {user_identity.address[:8]}...")
        
    except Exception as e:
        console.print(f"[red]Error initializing blockchain: {e}[/red]")
        raise typer.Exit(1)


@chain_app.command("status")
def chain_status():
    """Show blockchain statistics"""
    from src.blockchain.chain import Blockchain
    from src.blockchain.consensus import Consensus
    
    try:
        consensus = Consensus([])
        blockchain = Blockchain(DATA_DIR, consensus)
        
        height = blockchain.get_height()
        if height == 0:
            console.print("[yellow]Blockchain not initialized[/yellow]")
            blockchain.close()
            return
        
        latest = blockchain.get_latest_block()
        pending = len(blockchain.pending_transactions)
        
        console.print("\n[bold]Blockchain Status[/bold]")
        console.print(f"  Height: [cyan]{height}[/cyan] blocks")
        console.print(f"  Latest: {latest.compute_hash()[:16]}...")
        console.print(f"  Pending TX: {pending}")
        console.print()
        
        blockchain.close()
        
    except Exception as e:
        console.print(f"[red]Error getting blockchain status: {e}[/red]")
        raise typer.Exit(1)


@chain_app.command("list")
def chain_list(
    limit: int = typer.Option(10, "--limit", "-n", help="Number of blocks to show")
):
    """List recent blocks"""
    from src.blockchain.chain import Blockchain
    from src.blockchain.consensus import Consensus
    
    try:
        consensus = Consensus([])
        blockchain = Blockchain(DATA_DIR, consensus)
        
        if blockchain.get_height() == 0:
            console.print("[yellow]Blockchain not initialized[/yellow]")
            blockchain.close()
            return
        
        blocks = blockchain.list_blocks(start=0, limit=limit)
        
        table = Table(title="Blockchain Blocks")
        table.add_column("Index", justify="right", style="cyan")
        table.add_column("Hash")
        table.add_column("Validator", style="dim")
        table.add_column("TX Count", justify="right")
        
        for block in blocks:
            table.add_row(
                str(block["index"]),
                block["hash"][:16] + "...",
                block["validator"][:8] + "...",
                str(block["tx_count"])
            )
        
        console.print(table)
        
        blockchain.close()
        
    except Exception as e:
        console.print(f"[red]Error listing blocks: {e}[/red]")
        raise typer.Exit(1)



# ==================== Node Commands ====================

node_app = typer.Typer(help="Manage P2P network node")
app.add_typer(node_app, name="node")


@node_app.command("start")
def node_start(
    identity: str = typer.Option("default", "--identity", "-i", help="Node identity"),
    password: str = typer.Option(None, "--password", "-p", help="Password"),
    port: int = typer.Option(8765, "--port", help="Port to listen on"),
    peers: str = typer.Option(None, "--peers", help="Comma-separated peer addresses (host:port)")
):
    """Start P2P network node"""
    import asyncio
    from src.crypto.identity import Identity
    from src.network.node import P2PNode
    from src.blockchain.chain import Blockchain
    from src.blockchain.consensus import Consensus
    from src.network.sync import BlockchainSync
    
    try:
        # Load identity
        identity_path = IDENTITIES_DIR / f"{identity}.key"
        if not identity_path.exists():
            console.print(f"[red]Identity not found: {identity}[/red]")
            raise typer.Exit(1)
        
        if password is None:
            password = typer.prompt("Enter password", hide_input=True)
        
        user_identity = Identity.load_from_file(identity_path, password)
        
        console.print(f"[green]Starting node...[/green]")
        console.print(f"  Node ID: {user_identity.address}")
        console.print(f"  Port: {port}")
        
        # Create node
        node = P2PNode(user_identity.address, host="0.0.0.0", port=port)
        
        # Create blockchain and sync
        consensus = Consensus([user_identity.address])
        blockchain = Blockchain(DATA_DIR, consensus)
        sync = BlockchainSync(blockchain, node)
        
        async def run_node():
            # Connect to initial peers
            if peers:
                peer_list = [p.strip() for p in peers.split(",")]
                for peer_addr in peer_list:
                    console.print(f"Connecting to {peer_addr}...")
                    await node.connect_to_peer(peer_addr)
            
            console.print("[green]✓[/green] Node started. Press Ctrl+C to stop.")
            
            # Start server
            await node.start_server()
        
        try:
            asyncio.run(run_node())
        except KeyboardInterrupt:
            console.print("\n[yellow]Stopping node...[/yellow]")
        finally:
            blockchain.close()
        
    except Exception as e:
        console.print(f"[red]Error starting node: {e}[/red]")
        raise typer.Exit(1)


@node_app.command("status")
def node_status():
    """Show node status"""
    console.print("[yellow]Node status when running using 'dpi node start'[/yellow]")


# ==================== Messaging Commands ====================

message_app = typer.Typer(help="Send and receive encrypted messages")
app.add_typer(message_app, name="message")


@message_app.command("send")
def message_send(
    recipient_pubkey: str = typer.Argument(..., help="Recipient's public key"),
    content: str = typer.Argument(..., help="Message content"),
    identity: str = typer.Option("default", "--identity", "-i", help="Your identity"),
    password: str = typer.Option(None, "--password", "-p", help="Password")
):
    """Send encrypted message"""
    from src.crypto.identity import Identity
    from src.messaging.encrypted_messaging import MessagingSystem
    
    try:
        # Load identity
        identity_path = IDENTITIES_DIR / f"{identity}.key"
        if not identity_path.exists():
            console.print(f"[red]Identity not found: {identity}[/red]")
            raise typer.Exit(1)
        
        if password is None:
            password = typer.prompt("Enter password", hide_input=True)
        
        user_identity = Identity.load_from_file(identity_path, password)
        
        # Create messaging system
        messaging = MessagingSystem(user_identity, DATA_DIR / "messages")
        
        # Create and encrypt message
        message = messaging.create_message(recipient_pubkey, content)
        messaging.close()
        
        console.print(f"[green]✓[/green] Message created")
        console.print(f"  ID: [cyan]{message.msg_id}[/cyan]")
        console.print(f"  To: {message.recipient_address[:16]}...")
        console.print(f"  [yellow]Note: Message is saved to outbox. Use 'dpi node start' to send over network.[/yellow]")
        
    except Exception as e:
        console.print(f"[red]Error sending message: {e}[/red]")
        raise typer.Exit(1)


@message_app.command("list")
def message_list(
    box: str = typer.Option("inbox", "--box", "-b", help="inbox or outbox"),
    identity: str = typer.Option("default", "--identity", "-i", help="Your identity"),
    password: str = typer.Option(None, "--password", "-p", help="Password"),
    limit: int = typer.Option(20, "--limit", "-n", help="Number of messages to show")
):
    """List messages"""
    from src.crypto.identity import Identity
    from src.messaging.encrypted_messaging import MessagingSystem
    from datetime import datetime
    
    try:
        # Load identity
        identity_path = IDENTITIES_DIR / f"{identity}.key"
        if not identity_path.exists():
            console.print(f"[red]Identity not found: {identity}[/red]")
            raise typer.Exit(1)
        
        if password is None:
            password = typer.prompt("Enter password", hide_input=True)
        
        user_identity = Identity.load_from_file(identity_path, password)
        
        # Create messaging system
        messaging = MessagingSystem(user_identity, DATA_DIR / "messages")
        
        # Get messages
        if box == "inbox":
            messages = messaging.get_inbox(limit)
        else:
            messages = messaging.get_outbox(limit)
        
        messaging.close()
        
        if not messages:
            console.print(f"[yellow]No messages in {box}[/yellow]")
            return
        
        table = Table(title=f"Messages - {box.capitalize()}")
        table.add_column("ID", style="cyan")
        table.add_column("From/To", style="dim")
        table.add_column("Time")
        table.add_column("Status")
        
        for msg in messages:
            msg_time = datetime.fromtimestamp(msg.timestamp).strftime("%Y-%m-%d %H:%M")
            addr = msg.sender_address if box == "inbox" else msg.recipient_address
            status = "✓ Read" if msg.read else "Unread" if box == "inbox" else "✓ Sent" if msg.delivered else "Pending"
            
            table.add_row(
                msg.msg_id[:8] + "...",
                addr[:12] + "...",
                msg_time,
                status
            )
        
        console.print(table)
        console.print(f"\nTotal: {len(messages)} messages")
        
    except Exception as e:
        console.print(f"[red]Error listing messages: {e}[/red]")
        raise typer.Exit(1)


@message_app.command("read")
def message_read(
    msg_id: str = typer.Argument(..., help="Message ID"),
    identity: str = typer.Option("default", "--identity", "-i", help="Your identity"),
    password: str = typer.Option(None, "--password", "-p", help="Password")
):
    """Read and decrypt message"""
    from src.crypto.identity import Identity
    from src.messaging.encrypted_messaging import MessagingSystem
    from datetime import datetime
    
    try:
        # Load identity
        identity_path = IDENTITIES_DIR / f"{identity}.key"
        if not identity_path.exists():
            console.print(f"[red]Identity not found: {identity}[/red]")
            raise typer.Exit(1)
        
        if password is None:
            password = typer.prompt("Enter password", hide_input=True)
        
        user_identity = Identity.load_from_file(identity_path, password)
        
        # Create messaging system
        messaging = MessagingSystem(user_identity, DATA_DIR / "messages")
        
        # Read message
        content = messaging.read_message(msg_id)
        messaging.close()
        
        if content is None:
            console.print(f"[red]Message not found: {msg_id}[/red]")
            raise typer.Exit(1)
        
        console.print(f"\n[bold]Message {msg_id[:8]}...[/bold]")
        console.print(f"{content}\n")
        
    except Exception as e:
        console.print(f"[red]Error reading message: {e}[/red]")
        raise typer.Exit(1)


# ==================== General Commands ====================

@app.command()
def version():
    """Show DPI version"""
    console.print("[bold green]DPI v0.1.0[/bold green]")
    console.print("Decentralized Private Internet")


@app.command()
def status():
    """Show system status"""
    console.print("[yellow]DPI is in development mode[/yellow]")
    console.print("Core components: [green]✓[/green] Installed")
    console.print("Intermediate features: [green]✓[/green] Implemented")


if __name__ == "__main__":
    app()
