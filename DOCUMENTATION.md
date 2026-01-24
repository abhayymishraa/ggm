# 🚀 Installation

## 📦 Install from PyPI

```bash
pip install ggm
```

## 🔧 Install from Source

```bash
git clone https://github.com/abhayymishraa/ggm
cd ggm
pip install -e .
```

## ✅ Verify Installation

```bash
ggm --version
ggm --help
```

---

# ⚡ Quick Start

## 🎯 Initialize GGM

```bash
ggm init
```

## 👤 Add Your First Account

```bash
ggm add-account
```

Follow the interactive prompts to add your GitHub account.

## 📁 Set Up Folder Rules

```bash
# Add work projects
ggm add-rule --pattern "*/work/*" --account work --priority 10

# Add personal projects  
ggm add-rule --pattern "*/personal/*" --account personal --priority 5
```

## 🔄 Test Account Switching

```bash
cd ~/work/project
ggm status    # Shows: Active Account: work

cd ~/personal/project  
ggm status    # Shows: Active Account: personal
```

---

# 🎯 Core Features

## 👥 Multi-Account Management

Add unlimited GitHub accounts with secure authentication:

```bash
ggm add-account
# Interactive prompts for:
# - Account name
# - GitHub username  
# - Email
# - Authentication setup
```

## 📂 Smart Folder Detection

Automatic account switching based on project location:

```bash
# Global rules
ggm add-rule --pattern "*/work/*" --account work --priority 10
ggm add-rule --pattern "*/personal/*" --account personal --priority 5

# Project-specific overrides
cd ~/special-project
ggm set-account personal  # Creates .ggm-config
```

## 🔐 Authentication Management

### GitHub Tokens
```bash
# Interactive setup
ggm auth setup personal

# Direct token add
ggm auth add-token personal <token>

# Test authentication
ggm auth test personal
```

### SSH Keys
```bash
# Generate new key
ggm auth generate-ssh personal --type ed25519

# Test SSH connection
ggm auth test-ssh personal
```

### GPG Signing
```bash
# Generate GPG key
ggm auth generate-gpg personal

# Configure for commits
ggm auth setup-gpg personal
```

---

# 🖥️ User Interfaces

## 📱 Rich CLI

Beautiful, informative command-line interface with emojis:

```bash
ggm status          # 🔍 Account overview
ggm list-accounts   # 📋 All configured accounts
ggm list-rules      # 📊 Folder detection rules
ggm switch work     # 🔄 Manual account switch
```

## 🎨 TUI Interface

Full-featured terminal application:

```bash
ggm tui
```

Features:
- 📊 Account overview
- ⚙️ Configuration management
- 🔐 Authentication setup
- 📁 Rule management

---

# 📋 Command Reference

## 🔧 Configuration Commands

| Command | Description |
|---------|-------------|
| `ggm init` | Initialize configuration |
| `ggm add-account` | Add new GitHub account |
| `ggm list-accounts` | Show all accounts |
| `ggm remove-account <name>` | Remove account |
| `ggm switch <name>` | Switch active account |

## 📁 Folder Management

| Command | Description |
|---------|-------------|
| `ggm add-rule` | Add folder rule |
| `ggm list-rules` | Show all rules |
| `ggm remove-rule <id>` | Remove rule |
| `ggm detect` | Show current detection |
| `ggm set-account <name>` | Set local override |

## 🔐 Authentication Commands

| Command | Description |
|---------|-------------|
| `ggm auth setup <account>` | Interactive auth setup |
| `ggm auth add-token <account> <token>` | Add GitHub token |
| `ggm auth test <account>` | Test authentication |
| `ggm auth generate-ssh <account>` | Generate SSH key |
| `ggm auth generate-gpg <account>` | Generate GPG key |

## 🖥️ Interface Commands

| Command | Description |
|---------|-------------|
| `ggm status` | Show current status |
| `ggm tui` | Launch terminal UI |
| `ggm --help` | Show help |
| `ggm --version` | Show version |

---

# 🏗️ Advanced Usage

## 📊 Priority System

Rules are evaluated by priority (higher first):

```bash
# High priority - specific paths
ggm add-rule --pattern "*/company/special-project/*" --account work --priority 100

# Medium priority - general work
ggm add-rule --pattern "*/work/*" --account work --priority 50

# Low priority - default personal
ggm add-rule --pattern "*" --account personal --priority 1
```

## 🎯 Pattern Matching

Supports glob patterns for flexible matching:

```bash
# Exact path
ggm add-rule --pattern "/home/user/work-project" --account work

# Wildcard
ggm add-rule --pattern "*/work/*" --account work

# Multiple patterns
ggm add-rule --pattern "*/work/*" --pattern "*/company/*" --account work
```

## 🔒 Local Overrides

Project-specific configuration:

```bash
cd ~/project
ggm set-account work  # Creates .ggm-config

cat .ggm-config
# {"account": "work"}
```

## 🔗 Chain Configuration

Override system (highest to lowest priority):
1. `.ggm-config` (local override)
2. Global folder rules
3. Default account

---

# 🔧 Configuration

## 📁 Configuration Files

| Location | Purpose |
|----------|---------|
| `~/.ggm/config.json` | Main configuration |
| `~/.ggm/accounts.json` | Account definitions |
| `~/.ggm/rules.json` | Folder rules |
| `.ggm-config` | Local project override |

## 🔧 Environment Variables

```bash
export GGM_CONFIG_DIR="/custom/path"  # Custom config directory
export GGM_LOG_LEVEL="DEBUG"          # Debug logging
export GGM_NO_EMOJI="1"               # Disable emojis
```

---

# 🚀 Troubleshooting

## 🔍 Debug Mode

```bash
ggm --help --verbose  # Show debug info
ggm status --debug    # Detailed status
```

## 🧹 Clean Installation

```bash
# Remove completely
pip uninstall ggm
rm -rf ~/.ggm

# Fresh install
pip install ggm
ggm init
```

## 🔑 Authentication Issues

```bash
# Test specific account
ggm auth test personal

# Check token validity
curl -H "Authorization: token $(ggm auth get-token personal)" \
     https://api.github.com/user

# Reset authentication
ggm auth reset personal
ggm auth setup personal
```

## 📁 Detection Problems

```bash
# Debug detection
ggm detect --verbose

# Check rule matching
ggm list-rules --show-matches

# Test specific path
ggm detect --path "/home/user/work/project"
```

---

# 🎯 Best Practices

## 🏗️ Organization

1. **Named Accounts**: Use descriptive names (`work-main`, `personal-github`)
2. **Consistent Patterns**: Organize projects by account type
3. **Priority Logic**: Set clear rule priorities

## 🔐 Security

1. **Token Storage**: Uses system keyring (encrypted)
2. **No Password Storage**: Never stores GitHub passwords
3. **Secure Defaults**: Safe configuration out of the box

## 🚀 Performance

1. **Lazy Loading**: Commands only load needed data
2. **Fast Detection**: Efficient folder pattern matching
3. **Minimal Overhead**: Lightweight and fast

---

# 🤝 Contributing

## 🔧 Development Setup

```bash
git clone https://github.com/abhayymishraa/ggm
cd ggm
pip install -e ".[dev]"

# Run tests
pytest

# Code formatting
black ggm tests
ruff check ggm tests

# Type checking
mypy ggm
```

## 📝 Code Style

- **Black**: Code formatting
- **Ruff**: Linting and import sorting
- **MyPy**: Type checking
- **pytest**: Testing with 80% coverage

## 🧪 Testing

```bash
# Run all tests
pytest

# With coverage
pytest --cov=ggm --cov-report=html

# Specific test
pytest tests/test_detector.py::test_detect_account
```

---

# 📄 License

MIT License - see [LICENSE](LICENSE) file for details.

---

# 🔗 Links

- **GitHub Repository**: https://github.com/abhayymishraa/ggm
- **PyPI Package**: https://pypi.org/project/ggm/
- **Bug Reports**: https://github.com/abhayymishraa/ggm/issues
- **Documentation**: https://github.com/abhayymishraa/ggm#readme

---

# 🎉 Getting Help

```bash
# Built-in help
ggm --help
ggm add-account --help
ggm auth --help

# Community support
GitHub Issues: https://github.com/abhayymishraa/ggm/issues

# Debug mode
ggm status --debug
```

**🦗️ GGM - Your GitHub Account Management Workflow, Perfected!** 🚀