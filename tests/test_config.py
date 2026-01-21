"""Test configuration management."""

import pytest
import tempfile
from pathlib import Path

from ggm.core.config import GitHubAccount, FolderRule, Config, ConfigManager


class TestGitHubAccount:
    """Test GitHub account model."""
    
    def test_valid_account(self):
        """Test creating a valid account."""
        account = GitHubAccount(
            name="personal",
            username="testuser",
            email="test@example.com",
            token=None,
            ssh_key_path=None,
            gpg_key_id=None,
            gpg_passphrase=None,
            is_default=True
        )
        
        assert account.name == "personal"
        assert account.username == "testuser"
        assert account.email == "test@example.com"
        assert account.is_default
    
    def test_invalid_email(self):
        """Test account with invalid email."""
        with pytest.raises(Exception):
            GitHubAccount(
                name="test",
                username="test",
                email="invalid-email",
                token=None,
                ssh_key_path=None,
                gpg_key_id=None,
                gpg_passphrase=None,
                is_default=False
            )


class TestFolderRule:
    """Test folder rule model."""
    
    def test_valid_rule(self):
        """Test creating a valid folder rule."""
        rule = FolderRule(
            pattern="*/work/*",
            account_name="work",
            priority=10
        )
        
        assert rule.pattern == "*/work/*"
        assert rule.account_name == "work"
        assert rule.priority == 10


class TestConfig:
    """Test configuration model."""
    
    def test_empty_config(self):
        """Test empty configuration."""
        config = Config()
        
        assert config.accounts == {}
        assert config.folder_rules == []
        assert config.global_settings == {}
    
    def test_config_with_accounts(self):
        """Test configuration with accounts."""
        account = GitHubAccount(
            name="personal",
            username="test",
            email="test@example.com",
            token=None,
            ssh_key_path=None,
            gpg_key_id=None,
            gpg_passphrase=None,
            is_default=True
        )
        
        config = Config(accounts={"personal": account})
        
        assert len(config.accounts) == 1
        assert "personal" in config.accounts
    
    def test_get_account_for_folder(self):
        """Test getting account for folder."""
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
        
        config = Config(
            accounts={"work": account},
            folder_rules=[rule]
        )
        
        # Test matching folder
        work_path = Path("/home/user/projects/work")
        matched_account = config.get_account_for_folder(work_path)
        assert matched_account is not None
        assert matched_account.name == "work"
        
        # Test non-matching folder
        personal_path = Path("/home/user/projects/personal")
        matched_account = config.get_account_for_folder(personal_path)
        assert matched_account is None


class TestConfigManager:
    """Test configuration manager."""
    
    def test_save_and_load_config(self):
        """Test saving and loading configuration."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "config.json"
            manager = ConfigManager(config_path)
            
            # Create test account
            account = GitHubAccount(
                name="test",
                username="testuser",
                email="test@example.com",
                token=None,
                ssh_key_path=None,
                gpg_key_id=None,
                gpg_passphrase=None,
                is_default=True
            )
            
            # Save configuration
            config = Config(accounts={"test": account})
            manager.save_config(config)
            
            # Load configuration
            loaded_config = manager.load_config()
            
            assert "test" in loaded_config.accounts
            assert loaded_config.accounts["test"].username == "testuser"
    
    def test_add_account(self):
        """Test adding account."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "config.json"
            manager = ConfigManager(config_path)
            
            account = GitHubAccount(
                name="test",
                username="testuser",
                email="test@example.com",
                token=None,
                ssh_key_path=None,
                gpg_key_id=None,
                gpg_passphrase=None,
                is_default=True
            )
            
            manager.add_account(account)
            config = manager.get_config()
            
            assert "test" in config.accounts
            assert config.accounts["test"].username == "testuser"
    
    def test_remove_account(self):
        """Test removing account."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "config.json"
            manager = ConfigManager(config_path)
            
            # Add account first
            account = GitHubAccount(
                name="test",
                username="testuser",
                email="test@example.com",
                token=None,
                ssh_key_path=None,
                gpg_key_id=None,
                gpg_passphrase=None,
                is_default=True
            )
            manager.add_account(account)
            
            # Remove account
            manager.remove_account("test")
            config = manager.get_config()
            
            assert "test" not in config.accounts