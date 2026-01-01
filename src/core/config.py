"""
Configuration Management for DPI

This module handles all configuration settings for the DPI node,
including network parameters, storage paths, and blockchain settings.
"""

import os
from pathlib import Path
from typing import List, Optional
from pydantic_settings import BaseSettings
from pydantic import Field, validator
import logging

logger = logging.getLogger(__name__)


class Config(BaseSettings):
    """
    Main configuration class for DPI node.
    
    Uses Pydantic Settings to load configuration from:
    1. Environment variables (prefixed with DPI_)
    2. .env file
    3. Default values
    """
    
    # Node Identity
    node_id: Optional[str] = Field(default=None, description="Unique node identifier")
    
    # Network Configuration
    node_host: str = Field(default="0.0.0.0", description="Host to bind the node to")
    node_port: int = Field(default=8765, description="Port for P2P communication")
    bootstrap_nodes: List[str] = Field(
        default_factory=list,
        description="List of bootstrap nodes (format: host:port)"
    )
    max_peers: int = Field(default=50, description="Maximum number of peer connections")
    peer_timeout: int = Field(default=60, description="Peer connection timeout (seconds)")
    
    # Storage Configuration
    data_dir: Path = Field(default=Path("./data"), description="Root data directory")
    db_path: Optional[Path] = None
    content_path: Optional[Path] = None
    identity_path: Optional[Path] = None
    blockchain_path: Optional[Path] = None
    logs_path: Optional[Path] = None
    
    # Blockchain Configuration
    block_time: int = Field(default=10, description="Target time between blocks (seconds)")
    max_transactions_per_block: int = Field(
        default=100,
        description="Maximum transactions per block"
    )
    genesis_validator: Optional[str] = Field(
        default=None,
        description="Genesis block validator address"
    )
    
    # Consensus Configuration
    consensus_type: str = Field(default="poa", description="Consensus mechanism (poa)")
    validators: List[str] = Field(
        default_factory=list,
        description="List of validator addresses for PoA"
    )
    
    # Logging Configuration
    log_level: str = Field(default="INFO", description="Logging level")
    log_to_file: bool = Field(default=True, description="Enable file logging")
    
    # Development/Debug
    debug_mode: bool = Field(default=False, description="Enable debug mode")
    
    class Config:
        env_prefix = "DPI_"
        env_file = ".env"
        env_file_encoding = "utf-8"
    
    @validator("data_dir", pre=True)
    def expand_data_dir(cls, v: str | Path) -> Path:
        """Expand and create data directory"""
        path = Path(v).expanduser().resolve()
        path.mkdir(parents=True, exist_ok=True)
        return path
    
    def __init__(self, **kwargs):
        """Initialize configuration and create necessary directories"""
        super().__init__(**kwargs)
        self._setup_paths()
        self._setup_logging()
    
    def _setup_paths(self) -> None:
        """Set up all required directory paths"""
        # Set up subdirectories based on data_dir
        self.db_path = self.data_dir / "db"
        self.content_path = self.data_dir / "content"
        self.identity_path = self.data_dir / "identities"
        self.blockchain_path = self.data_dir / "blockchain"
        self.logs_path = self.data_dir / "logs"
        
        # Create all directories
        for path in [
            self.db_path,
            self.content_path,
            self.identity_path,
            self.blockchain_path,
            self.logs_path,
        ]:
            path.mkdir(parents=True, exist_ok=True)
        
        logger.debug(f"Data directory: {self.data_dir}")
        logger.debug(f"Database path: {self.db_path}")
        logger.debug(f"Content path: {self.content_path}")
    
    def _setup_logging(self) -> None:
        """Configure logging based on settings"""
        log_level = getattr(logging, self.log_level.upper(), logging.INFO)
        
        # Configure root logger
        logging.basicConfig(
            level=log_level,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        # Add file handler if enabled
        if self.log_to_file and self.logs_path:
            log_file = self.logs_path / "dpi.log"
            file_handler = logging.FileHandler(log_file)
            file_handler.setLevel(logging.DEBUG)
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            file_handler.setFormatter(formatter)
            logging.getLogger().addHandler(file_handler)
            logger.info(f"Logging to file: {log_file}")
    
    def add_bootstrap_node(self, node: str) -> None:
        """Add a bootstrap node to the configuration"""
        if node not in self.bootstrap_nodes:
            self.bootstrap_nodes.append(node)
            logger.info(f"Added bootstrap node: {node}")
    
    def add_validator(self, address: str) -> None:
        """Add a validator address"""
        if address not in self.validators:
            self.validators.append(address)
            logger.info(f"Added validator: {address}")
    
    def to_dict(self) -> dict:
        """Convert configuration to dictionary"""
        return {
            "node_id": self.node_id,
            "node_host": self.node_host,
            "node_port": self.node_port,
            "bootstrap_nodes": self.bootstrap_nodes,
            "max_peers": self.max_peers,
            "data_dir": str(self.data_dir),
            "block_time": self.block_time,
            "consensus_type": self.consensus_type,
            "validators": self.validators,
            "log_level": self.log_level,
        }


# Global configuration instance
_config: Optional[Config] = None


def get_config(**kwargs) -> Config:
    """
    Get or create the global configuration instance.
    
    Args:
        **kwargs: Configuration overrides
    
    Returns:
        Config: The configuration instance
    """
    global _config
    if _config is None:
        _config = Config(**kwargs)
    return _config


def set_config(config: Config) -> None:
    """
    Set the global configuration instance.
    
    Args:
        config: The configuration to set
    """
    global _config
    _config = config
