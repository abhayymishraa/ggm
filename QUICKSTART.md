# 🚀 GitHub Account Manager - Quick Start Guide

A complete guide to set up multi-account GitHub management with GPG signing, from zero to your first signed commit.

## 📋 Prerequisites

```bash
# Install required system tools
# macOS
brew install git gnupg pinentry-mac

# Ubuntu/Debian
sudo apt-get update
sudo apt-get install git gnupg pinentry-curses

# Verify installations
git --version
gpg --version
ssh -V
```

## ⚡ 5-Minute Quick Start

### 1️⃣ Install & Initialize (30 seconds)

```bash
# Install ggm
pip install ggm

# Initialize configuration
ggm init

# Verify installation
ggm --version
```

### 2️⃣ Add Your Accounts (1 minute)

```bash
# Add personal account
ggm add-account \
  --name personal \
  --username johndoe \
  --email john@personal.com \
  --default

# Add work account  
ggm add-account \
  --name work \
  --username johndoe-work \
  --email john.doe@company.com
```

### 3️⃣ Setup GitHub Tokens (1 minute)

```bash
# Setup personal account token
ggm auth auth-setup personal

# 📝 You'll be prompted:
# > Enter your GitHub personal access token: 
# (Paste your token with repo, admin:org, admin:public_key scopes)

# Setup work account token
ggm auth auth-setup work

# 📝 You'll be prompted:
# > Enter your GitHub personal access token:
# (Paste your work token)
```

### 4️⃣ Generate GPG Keys (2 minutes)

```bash
# Generate GPG key for personal account
ggm gpg gpg-generate personal \
  --email john@personal.com \
  --name "John Doe (Personal)"

# 📝 You'll be prompted for passphrase:
# > GPG key passphrase: ***********
# > Confirm passphrase: ***********

# Generate GPG key for work account
ggm gpg gpg-generate work \
  --email john.doe@company.com \
  --name "John Doe (Work)"

# 📝 You'll be prompted for work passphrase:
# > GPG key passphrase: ***********
# > Confirm passphrase: ***********
```

### 5️⃣ Add GPG Keys to GitHub (30 seconds)

The `gpg generate` command will output your public key. Add it to GitHub:

```bash
# Test GPG setup (shows public key to copy)
ggm gpg gpg-test personal

# 📝 Copy the public key output and add to GitHub:
# 1. Go to https://github.com/settings/keys
# 2. Click "New GPG key"
# 3. Paste the public key
# 4. Give it a title like "Personal GPG Key"
# 5. Save the key

# Repeat for work account
ggm gpg gpg-test work
```

### 6️⃣ Setup Folder Rules (30 seconds)

```bash
# Auto-switch to work account for work projects
ggm add-rule \
  --pattern "*/work/*" \
  --account work \
  --priority 10

# Auto-switch to personal account for personal projects  
ggm add-rule \
  --pattern "*/personal/*" \
  --account personal \
  --priority 5

# Alternative: Use local config
cd ~/my-work-project
ggm set-local work

cd ~/my-personal-project  
ggm set-local personal
```

## 🔧 Full Workflow Example

### Create Your First Signed Commit

```bash
# 1. Create a new project
mkdir ~/work/my-awesome-project
cd ~/work/my-awesome-project

# 2. Initialize git
git init

# 3. Check which account is detected (should show 'work')
ggm status

# 4. Verify git configuration was set automatically
git config user.name      # Should show: johndoe-work
git config user.email     # Should show: john.doe@company.com
git config user.signingkey # Should show your GPG key ID
git config commit.gpgsign # Should show: true

# 5. Create your first file
echo "# My Awesome Project" > README.md
git add README.md

# 6. Make your first signed commit!
git commit -m "Initial commit with GPG signing"

# 📝 You'll be prompted for GPG passphrase:
# > Enter GPG passphrase for work account: ***********

# 7. Push to GitHub (if repo exists)
git remote add origin git@github.com:johndoe-work/my-awesome-project.git
git push -u origin main
```

## 🎯 Real-World Usage Scenarios

### Scenario 1: Personal Project
```bash
cd ~/projects/personal-blog
ggm status
# Output: Active Account: personal (john@personal.com)

git add .
git commit -m "Update blog post"
# Prompts for personal GPG passphrase
```

### Scenario 2: Work Project
```bash
cd ~/work/company-api
ggm status  
# Output: Active Account: work (john.doe@company.com)

git add .
git commit -m "Add new API endpoint"
# Prompts for work GPG passphrase
```

### Scenario 3: Override Account Selection
```bash
# In any directory, temporarily use personal account
ggm switch personal
git commit -m "Hotfix from personal account"

# Switch back
ggm switch work
```

## 🔐 Authentication & Security

### GitHub Token Setup
```bash
# Generate token at: https://github.com/settings/tokens
# Required scopes: 
# ✅ repo              # Full repository access
# ✅ admin:org         # Organization access  
# ✅ admin:public_key   # SSH/GPG key management
# ✅ user              # User profile access

# Store token securely
ggm auth auth-setup personal
```

### SSH Key Generation (Optional)
```bash
# Generate SSH key for passwordless access
ggm ssh ssh-generate work --key-type ed25519

# Add to SSH agent
ggm ssh ssh-test work

# Add public key to GitHub at: https://github.com/settings/ssh
```

### GPG Configuration Verification
```bash
# List all GPG keys
ggm gpg gpg-list

# Test GPG signing
ggm gpg gpg-test personal
ggm gpg gpg-test work

# Export public key (for sharing)
ggm gpg gpg-generate personal --email john@personal.com
# Copy the output and add to GitHub settings
```

## 📱 Daily Workflow

### Morning Setup (2 minutes)
```bash
# Check your setup
ggm status

# If needed, update tokens
ggm auth auth-setup personal  # Update expired token

# Test everything works
ggm gpg gpg-test personal
ggm ssh ssh-test personal
```

### During Development (Automatic)
```bash
# Just work normally - ggm handles the rest
cd ~/work/project-x
git add .
git commit -m "Feature x implementation"  # Auto-signed with work GPG

cd ~/personal/side-project  
git add .
git commit -m "Update side project"     # Auto-signed with personal GPG
```

### Account Switching (As needed)
```bash
# Quick account switch
ggm switch personal
# Or interactive mode with full verification
ggm interactive

# Or set local override
echo "work" > .ggm-config
```

## 🔍 Troubleshooting

### GPG Passphrase Issues
```bash
# Clear cached passphrase (if needed)
gconf --kill gpg-agent
gconf --launch gpg-agent

# Reset GPG configuration
git config --global --unset commit.gpgsign
git config --global --unset user.signingkey

# Then test again
ggm gpg gpg-test personal
```

### Account Not Detected
```bash
# Debug folder detection
ggm status

# Check local config
cat .ggm-config

# Manually set account
ggm switch work

# Or create local override
echo "personal" > .ggm-config
```

### Token Issues
```bash
# Test authentication
ggm auth auth-test personal
ggm auth auth-test work

# Update expired token
ggm auth auth-setup personal
```

## 📚 Configuration Examples

### Complete Setup with All Features
```bash
# Personal account with full security
ggm add-account \
  --name personal \
  --username johndoe \
  --email john@personal.com \
  --default

# Work account with company setup
ggm add-account \
  --name work \
  --username johndoe-company \
  --email john.doe@company.com

# Folder-based automatic switching
ggm add-rule --pattern "*/work/*" --account work --priority 10
ggm add-rule --pattern "*/personal/*" --account personal --priority 5
ggm add-rule --pattern "*/client/*" --account work --priority 8

# Complete security setup
ggm auth auth-setup personal
ggm ssh ssh-generate personal
ggm gpg gpg-generate personal --email john@personal.com

ggm auth auth-setup work  
ggm ssh ssh-generate work
ggm gpg gpg-generate work --email john.doe@company.com
```

### Final Verification
```bash
# Check everything is configured
ggm list-accounts
ggm list-rules

# Test all authentication
ggm auth auth-test personal
ggm auth auth-test work
ggm ssh ssh-test personal
ggm ssh ssh-test work
ggm gpg gpg-test personal
ggm gpg gpg-test work

# Test folder-based switching
mkdir -p ~/work/test-project && cd ~/work/test-project
ggm status  # Should detect work account

mkdir -p ~/personal/test-project && cd ~/personal/test-project  
ggm status  # Should detect personal account
```

## 🎉 You're Ready!

After following this guide, you'll have:

✅ **Multi-Account GitHub Management** - Automatic switching based on folders  
✅ **GPG-Signed Commits** - Each commit cryptographically signed per account  
✅ **Secure Token Storage** - No more hardcoded tokens in git config  
✅ **SSH Key Management** - Passwordless access per account  
✅ **Zero-Config Workflow** - Just `cd` into project and start coding!  

### Your New Development Workflow:
```bash
# That's it! Just work normally:
cd ~/work/any-project
git add .
git commit -m "Your commit message"  # Auto-signed with work credentials

cd ~/personal/another-project  
git add .
git commit -m "Another commit"     # Auto-signed with personal credentials
```

**🚀 Start building with secure, multi-account GitHub management!**