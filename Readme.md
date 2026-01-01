# DPI - Decentralized Private Internet

[![Tests](https://img.shields.io/badge/tests-30%20passing-brightgreen)](tests/)
[![Coverage](https://img.shields.io/badge/coverage-56%25-yellow)](tests/)
[![Python](https://img.shields.io/badge/python-3.9%2B-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

A peer-to-peer decentralized network for anonymous, censorship-resistant information exchange with a modern web dashboard.

---

## 🎯 Features

### Core Features
- ✅ **Cryptographic Identities** - Ed25519 key pairs for secure authentication
- ✅ **End-to-End Encryption** - ChaCha20-Poly1305 for data privacy
- ✅ **Content-Addressed Storage** - IPFS-style content distribution
- ✅ **Blockchain** - Proof of Authority consensus mechanism
- ✅ **P2P Networking** - WebSocket-based peer communication
- ✅ **Encrypted Messaging** - Private messaging between peers
- ✅ **DHT** - Distributed hash table for peer/content discovery
- ✅ **Multi-Node Sync** - Blockchain synchronization across network

### Web Dashboard (NEW!)
- ✅ **Modern Dark Theme UI** - Beautiful glassmorphism design
- ✅ **Identity Management** - Create, view, and delete identities
- ✅ **Content Store** - Publish and view content
- ✅ **Blockchain Explorer** - View chain status and blocks
- ✅ **Messaging Interface** - Send and receive encrypted messages
- ✅ **Real-time Status** - System overview and statistics

---

## 🖥️ Screenshots

### Web Dashboard
![Dashboard Overview](/web/static/img/dashboard-preview.png)

---

## 🚀 Quick Start

### Prerequisites
- Python 3.9 or higher
- WSL Ubuntu (for Windows users)
- Git

### Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/dpi.git
cd dpi

# Run setup script (WSL/Linux)
bash setup_wsl.sh

# Or manual setup
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
pip install -e .
```

### Start the Web Dashboard

```bash
# Activate virtual environment
source venv/bin/activate

# Start the web server
python -m src.api.app

# Open http://localhost:5000 in your browser
```

### CLI Usage

```bash
# Create an identity
dpi identity create alice --password mypassword

# Initialize blockchain
dpi chain init --identity alice --password mypassword

# Publish content
echo "Hello DPI!" > test.txt
dpi content publish test.txt --identity alice --password mypassword

# Start P2P node
dpi node start --identity alice --port 8765
```

---

## 📚 Documentation

| Document | Description |
|----------|-------------|
| [Quick Start Guide](QUICKSTART.md) | Get up and running quickly |
| [Project Guide](claude.md) | Detailed technical specifications |
| [Contributing](CONTRIBUTING.md) | How to contribute to this project |

---

## 🏗️ Project Structure

```
dpi/
├── cli/                  # Command-line interface
├── src/
│   ├── api/             # Flask REST API (NEW)
│   ├── blockchain/      # Blockchain implementation
│   ├── core/            # Core utilities and exceptions
│   ├── crypto/          # Cryptography (identities, encryption, hashing)
│   ├── messaging/       # End-to-end encrypted messaging
│   ├── network/         # P2P networking, DHT, sync
│   └── storage/         # Content storage and databases
├── web/                  # Web dashboard (NEW)
│   ├── templates/       # HTML templates
│   └── static/          # CSS and JavaScript
├── tests/               # Test suite (30 tests, 56% coverage)
├── data/                # Runtime data (created after setup)
└── requirements.txt     # Python dependencies
```

---

## 🌐 Web Dashboard

The web dashboard provides a user-friendly interface for all DPI features.

### Starting the Dashboard

```bash
# Activate virtual environment
source venv/bin/activate

# Start Flask server
python -m src.api.app

# Access at http://localhost:5000
```

### Dashboard Sections

| Section | Features |
|---------|----------|
| **Overview** | System statistics, quick actions, info panel |
| **Identity** | Create, view, delete cryptographic identities |
| **Content** | Publish text/files, view stored content |
| **Blockchain** | Initialize chain, view blocks and transactions |
| **Network** | P2P node status and peer count |
| **Messages** | Send and receive encrypted messages |

### REST API Endpoints

| Endpoint | Methods | Description |
|----------|---------|-------------|
| `/api/status` | GET | System overview |
| `/api/identity` | GET, POST | List/create identities |
| `/api/identity/<name>` | GET, DELETE | Get/delete identity |
| `/api/content` | GET, POST | List/publish content |
| `/api/content/<hash>` | GET | Retrieve content |
| `/api/chain` | GET, POST | Chain status/initialize |
| `/api/chain/blocks` | GET | List blocks |
| `/api/messages` | GET, POST | List/send messages |

---

## 💻 CLI Commands

### Identity Management
```bash
dpi identity create <name>          # Create new identity
dpi identity show <name>            # Show identity details
dpi identity list                   # List all identities
```

### Content Management
```bash
dpi content publish <file>          # Publish content
dpi content get <hash>              # Retrieve content
dpi content list                    # List stored content
```

### Blockchain
```bash
dpi chain init                      # Initialize blockchain
dpi chain status                    # View chain status
dpi chain list                      # List recent blocks
```

### P2P Networking
```bash
dpi node start                      # Start P2P node
dpi node status                     # Node status
```

### Messaging
```bash
dpi message send <pubkey> <text>    # Send encrypted message
dpi message list                    # List messages
dpi message read <id>               # Read message
```

---

## 🧪 Testing

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=src --cov-report=html

# View coverage report
open htmlcov/index.html
```

---

## 🛠️ Technology Stack

| Component | Technology |
|-----------|------------|
| **Backend** | Python 3.9+, Flask |
| **Frontend** | HTML5, CSS3, Vanilla JavaScript |
| **Cryptography** | NaCl/libsodium (Ed25519, X25519, ChaCha20-Poly1305) |
| **Storage** | LevelDB |
| **Networking** | WebSockets |
| **Blockchain** | Custom Proof of Authority |
| **CLI** | Typer + Rich |
| **Testing** | Pytest |

---

## 📊 Current Status

| Level | Status |
|-------|--------|
| **Beginner Level** | ✅ Complete |
| **Intermediate Level** | ✅ Complete |
| **Advanced Level** | ✅ Complete |
| **Web Dashboard** | ✅ Complete |
| **Production Ready** | 🚧 In Progress |

### Test Results
- 30 tests passing (100% pass rate)
- 56% code coverage
- All core features validated

---

## 🤝 Contributing

Contributions are welcome! Please see [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

### Quick Steps
1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

### Areas for Contribution
- [ ] Improve test coverage
- [ ] Add more blockchain features
- [ ] Enhance P2P networking
- [ ] Mobile-friendly web dashboard
- [ ] Docker containerization
- [ ] Performance optimization

---

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- Built with Python and modern cryptography libraries
- Inspired by Tor, Bitcoin, IPFS, and Signal
- Uses Proof of Authority consensus for efficient blockchain

---

## 📧 Support

For questions or issues, please [open an issue](https://github.com/yourusername/dpi/issues) on GitHub.

---

**Made with ❤️ for decentralization and privacy**