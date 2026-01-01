#!/bin/bash
# Decentralized Private Internet (DPI) - WSL Ubuntu Setup Script
# This script sets up the complete development environment for DPI

set -e  # Exit on error

echo "========================================"
echo "DPI - Decentralized Private Internet"
echo "WSL Ubuntu Setup Script"
echo "========================================"
echo ""

# Color codes for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${GREEN}[✓]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[!]${NC} $1"
}

print_error() {
    echo -e "${RED}[✗]${NC} $1"
}

# Check if running on WSL
if ! grep -qi microsoft /proc/version; then
    print_warning "This script is designed for WSL Ubuntu. Proceeding anyway..."
fi

# Update package lists
print_status "Updating package lists..."
sudo apt-get update -qq

# Check current Python version
CURRENT_PYTHON=$(python3 --version 2>&1 | awk '{print $2}')
PYTHON_MAJOR=$(echo $CURRENT_PYTHON | cut -d. -f1)
PYTHON_MINOR=$(echo $CURRENT_PYTHON | cut -d. -f2)

print_status "Current Python version: $CURRENT_PYTHON"

# Install Python 3.11 if current version is too old or use existing version
if [ "$PYTHON_MAJOR" -lt 3 ] || ([ "$PYTHON_MAJOR" -eq 3 ] && [ "$PYTHON_MINOR" -lt 9 ]); then
    print_warning "Python version too old. Installing Python 3.11..."
    
    # Add deadsnakes PPA for Python 3.11
    sudo apt-get install -y software-properties-common
    sudo add-apt-repository -y ppa:deadsnakes/ppa
    sudo apt-get update -qq
    
    # Install Python 3.11
    sudo apt-get install -y python3.11 python3.11-venv python3.11-dev
    PYTHON_CMD="python3.11"
else
    print_status "Using system Python $CURRENT_PYTHON"
    PYTHON_CMD="python3"
    
    # Install venv for current Python version
    sudo apt-get install -y python3-venv python3-dev
fi

# Install system dependencies
print_status "Installing system dependencies..."
sudo apt-get install -y \
    python3-pip \
    libleveldb-dev \
    build-essential \
    libssl-dev \
    libffi-dev

# Set final Python version
PYTHON_VERSION=$($PYTHON_CMD --version 2>&1 | awk '{print $2}')
print_status "Using Python version: $PYTHON_VERSION"

# Create virtual environment
if [ -d "venv" ]; then
    print_warning "Virtual environment already exists. Removing..."
    rm -rf venv
fi

print_status "Creating virtual environment..."
$PYTHON_CMD -m venv venv

# Activate virtual environment
source venv/bin/activate

# Upgrade pip
print_status "Upgrading pip..."
pip install --upgrade pip setuptools wheel

# Install Python dependencies
print_status "Installing Python dependencies..."
pip install -r requirements.txt

# Install package in development mode
print_status "Installing DPI in development mode..."
pip install -e .

# Create data directory
if [ ! -d "data" ]; then
    print_status "Creating data directory..."
    mkdir -p data
    echo "*" > data/.gitignore
    echo "!.gitignore" >> data/.gitignore
fi

# Create necessary subdirectories
mkdir -p data/identities
mkdir -p data/blockchain
mkdir -p data/content
mkdir -p data/db
mkdir -p data/logs

print_status "Setting up logging configuration..."
cat > data/logging.conf << 'EOF'
[loggers]
keys=root,dpi

[handlers]
keys=console,file

[formatters]
keys=detailed,simple

[logger_root]
level=INFO
handlers=console

[logger_dpi]
level=DEBUG
handlers=console,file
qualname=dpi
propagate=0

[handler_console]
class=StreamHandler
level=INFO
formatter=simple
args=(sys.stdout,)

[handler_file]
class=FileHandler
level=DEBUG
formatter=detailed
args=('data/logs/dpi.log', 'a')

[formatter_simple]
format=%(levelname)s: %(message)s

[formatter_detailed]
format=%(asctime)s - %(name)s - %(levelname)s - %(message)s
datefmt=%Y-%m-%d %H:%M:%S
EOF

# Run tests to verify installation
print_status "Running tests..."
if pytest tests/ -v --tb=short 2>/dev/null; then
    print_status "All tests passed!"
else
    print_warning "Some tests failed or no tests found yet. This is normal during initial setup."
fi

echo ""
echo "========================================"
print_status "Setup complete!"
echo "========================================"
echo ""
echo "To activate the virtual environment:"
echo "  source venv/bin/activate"
echo ""
echo "To start using DPI:"
echo "  dpi --help"
echo "  dpi identity create"
echo "  dpi node start"
echo ""
echo "For more information, see Readme.md"
echo ""
