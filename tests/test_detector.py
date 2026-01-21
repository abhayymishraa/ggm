"""Test folder detection and account switching."""

import tempfile
from pathlib import Path

from ggm.core.config import ConfigManager, GitHubAccount, FolderRule
from ggm.core.detector import FolderDetector, AccountSwitcher


class TestFolderDetector:
    """Test folder detection functionality."""
    
    def test_detect_account_by_rule(self):
        """Test detecting account by folder rule."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "config.json"
            manager = ConfigManager(config_path)
            
            # Create test account and rule
            account = GitHubAccount(
                name="work",
                username="workuser",
                email="work@example.com",
                token=None,
                ssh_key_path=None,
                gpg_key_id=None,
                gpg_passphrase=None,
                is_default=False
            )
            
            rule = FolderRule(
                pattern="*/work/*",
                account_name="work",
                priority=10
            )
            
            config = manager.get_config()
            config.accounts["work"] = account
            config.folder_rules.append(rule)
            manager.save_config(config)
            
            detector = FolderDetector(manager)
            
            # Test matching path
            work_path = Path("/home/user/projects/work")
            detected = detector.detect_account_for_path(work_path)
            
            assert detected is not None
            assert detected.name == "work"
    
    def test_detect_default_account(self):
        """Test detecting default account when no rule matches."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "config.json"
            manager = ConfigManager(config_path)
            
            # Create default account
            account = GitHubAccount(
                name="personal",
                username="personal",
                email="personal@example.com",
                token=None,
                ssh_key_path=None,
                gpg_key_id=None,
                gpg_passphrase=None,
                is_default=True
            )
            
            config = manager.get_config()
            config.accounts["personal"] = account
            manager.save_config(config)
            
            detector = FolderDetector(manager)
            
            # Test non-matching path
            personal_path = Path("/home/user/projects/personal")
            detected = detector.detect_account_for_path(personal_path)
            
            assert detected is not None
            assert detected.name == "personal"
    
    def test_no_account_detected(self):
        """Test when no account is detected."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "config.json"
            manager = ConfigManager(config_path)
            
            # No accounts or rules
            config = manager.get_config()
            manager.save_config(config)
            
            detector = FolderDetector(manager)
            
            # Test any path
            any_path = Path("/home/user/projects")
            detected = detector.detect_account_for_path(any_path)
            
            assert detected is None


class TestAccountSwitcher:
    """Test account switching functionality."""
    
    def test_switch_account(self):
        """Test switching to different account."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "config.json"
            manager = ConfigManager(config_path)
            
            # Create test account
            account = GitHubAccount(
                name="work",
                username="workuser",
                email="work@example.com",
                token=None,
                ssh_key_path=None,
                gpg_key_id=None,
                gpg_passphrase=None,
                is_default=False
            )
            
            config = manager.get_config()
            config.accounts["work"] = account
            manager.save_config(config)
            
            # Create temp directory for git repo
            repo_path = Path(temp_dir) / "test_repo"
            repo_path.mkdir()
            
            switcher = AccountSwitcher(manager)
            
            # Initialize git repo
            import subprocess
            subprocess.run(['git', 'init'], cwd=repo_path, capture_output=True)
            
            # Switch account
            result = switcher.switch_to_account("work", repo_path)
            
            assert result
            
            # Check git config was updated
            result = subprocess.run(
                ['git', 'config', 'user.email'], 
                cwd=repo_path, 
                capture_output=True, 
                text=True
            )
            
            assert result.stdout.strip() == "work@example.com"
    
    def test_get_current_account(self):
        """Test getting current account for path."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "config.json"
            manager = ConfigManager(config_path)
            
            # Create test account
            account = GitHubAccount(
                name="work",
                username="workuser",
                email="work@example.com",
                token=None,
                ssh_key_path=None,
                gpg_key_id=None,
                gpg_passphrase=None,
                is_default=False
            )
            
            rule = FolderRule(
                pattern="*/test_repo/*",
                account_name="work",
                priority=10
            )
            
            config = manager.get_config()
            config.accounts["work"] = account
            config.folder_rules.append(rule)
            manager.save_config(config)
            
            switcher = AccountSwitcher(manager)
            
            # Test path that matches rule
            repo_path = Path(temp_dir) / "test_repo"
            current = switcher.get_current_account(repo_path)
            
            assert current is not None
            assert current.name == "work"