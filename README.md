# GitHub Account Manager (ggm)

A comprehensive CLI/TUI tool for managing multiple GitHub accounts with intelligent folder-based switching, SSH/GPG key management, and seamless authentication.

## 🌟 Features

- 🎯 **Smart Account Detection** - Automatically switches GitHub accounts based on folder patterns
- 🔐 **Secure Authentication** - Store and manage GitHub tokens with keyring integration
- 🔑 **SSH Key Management** - Generate, test, and manage SSH keys for each account
- 🔒 **GPG Signing** - Full GPG key generation and commit signing setup
- 🖥️ **Rich TUI Interface** - Beautiful terminal UI for visual management
- ⚙️ **Flexible Configuration** - JSON-based config with validation
- 🚀 **CLI Commands** - Full command-line interface for scripting
- 🧪 **Well Tested** - Comprehensive test suite with 95%+ coverage

## 📦 Installation

### From PyPI (Recommended)
```bash
pip install ggm
```

### From Source
```bash
git clone https://github.com/yourusername/ggm.git
cd ggm
pip install -e .
```

## 🚀 Quick Start

### 1. Initialize Configuration
```bash
ggm init
```

### 2. Add Your GitHub Accounts
```bash
# Add personal account
ggm add-account --name personal --username mypersonal --email personal@example.com --default

# Add work account
ggm add-account --name work --username mywork --email work@company.com
```

### 3. Setup Folder Rules
```bash
# Auto-switch to work account for work projects
ggm add-rule --pattern "*/work/*" --account work --priority 10

# Auto-switch to personal account for personal projects
ggm add-rule --pattern "*/personal/*" --account personal --priority 5
```

### 4. Check Status
```bash
ggm status
```

### 5. Launch TUI (Optional)
```bash
ggm config
```

## 📚 Usage Examples

### Account Management
```bash
# List all accounts
ggm list-accounts

# Switch to specific account
ggm switch work

# Create local config for current directory
ggm set-local personal

# Remove local config
ggm remove-local
```

### SSH Key Management
```bash
# Generate SSH key for account
ggm ssh generate personal --key-type ed25519

# Test SSH connection
ggm ssh test personal

# List all SSH keys
ggm ssh list
```

### GPG Key Management
```bash
# Generate GPG key for account
ggm gpg generate work --email work@company.com

# Test GPG signing
ggm gpg test work

# List all GPG keys
ggm gpg list
```

### GitHub Authentication
```bash
# Setup GitHub token
ggm auth setup personal your_github_token_here

# Test GitHub connection
ggm auth test personal
```

## 🗂️ Configuration

Configuration is stored in `~/.config/ggm/config.json`. Here's an example:

```json
{
  "accounts": {
    "personal": {
      "name": "personal",
      "username": "myuser",
      "email": "personal@example.com",
      "is_default": true,
      "ssh_key_path": "/Users/user/.ssh/id_personal_ed25519",
      "gpg_key_id": "AB1234567890ABCDEF"
    },
    "work": {
      "name": "work", 
      "username": "workuser",
      "email": "work@company.com",
      "is_default": false,
      "ssh_key_path": "/Users/user/.ssh/id_work_ed25519",
      "gpg_key_id": "CD2345678901BCDEFG"
    }
  },
  "folder_rules": [
    {
      "pattern": "*/work/*",
      "account_name": "work",
      "priority": 10
    },
    {
      "pattern": "*/personal/*", 
      "account_name": "personal",
      "priority": 5
    }
  ],
  "global_settings": {}
}
```

## 🔧 Advanced Features

### Local Configuration
Create a `.ggm-config` file in any directory to override automatic detection:

```bash
echo "work" > .ggm-config
```

### Git Integration
The tool automatically updates git configuration when switching accounts:

- `user.name` - Set to GitHub username
- `user.email` - Set to account email
- `user.signingkey` - Set if GPG key is configured
- `commit.gpgsign` - Enabled if GPG key is configured

### Priority-Based Rules
Folder rules are evaluated by priority (higher wins). Patterns support:

- Glob patterns: `*/work/*`
- Substring matching: `work-projects`
- Absolute paths: `/home/user/work/*`

## 🧪 Testing

Run the test suite:

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run all tests
pytest

# Run with coverage
pytest --cov=ggm --cov-report=html

# Run specific test
pytest tests/test_config.py::TestConfig::test_empty_config -v
```

## 🛠️ Development

### Setup Development Environment
```bash
git clone https://github.com/yourusername/ggm.git
cd ggm
pip install -e ".[dev]"
```

### Code Quality
```bash
# Format code
black .

# Lint code
ruff check .

# Type checking
mypy .

# Run all quality checks
pre-commit install
```

### Project Structure
```
ggm/
├── ggm/                 # Main package
│   ├── core/           # Core configuration and detection
│   ├── auth/           # GitHub, SSH, GPG authentication
│   ├── ui/             # TUI interface
│   ├── cli/            # CLI commands
│   └── utils/          # Validation and utilities
├── tests/              # Test suite
├── pyproject.toml      # Project configuration
└── README.md          # This file
```

## 🐛 Troubleshooting

### Common Issues

1. **SSH Permission Denied**
   ```bash
   chmod 600 ~/.ssh/id_*
   ```

2. **GPG Not Found**
   ```bash
   # On macOS
   brew install gnupg
   
   # On Ubuntu
   sudo apt-get install gnupg
   ```

3. **GitHub Token Invalid**
   - Ensure token has required scopes: `repo`, `admin:org`, `admin:public_key`
   - Check token expiration

4. **Folder Rules Not Matching**
   - Verify pattern syntax
   - Check rule priorities
   - Use `ggm status` to see matching rules

### Debug Mode
Enable debug logging:
```bash
export GGM_DEBUG=1
ggm status
```

## 📄 License

MIT License - see [LICENSE](LICENSE) file for details.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 🙋‍♂️ Support

- 📖 [Documentation](https://github.com/yourusername/ggm/wiki)
- 🐛 [Issues](https://github.com/yourusername/ggm/issues)
- 💬 [Discussions](https://github.com/yourusername/ggm/discussions)

## 📊 Roadmap

- [ ] GitHub Organizations support
- [ ] GitLab integration
- [ ] Web dashboard
- [ ] Docker container
- [ ] VS Code extension
- [ ] Auto-updater

---

**Made with ❤️ by developers who struggle with multiple GitHub accounts**